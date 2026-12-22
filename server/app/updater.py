"""Atualização do NETRA Central a partir das releases oficiais no GitHub.

Princípios (todos testados):
- só o repositório oficial: URLs e hosts são validados, inclusive nos redirecionamentos (``github.com`` e
  ``*.githubusercontent.com``, sempre HTTPS; HTTP só em loopback e só para testes);
- só versões **mais novas** (nunca rebaixa nem repete) e só quando o pacote do **seu sistema** e o arquivo de somas já
  foram anexados à release;
- o SHA-256 do arquivo baixado deve bater com ``SHA256SUMS-desktop.txt`` da mesma release e o tamanho com o informado
  pela API; sem isso nada é instalado;
- a instalação só começa por pedido explícito do operador e é recusada enquanto há uma ação em equipamento em andamento;
- Linux: extração segura (sem caminhos absolutos, ``..``, links ou dispositivos) em pasta de preparo e troca atômica,
  com reversão se algo falhar; Windows: o instalador oficial é executado em modo silencioso depois que a Central sai.

Limite honesto: a integridade vem de HTTPS + soma publicada **na mesma release**. Os pacotes ainda não têm assinatura de
código; quem controlasse a conta do mantenedor no GitHub poderia publicar um pacote malicioso com a soma correspondente.
"""

import hashlib
import json
import os
import re
import shutil
import ssl
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from app.paths import Layout, frozen, os_kind
from app.version import VERSION

REPO = "DevFalconszz/NETRA"
API = "https://api.github.com"
SUMS = "SHA256SUMS-desktop.txt"
ASSETS = {"windows": "NETRA-Central-Setup.exe", "linux": "netra-central-linux-x64.tar.gz"}
CHECK_INTERVAL = 6 * 3600
MAX_JSON = 1_000_000
MAX_PACKAGE = 300 * 1024 * 1024
_TAG = re.compile(r"v(\d{1,3})\.(\d{1,3})\.(\d{1,3})(-[a-z0-9.]{1,20})?\Z")
_SUMLINE = re.compile(r"([0-9a-fA-F]{64})\s+\*?(\S+)\Z")
_LOOPBACK = ("127.0.0.1", "localhost")
_WORKING = ("downloading", "verifying", "installing", "restarting")


class UpdateError(Exception):
    """Falha esperada, com mensagem para o operador (nunca inclui URLs internas nem segredos)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def parse_version(text: str) -> tuple[int, int, int] | None:
    match = _TAG.fullmatch(text if text.startswith("v") else "v" + text)
    return tuple(int(part) for part in match.groups()[:3]) if match else None


def is_newer(candidate: str, current: str) -> bool:
    new, old = parse_version(candidate), parse_version(current)
    return new is not None and old is not None and new > old


@dataclass(frozen=True)
class Release:
    version: str
    tag: str
    notes: str
    page: str
    asset_url: str
    asset_size: int
    sums_url: str

    def view(self) -> dict:
        return {"version": self.version, "tag": self.tag, "notes": self.notes, "url": self.page, "size": self.asset_size}


# ---------- transporte (HTTPS restrito) ----------
def _allowed(url: str, allow_loopback: bool) -> bool:
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    if allow_loopback and host in _LOOPBACK and parts.scheme in ("http", "https"):
        return True
    return parts.scheme == "https" and not parts.username and (host in ("api.github.com", "github.com") or host.endswith(".githubusercontent.com"))


class _Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, allow_loopback: bool):
        self.allow_loopback = allow_loopback

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _allowed(newurl, self.allow_loopback):
            raise UpdateError("redirect_refused", "O servidor redirecionou para um endereço não permitido.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Transport:
    def __init__(self, allow_loopback: bool = False, timeout: float = 20.0):
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.allow_loopback, self.timeout = allow_loopback, timeout
        self._opener = urllib.request.build_opener(_Redirects(allow_loopback), urllib.request.HTTPSHandler(context=context))

    def _open(self, url: str):
        if not _allowed(url, self.allow_loopback):
            raise UpdateError("url_refused", "Endereço de atualização não permitido.")
        request = urllib.request.Request(url, headers={"User-Agent": f"NETRA-Updater/{VERSION}", "Accept": "application/vnd.github+json"})
        try:
            return self._opener.open(request, timeout=self.timeout)
        except urllib.error.HTTPError as error:
            if error.code in (403, 429):
                raise UpdateError("rate_limited", "O GitHub limitou as consultas. Tente mais tarde.") from None
            raise UpdateError("http_error", f"O GitHub respondeu com erro ({error.code}).") from None
        except (urllib.error.URLError, OSError, TimeoutError):
            raise UpdateError("offline", "Sem conexão com o GitHub.") from None

    def get(self, url: str, limit: int = MAX_JSON) -> bytes:
        with self._open(url) as reply:
            data = reply.read(limit + 1)
        if len(data) > limit:
            raise UpdateError("too_large", "Resposta grande demais.")
        return data

    def download(self, url: str, destination: Path, expected: int, progress: Callable[[int], None] | None = None) -> None:
        if not 0 < expected <= MAX_PACKAGE:
            raise UpdateError("bad_size", "Tamanho do pacote inválido.")
        received = 0
        with self._open(url) as reply, open(destination, "wb") as handle:
            while True:
                chunk = reply.read(256 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > expected:
                    raise UpdateError("too_large", "O arquivo baixado é maior que o informado.")
                handle.write(chunk)
                if progress:
                    progress(int(received * 100 / expected))
        if received != expected:
            raise UpdateError("incomplete", "Download incompleto.")


# ---------- releases ----------
def pick_release(releases: object, kind: str, repo: str, current: str, base_prefix: str | None = None) -> Release | None:
    """Maior versão publicada que tenha o pacote deste sistema e o arquivo de somas; ``None`` se não houver nenhuma."""
    if not isinstance(releases, list):
        raise UpdateError("invalid_response", "Resposta inesperada do GitHub.")
    asset_name = ASSETS[kind]
    best: tuple[tuple[int, int, int], Release] | None = None
    for item in releases:
        if not isinstance(item, dict) or item.get("draft") or not isinstance(item.get("tag_name"), str):
            continue
        tag = item["tag_name"]
        version = parse_version(tag)
        if version is None:
            continue
        assets = {a.get("name"): a for a in item.get("assets", []) if isinstance(a, dict) and a.get("state", "uploaded") == "uploaded"}
        package, sums = assets.get(asset_name), assets.get(SUMS)
        if not package or not sums:
            continue
        prefix = base_prefix or f"https://github.com/{repo}/releases/download/{tag}/"
        urls = (package.get("browser_download_url"), sums.get("browser_download_url"))
        size = package.get("size")
        if not all(isinstance(u, str) and u.startswith(prefix) for u in urls) or not isinstance(size, int) or isinstance(size, bool):
            continue
        release = Release(tag[1:], tag, str(item.get("body") or "")[:1500], str(item.get("html_url") or ""), urls[0], size, urls[1])
        if best is None or version > best[0]:
            best = (version, release)
    if best and is_newer(best[1].tag, current):
        return best[1]
    return None


def parse_sums(text: str, name: str) -> str:
    for line in text.splitlines():
        match = _SUMLINE.fullmatch(line.strip())
        if match and match.group(2) == name:
            return match.group(1).lower()
    raise UpdateError("no_checksum", "A release não traz a soma de verificação deste pacote. Nada foi instalado.")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------- instalação ----------
def apply_linux(tarball: Path, install_dir: Path) -> Path:
    """Troca ``install_dir`` pelo conteúdo do pacote. Devolve o novo executável. Reverte se algo falhar."""
    install_dir = install_dir.resolve()
    staging = install_dir.with_name(install_dir.name + ".new")
    old = install_dir.with_name(install_dir.name + ".old")
    for leftover in (staging, old):
        shutil.rmtree(leftover, ignore_errors=True)
    try:
        with tarfile.open(tarball, "r:gz") as archive:
            members = archive.getmembers()
            if not members or len(members) > 20000:
                raise UpdateError("bad_package", "Pacote inválido.")
            for member in members:
                parts = PurePosixPath(member.name).parts
                if not parts or parts[0] != "netra-central" or ".." in parts or member.name.startswith("/"):
                    raise UpdateError("bad_package", "O pacote contém caminhos inesperados. Nada foi instalado.")
                if not (member.isfile() or member.isdir()):
                    raise UpdateError("bad_package", "O pacote contém itens não permitidos (links ou dispositivos).")
            usage = shutil.disk_usage(install_dir.parent)
            if usage.free < tarball.stat().st_size * 4:
                raise UpdateError("disk_full", "Sem espaço em disco para atualizar.")
            staging.mkdir(parents=True)
            kwargs = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
            archive.extractall(staging, members=members, **kwargs)
        fresh = staging / "netra-central"
        executable = fresh / "netra-central"
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise UpdateError("bad_package", "O pacote não contém o programa. Nada foi instalado.")
        os.replace(install_dir, old)
        try:
            os.replace(fresh, install_dir)
        except OSError:
            os.replace(old, install_dir)    # reversão
            raise UpdateError("swap_failed", "Não foi possível trocar os arquivos. A versão anterior foi mantida.") from None
    except (tarfile.TarError, OSError, EOFError) as error:
        if isinstance(error, UpdateError):
            raise
        raise UpdateError("install_failed", "Falha ao preparar a atualização. A versão anterior foi mantida.") from None
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    return install_dir / "netra-central"


def windows_command(installer: Path) -> list[str]:
    return [str(installer), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/RELAUNCH=1"]


# ---------- o atualizador ----------
class Updater:
    def __init__(self, layout: Layout, *, current: str = VERSION, repo: str = REPO, api_base: str = API,
                 transport: Transport | None = None, before_apply: Callable[[], None] | None = None,
                 request_restart: Callable[[list[str]], None] | None = None, after_failure: Callable[[], None] | None = None,
                 install_dir: Path | None = None,
                 kind: str | None = None, clock: Callable[[], float] = time.time, can_install: bool | None = None):
        self.layout, self.current, self.repo, self.api_base = layout, current, repo, api_base.rstrip("/")
        loopback = urllib.parse.urlsplit(self.api_base).hostname in _LOOPBACK
        self._loopback = loopback
        self.transport = transport or Transport(allow_loopback=loopback)
        self._before_apply, self._request_restart = before_apply or (lambda: None), request_restart
        self._stopped = False
        self._after_failure = after_failure or (lambda: None)   # desfaz o que before_apply parou (ex.: religa o Core)
        self.kind = kind or os_kind()
        self.install_dir = install_dir or (Path(sys.executable).resolve().parent if frozen() else None)
        self._can_install = can_install
        self._clock, self._lock = clock, threading.Lock()
        self._file = layout.home / "update.json"
        self._phase, self._progress, self._message = "idle", 0, None
        self._thread: threading.Thread | None = None
        self._release: Release | None = None

    # ---- estado persistido ----
    def _read(self) -> dict:
        try:
            data = json.loads(self._file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write(self, **changes) -> None:
        data = {**self._read(), **changes}
        self.layout.home.mkdir(parents=True, exist_ok=True)
        temporary = self._file.with_suffix(".tmp")
        temporary.write_text(json.dumps(data), encoding="utf-8")
        os.replace(temporary, self._file)

    @property
    def enabled(self) -> bool:
        return self._read().get("enabled", True) is not False

    def set_enabled(self, value: bool) -> None:
        self._write(enabled=bool(value))

    # ---- capacidade de instalar sozinho ----
    def install_support(self) -> tuple[bool, str | None]:
        if self.kind not in ASSETS:
            return False, "Sistema sem pacote de atualização automática."
        if self._can_install is not None:
            return self._can_install, None if self._can_install else "Atualização automática indisponível."
        if not frozen() or self.install_dir is None:
            return False, "A atualização automática só funciona no programa instalado; baixe a versão nova na página de releases."
        if self.kind == "linux" and not os.access(self.install_dir.parent, os.W_OK):
            return False, "Sem permissão para escrever na pasta de instalação; reinstale com install.sh."
        return True, None

    # ---- verificação ----
    def check(self, force: bool = False) -> dict:
        """Consulta o GitHub (no máximo a cada 6 h, a menos que ``force``). Sem internet, mantém o resultado anterior."""
        state = self._read()
        if not self.enabled and not force:
            return self.status()
        last = state.get("last_check_epoch", 0)
        if not force and self._clock() - last < CHECK_INTERVAL and "latest" in state:
            return self.status()
        with self._lock:
            if self._phase in _WORKING:
                return self.status()
            self._phase = "checking"
        try:
            url = f"{self.api_base}/repos/{self.repo}/releases?per_page=15" if not self._loopback else f"{self.api_base}/releases"
            releases = json.loads(self.transport.get(url))
            prefix = None if not self._loopback else f"{self.api_base}/"
            release = pick_release(releases, self.kind, self.repo, self.current, prefix)
            self._release = release
            self._write(last_check_epoch=self._clock(), last_check=datetime.now(timezone.utc).isoformat(), error=None,
                        latest=release.view() if release else None)
        except UpdateError as error:
            self._write(error=error.code)
        except (ValueError, KeyError):
            self._write(error="invalid_response")
        finally:
            with self._lock:
                if self._phase == "checking":
                    self._phase = "idle"
        return self.status()

    def status(self) -> dict:
        state = self._read()
        latest = state.get("latest")
        supported, hint = self.install_support()
        return {"enabled": self.enabled, "current": self.current, "available": bool(latest) and is_newer(latest.get("tag", ""), self.current),
                "latest": latest, "last_check": state.get("last_check"), "error": state.get("error"), "phase": self._phase,
                "progress": self._progress, "message": self._message, "can_install": supported, "install_hint": hint}

    # ---- instalação ----
    def install(self, busy: Callable[[], bool] = lambda: False) -> dict:
        supported, hint = self.install_support()
        if not supported:
            raise UpdateError("unsupported", hint or "Atualização automática indisponível.")
        if busy():
            raise UpdateError("busy", "Há uma ação em andamento em um equipamento. Aguarde terminar antes de atualizar.")
        if self._phase in _WORKING:
            raise UpdateError("in_progress", "Uma atualização já está em andamento.")
        if self._release is None:
            self.check(force=True)             # os endereços de download só existem na verificação desta sessão
        with self._lock:
            release = self._release
            if self._phase in _WORKING:
                raise UpdateError("in_progress", "Uma atualização já está em andamento.")
            if release is None or not is_newer(release.tag, self.current):
                raise UpdateError("up_to_date", "Não há versão mais nova para instalar. Verifique de novo.")
            self._phase, self._progress, self._message = "downloading", 0, None
        self._thread = threading.Thread(target=self._worker, args=(release,), daemon=True)
        self._thread.start()
        return self.status()

    def _set(self, phase: str, progress: int | None = None, message: str | None = None) -> None:
        self._phase = phase
        if progress is not None:
            self._progress = progress
        self._message = message

    def _worker(self, release: Release) -> None:
        folder = self.layout.home / "updates"
        folder.mkdir(parents=True, exist_ok=True)
        package = folder / ASSETS[self.kind]
        try:
            sums = self.transport.get(release.sums_url, 100_000).decode("utf-8", errors="replace")
            expected = parse_sums(sums, ASSETS[self.kind])
            self.transport.download(release.asset_url, package, release.asset_size, lambda p: self._set("downloading", p))
            self._set("verifying", 100)
            if sha256_of(package) != expected:
                package.unlink(missing_ok=True)
                raise UpdateError("checksum_mismatch", "A soma de verificação NÃO confere: o arquivo foi alterado ou corrompido. Nada foi instalado.")
            self._set("installing", 100)
            self._stopped = True        # a partir daqui o Core foi parado: uma falha precisa religá-lo
            self._before_apply()
            if self.kind == "linux":
                executable = apply_linux(package, self.install_dir)
                package.unlink(missing_ok=True)
                command = [str(executable), "central"]
            else:
                command = windows_command(package)
            self._set("restarting", 100, f"Versão {release.version} pronta. A Central vai reiniciar.")
            if self._request_restart:
                self._request_restart(command)
        except UpdateError as error:
            package.unlink(missing_ok=True)
            self._recover()
            self._set("error", None, error.message)
        except Exception:   # noqa: BLE001 — qualquer falha inesperada vira mensagem segura
            package.unlink(missing_ok=True)
            self._recover()
            self._set("error", None, "Falha inesperada na atualização. Nada foi alterado.")

    def _recover(self) -> None:
        if not self._stopped:
            return          # falhou antes de parar qualquer coisa (ex.: soma de verificação): nada a religar
        self._stopped = False
        try:
            self._after_failure()
        except Exception:   # noqa: BLE001 — a recuperação nunca mascara o erro original
            pass

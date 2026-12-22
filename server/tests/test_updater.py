import hashlib
import io
import json
import os
import tarfile
from pathlib import Path

import pytest

from app import updater
from app.paths import Layout
from app.updater import (
    REPO,
    UpdateError,
    Updater,
    apply_linux,
    is_newer,
    parse_sums,
    parse_version,
    pick_release,
    windows_command,
)

LINUX = "netra-central-linux-x64.tar.gz"
SUMS = "SHA256SUMS-desktop.txt"


def release(tag, assets=(LINUX, SUMS), draft=False, size=100, base=None):
    prefix = base or f"https://github.com/{REPO}/releases/download/{tag}/"
    return {"tag_name": tag, "draft": draft, "body": "notas da versão", "html_url": f"https://github.com/{REPO}/releases/tag/{tag}",
            "assets": [{"name": n, "state": "uploaded", "size": size, "browser_download_url": prefix + n} for n in assets]}


def build_tar(entries):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, data, mode in entries:
            info = tarfile.TarInfo(name)
            if data is None:
                info.type, info.mode = tarfile.DIRTYPE, 0o755
                archive.addfile(info)
            elif isinstance(data, tuple):                         # link simbólico: ("link", alvo)
                info.type, info.linkname, info.mode = tarfile.SYMTYPE, data[1], 0o777
                archive.addfile(info)
            else:
                info.size, info.mode = len(data), mode
                archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


GOOD = build_tar([("netra-central", None, 0), ("netra-central/netra-central", b"#!/bin/sh\necho novo\n", 0o755),
                  ("netra-central/_internal", None, 0), ("netra-central/_internal/lib.so", b"x" * 50, 0o644)])


# ---------- versões ----------
def test_version_parsing_and_comparison():
    assert parse_version("v0.2.1-experimental") == (0, 2, 1) and parse_version("0.2.1-experimental") == (0, 2, 1)
    for garbage in ("", "v1", "latest", "v1.2.3.4", "v1.2.x", "v1.2.3-UPPER", "v1.2.3; rm", "v9999.0.0"):
        assert parse_version(garbage) is None, garbage
    assert is_newer("v0.2.1-experimental", "0.2.0-experimental") and is_newer("v0.10.0", "0.9.9")
    assert not is_newer("v0.2.0-experimental", "0.2.0-experimental")            # igual
    assert not is_newer("v0.1.9-experimental", "0.2.0-experimental")            # rebaixar nunca
    assert not is_newer("lixo", "0.2.0") and not is_newer("v1.0.0", "lixo")


def test_pick_release_chooses_highest_complete_release_for_this_system():
    releases = [release("v0.2.1-experimental"), release("v0.2.2-experimental", assets=(SUMS,)),             # pacote ainda em construção
                release("v0.2.3-experimental", draft=True), release("v0.2.0-experimental"), release("latest"),
                release("v0.2.4-experimental", assets=(LINUX,))]                                              # sem soma
    best = pick_release(releases, "linux", REPO, "0.2.0-experimental")
    assert best.tag == "v0.2.1-experimental" and best.version == "0.2.1-experimental" and best.asset_size == 100
    assert pick_release(releases, "linux", REPO, "0.2.1-experimental") is None                                 # já está nela
    assert pick_release([release("v0.3.0-experimental")], "windows", REPO, "0.2.0-experimental") is None      # sem o .exe
    exe = release("v0.3.0-experimental", assets=("NETRA-Central-Setup.exe", SUMS))
    assert pick_release([exe], "windows", REPO, "0.2.0-experimental").asset_url.endswith("NETRA-Central-Setup.exe")
    with pytest.raises(UpdateError):
        pick_release({"message": "rate"}, "linux", REPO, "0.2.0-experimental")


def test_pick_release_rejects_foreign_urls_and_bad_sizes():
    evil = release("v0.5.0-experimental", base="https://evil.example/releases/download/v0.5.0-experimental/")
    other = release("v0.5.0-experimental", base="https://github.com/outro/repo/releases/download/v0.5.0-experimental/")
    odd = release("v0.5.0-experimental")
    odd["assets"][0]["size"] = "grande"
    for bad in (evil, other, odd):
        assert pick_release([bad], "linux", REPO, "0.2.0-experimental") is None


def test_checksum_file_parsing():
    text = f"{'a' * 64}  {LINUX}\n{'B' * 64} *outro.zip\n"
    assert parse_sums(text, LINUX) == "a" * 64 and parse_sums(text, "outro.zip") == "b" * 64
    for missing in ("", "lixo", f"{'a' * 63}  {LINUX}"):
        with pytest.raises(UpdateError, match="soma"):
            parse_sums(missing, LINUX)


def test_url_allowlist_and_redirects():
    ok = ["https://api.github.com/repos/x/y/releases", "https://github.com/DevFalconszz/NETRA/releases/download/v1/a",
          "https://release-assets.githubusercontent.com/abc", "https://objects.githubusercontent.com/abc"]
    bad = ["http://api.github.com/x", "https://evil.example/x", "https://github.com.evil.example/x", "https://u:p@github.com/x",
           "https://notgithubusercontent.com/x", "file:///etc/passwd", "ftp://github.com/x", "http://127.0.0.1/x"]
    assert all(updater._allowed(u, False) for u in ok) and not any(updater._allowed(u, False) for u in bad)
    assert updater._allowed("http://127.0.0.1:9/x", True) and not updater._allowed("http://10.0.0.1/x", True)
    handler = updater._Redirects(False)
    with pytest.raises(UpdateError, match="redirecionou"):
        handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/x")


# ---------- troca de arquivos (Linux) ----------
def make_install(tmp_path, content=b"antigo"):
    install = tmp_path / "opt" / "netra-central"
    install.mkdir(parents=True)
    (install / "netra-central").write_bytes(content)
    os.chmod(install / "netra-central", 0o755)
    (install / "velho.txt").write_text("só na versão antiga")
    return install


def test_apply_linux_swaps_atomically_and_cleans_up(tmp_path):
    install = make_install(tmp_path)
    tarball = tmp_path / "p.tar.gz"
    tarball.write_bytes(GOOD)
    exe = apply_linux(tarball, install)
    assert exe == install / "netra-central" and b"novo" in exe.read_bytes() and os.access(exe, os.X_OK)
    assert (install / "_internal" / "lib.so").read_bytes() == b"x" * 50 and not (install / "velho.txt").exists()
    assert not (tmp_path / "opt" / "netra-central.new").exists() and not (tmp_path / "opt" / "netra-central.old").exists()


@pytest.mark.parametrize("entries", [
    [("netra-central/../fora.txt", b"x", 0o644), ("netra-central/netra-central", b"x", 0o755)],
    [("/etc/passwd", b"x", 0o644)],
    [("outra-pasta/netra-central", b"x", 0o755)],
    [("netra-central/netra-central", b"x", 0o755), ("netra-central/atalho", ("link", "/etc/passwd"), 0)],
    [("netra-central/_internal/lib.so", b"x", 0o644)],                    # sem o programa
    [("netra-central/netra-central", b"x", 0o644)],                       # programa sem permissão de execução
])
def test_malicious_or_broken_packages_leave_the_installation_untouched(tmp_path, entries):
    install = make_install(tmp_path)
    tarball = tmp_path / "p.tar.gz"
    tarball.write_bytes(build_tar(entries))
    with pytest.raises(UpdateError):
        apply_linux(tarball, install)
    assert (install / "netra-central").read_bytes() == b"antigo" and (install / "velho.txt").exists()
    assert not (tmp_path / "opt" / "netra-central.new").exists() and not (tmp_path / "fora.txt").exists()
    (tmp_path / "corrompido.tar.gz").write_bytes(b"isto nao e um tar")
    with pytest.raises(UpdateError):
        apply_linux(tmp_path / "corrompido.tar.gz", install)


def test_swap_failure_restores_the_previous_version(tmp_path, monkeypatch):
    install = make_install(tmp_path)
    tarball = tmp_path / "p.tar.gz"
    tarball.write_bytes(GOOD)
    real, calls = os.replace, {"n": 0}

    def flaky(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("falha simulada na segunda troca")
        return real(src, dst)

    monkeypatch.setattr(updater.os, "replace", flaky)
    with pytest.raises(UpdateError, match="anterior foi mantida"):
        apply_linux(tarball, install)
    monkeypatch.setattr(updater.os, "replace", real)
    assert (install / "netra-central").read_bytes() == b"antigo" and (install / "velho.txt").exists()


# ---------- o atualizador ----------
class FakeTransport:
    def __init__(self, releases, files=None, offline=False):
        self.releases, self.files, self.offline = releases, files or {}, offline
        self.requests: list[str] = []

    def get(self, url, limit=0):
        self.requests.append(url)
        if self.offline:
            raise UpdateError("offline", "Sem conexão com o GitHub.")
        if url.endswith("/releases?per_page=15"):
            return json.dumps(self.releases).encode() if not isinstance(self.releases, bytes) else self.releases
        return self.files[url]

    def download(self, url, destination, expected, progress=None):
        data = self.files[url]
        if len(data) != expected:
            raise UpdateError("incomplete", "Download incompleto.")
        destination.write_bytes(data)
        if progress:
            progress(100)


def setup_flow(tmp_path, data=GOOD, sums_hash=None, tag="v0.2.1-experimental", kind="linux", asset=LINUX):
    base = f"https://github.com/{REPO}/releases/download/{tag}/"
    digest = sums_hash or hashlib.sha256(data).hexdigest()
    rel = release(tag, assets=(asset, SUMS), size=len(data))
    files = {base + asset: data, base + SUMS: f"{digest}  {asset}\n".encode()}
    transport = FakeTransport([rel], files)
    events = {"before": 0, "restart": None}
    clock = {"t": 1000.0}
    layout = Layout(tmp_path / "home")
    layout.ensure()
    install = make_install(tmp_path)
    up = Updater(layout, current="0.2.0-experimental", transport=transport, install_dir=install, kind=kind, can_install=True,
                 before_apply=lambda: events.__setitem__("before", events["before"] + 1),
                 request_restart=lambda cmd: events.__setitem__("restart", cmd), clock=lambda: clock["t"])
    return up, transport, events, install, clock, layout


def test_check_finds_update_caches_and_respects_interval(tmp_path):
    up, transport, _, _, clock, layout = setup_flow(tmp_path)
    status = up.check()
    assert status["available"] and status["latest"]["version"] == "0.2.1-experimental" and status["error"] is None and status["current"] == "0.2.0-experimental"
    assert len(transport.requests) == 1
    up.check()
    assert len(transport.requests) == 1                                         # dentro de 6 h: não consulta de novo
    up.check(force=True)
    assert len(transport.requests) == 2
    clock["t"] += 7 * 3600
    up.check()
    assert len(transport.requests) == 3
    text = (layout.home / "update.json").read_text()
    assert "token" not in text.lower() and "Authorization" not in text


def test_offline_keeps_previous_result_and_reports_the_reason(tmp_path):
    up, transport, _, _, clock, _ = setup_flow(tmp_path)
    up.check()
    transport.offline = True
    clock["t"] += 7 * 3600
    status = up.check()
    assert status["error"] == "offline" and status["available"] and status["latest"]["tag"] == "v0.2.1-experimental"   # não esquece o que achou
    transport.offline = False
    assert up.check()["error"] is None


def test_invalid_responses_and_disabled_checks(tmp_path):
    up, transport, _, _, _, _ = setup_flow(tmp_path)
    transport.releases = b"isto nao e json"
    assert up.check(force=True)["error"] == "invalid_response"
    transport.releases = {"message": "API rate limit"}
    assert up.check(force=True)["error"] == "invalid_response"
    transport.requests.clear()
    up.set_enabled(False)
    assert up.check()["enabled"] is False and transport.requests == []         # desligado: nenhuma consulta ao GitHub
    up.check(force=True)
    assert len(transport.requests) == 1                                         # "Verificar agora" ainda funciona


def test_full_linux_install_verifies_replaces_and_requests_restart(tmp_path):
    up, _, events, install, _, layout = setup_flow(tmp_path)
    up.check()
    up.install()
    up._thread.join(15)
    status = up.status()
    assert status["phase"] == "restarting" and "0.2.1-experimental" in status["message"], status
    assert events["before"] == 1 and events["restart"] == [str(install / "netra-central"), "central"]
    assert b"novo" in (install / "netra-central").read_bytes() and not (install / "velho.txt").exists()
    assert not (layout.home / "updates" / LINUX).exists()                    # pacote já aplicado é removido


def test_checksum_mismatch_wrong_size_and_corruption_install_nothing(tmp_path):
    up, _, events, install, _, layout = setup_flow(tmp_path, sums_hash="0" * 64)
    up.check()
    up.install()
    up._thread.join(15)
    assert up.status()["phase"] == "error" and "NÃO confere" in up.status()["message"]
    assert events["before"] == 0 and events["restart"] is None and (install / "netra-central").read_bytes() == b"antigo"
    assert not (layout.home / "updates" / LINUX).exists()                       # o arquivo suspeito é apagado
    up2, transport, events2, install2, _, _ = setup_flow(tmp_path / "b")
    up2.check()
    key = next(k for k in transport.files if k.endswith(LINUX))
    transport.files[key] = GOOD[:-10]                                           # menor que o informado pela API
    up2.install()
    up2._thread.join(15)
    assert up2.status()["phase"] == "error" and events2["restart"] is None and (install2 / "netra-central").read_bytes() == b"antigo"


def test_install_is_refused_when_unsupported_busy_up_to_date_or_duplicated(tmp_path):
    up, _, _, _, _, _ = setup_flow(tmp_path)
    up.check()
    with pytest.raises(UpdateError) as busy:
        up.install(busy=lambda: True)
    assert busy.value.code == "busy" and up.status()["phase"] == "idle"
    unsupported = Updater(Layout(tmp_path / "h2"), current="0.2.0-experimental", kind="linux", can_install=False)
    with pytest.raises(UpdateError) as no:
        unsupported.install()
    assert no.value.code == "unsupported"
    same, _, _, _, _, _ = setup_flow(tmp_path / "c")
    same.current = "0.2.1-experimental"
    same.check()
    with pytest.raises(UpdateError) as current:
        same.install()
    assert current.value.code == "up_to_date"
    up._phase = "downloading"
    with pytest.raises(UpdateError) as twice:
        up.install()
    assert twice.value.code == "in_progress"


def test_windows_flow_runs_the_official_installer_silently_after_exit(tmp_path):
    exe_data = b"MZ-instalador-sintetico"
    up, _, events, _, _, layout = setup_flow(tmp_path, data=exe_data, kind="windows", asset="NETRA-Central-Setup.exe")
    up.check()
    up.install()
    up._thread.join(15)
    installer = layout.home / "updates" / "NETRA-Central-Setup.exe"
    assert up.status()["phase"] == "restarting" and events["before"] == 1
    assert events["restart"] == windows_command(installer) and installer.read_bytes() == exe_data
    assert events["restart"][1:] == ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/RELAUNCH=1"]


def test_unsupported_when_not_installed_program(tmp_path):
    up = Updater(Layout(tmp_path / "h"), current="0.2.0-experimental", kind="linux")      # execução de desenvolvimento (não empacotada)
    support = up.install_support()
    assert support[0] is False and "programa instalado" in support[1]
    assert Updater(Layout(tmp_path / "h"), kind="macos").install_support()[0] is False


def test_loopback_feed_is_allowed_only_for_loopback(tmp_path):
    local = Updater(Layout(tmp_path / "a"), api_base="http://127.0.0.1:9", can_install=True)
    assert local.transport.allow_loopback is True
    remote = Updater(Layout(tmp_path / "b"), api_base="https://api.github.com", can_install=True)
    assert remote.transport.allow_loopback is False
    outside = Updater(Layout(tmp_path / "c"), api_base="http://10.0.0.5:9", can_install=True)
    assert outside.transport.allow_loopback is False                                       # HTTP fora do loopback nunca
    with pytest.raises(UpdateError):
        outside.transport.get("http://10.0.0.5:9/releases")


def test_download_enforces_declared_size_in_the_real_transport(tmp_path):
    import http.server
    import threading

    payload = b"y" * 5000

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        transport = updater.Transport(allow_loopback=True)
        url = f"http://127.0.0.1:{server.server_address[1]}/pacote"
        target = tmp_path / "ok.bin"
        seen = []
        transport.download(url, target, len(payload), seen.append)
        assert target.read_bytes() == payload and seen[-1] == 100
        with pytest.raises(UpdateError, match="maior"):
            transport.download(url, tmp_path / "menor.bin", 100)
        with pytest.raises(UpdateError, match="incompleto"):
            transport.download(url, tmp_path / "maior.bin", 9000)
        with pytest.raises(UpdateError):
            transport.download(url, tmp_path / "zero.bin", 0)
        with pytest.raises(UpdateError, match="não permitido"):
            updater.Transport(allow_loopback=False).get(url)
    finally:
        server.shutdown()
        server.server_close()


def test_path_helpers_stay_inside_expected_names():
    assert Path(updater.ASSETS["linux"]).name == LINUX and updater.SUMS == SUMS


def test_failed_update_restarts_what_was_stopped(tmp_path):
    up, _, events, install, _, layout = setup_flow(tmp_path, sums_hash="0" * 64)           # soma errada: falha depois do download
    recovered = []
    up._after_failure = lambda: recovered.append(1)
    up.check()
    up.install()
    up._thread.join(15)
    assert up.status()["phase"] == "error" and recovered == []                          # nada foi parado: não religa nada
    up2, _, _, _, _, _ = setup_flow(tmp_path / "b")
    broken = []
    up2._before_apply = lambda: (_ for _ in ()).throw(RuntimeError("falha após parar o Core"))
    up2._after_failure = lambda: broken.append(1)
    up2.check()
    up2.install()
    up2._thread.join(15)
    assert up2.status()["phase"] == "error" and "Falha inesperada" in up2.status()["message"] and broken == [1]
    up3, _, _, _, _, _ = setup_flow(tmp_path / "c", sums_hash="0" * 64)
    up3._after_failure = lambda: (_ for _ in ()).throw(RuntimeError("recuperação falhou"))
    up3.check()
    up3.install()
    up3._thread.join(15)
    assert up3.status()["phase"] == "error" and "NÃO confere" in up3.status()["message"]   # a recuperação não mascara o erro original

"""Conectar e testar uma integração (usado pelo CLI e pela Central de Comando). Genérico: cada sistema vem do registro."""

from app.integrations import registry
from app.integrations.http import normalize_pin, parse_base, probe_fingerprint
from app.integrations.vault import CredentialVault, Entry


def check(kind: str, entry: Entry, timeout: float) -> tuple[str | None, list[str]]:
    """Faz as leituras e devolve a versão e notas de contagem (sem valores sensíveis)."""
    spec = registry.require(kind)
    client = spec.make_client(entry, timeout)
    adapter = spec.make_adapter(client, entry)
    version = adapter.detect()
    return version, spec.summarize(adapter, adapter.overview())


def connect(vault: CredentialVault, kind: str, url: str, secret: str, *, confirmed_pin: str, site: str | None = None,
            timeout: float = 6.0, name: str | None = None, username: str | None = None) -> tuple[str | None, list[str]]:
    """Confere a identidade agora, testa a credencial e só então guarda.

    ``confirmed_pin`` é a impressão digital que o operador conferiu com o equipamento: se o servidor apresentar outra
    agora, nada é enviado nem salvo. Qualquer falha deixa o cofre intacto.
    """
    spec = registry.get(kind)
    if spec is None:
        raise ValueError("Tipo de integração desconhecido.")
    parse_base(url)
    pin = normalize_pin(confirmed_pin)
    if probe_fingerprint(url, timeout) != pin:
        raise ValueError("A impressão digital apresentada pelo equipamento não confere com a confirmada.")
    options: dict = {"site": site} if site else {}
    if username:
        if not spec.local_account:
            raise ValueError(f"{spec.label} não usa conta local (use a chave de API).")
        options.update(auth="classic", username=username)
    entry = Entry(kind, url.rstrip("/"), pin, secret, options)
    version, notes = check(kind, entry, timeout)   # IntegrationError se a credencial/versão falhar: nada é salvo
    vault.put(name or kind, entry)
    return version, notes


def compatibility_report(entry: Entry, kind: str, timeout: float = 6.0) -> dict:
    """Para colar na conversa com o desenvolvedor: mostra o que o equipamento respondeu, sem nenhum valor."""
    spec = registry.require(kind)
    rows = spec.report(spec.make_client(entry, timeout), entry)
    return {"kind": kind, "endpoints": rows,
            "note": "Somente nomes de campos e estados; nenhum valor, endereço ou credencial é incluído."}

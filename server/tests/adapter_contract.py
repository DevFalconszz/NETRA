"""Kit de teste de contrato para integrações: rode contra a sua e ela precisa passar antes do pull request.

    from tests.adapter_contract import check_integration_contract
    check_integration_contract("meusistema", fake, secret, tmp_path)

``fake`` é um ``FakeEquipment`` (HTTPS real com certificado autoassinado e dados sintéticos) cujos cabeçalho e chave
espelham os que o seu ``make_client`` envia. O kit confirma, para qualquer sistema, as garantias do Core:
identidade fixada, credencial recusada sem salvar nada, cliente só de leitura, cache, isolamento de falhas, nenhum
segredo ou MAC na saída e relatório de compatibilidade sem valores.
"""

import json
import re
from pathlib import Path

import pytest

from app.integrations import registry
from app.integrations.connect import compatibility_report, connect
from app.integrations.errors import CredentialRejected
from app.integrations.http import probe_fingerprint
from app.integrations.service import IntegrationService
from app.integrations.vault import CredentialVault

MAC = re.compile(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}")


def check_integration_contract(kind: str, fake, secret: str, tmp_path: Path, *, username: str | None = None) -> None:
    spec = registry.require(kind)
    assert registry.KIND.fullmatch(kind) and not kind.endswith("-actions")
    pin = probe_fingerprint(fake.url)

    # 1) identidade: uma impressão digital errada nunca envia a credencial nem salva nada
    vault = CredentialVault(tmp_path / "vault-contrato")
    with pytest.raises(ValueError):
        connect(vault, kind, fake.url, secret, confirmed_pin="AA" * 32)
    assert vault.get(kind) is None and fake.requests == []

    # 2) credencial recusada: erro claro e nada salvo
    with pytest.raises(CredentialRejected):
        connect(vault, kind, fake.url, "credencial-errada", confirmed_pin=pin, username=username)
    assert vault.get(kind) is None

    # 3) conexão correta: versão, notas só de contagem, segredo cifrado no cofre
    version, notes = connect(vault, kind, fake.url, secret, confirmed_pin=pin, username=username)
    assert version is None or isinstance(version, str)
    assert notes and all(isinstance(n, str) and secret not in n and not MAC.search(n) for n in notes)
    assert secret.encode() not in (tmp_path / "vault-contrato" / "vault.enc").read_bytes()

    # 4) o cliente só lê: não existe nenhum método público de escrita
    entry = vault.get(kind)
    client = spec.make_client(entry, 3.0)
    assert [m for m in dir(client) if not m.startswith("_")] == ["get_json"]
    assert fake.posts == []

    # 5) leitura pelo serviço: estado explícito, dados serializáveis, sem MAC/segredo, cache curto
    service = IntegrationService(vault)
    first = service.overview(kind)
    assert first["state"] == "connected" and first["data"] is not None
    text = json.dumps(first["data"])
    assert secret not in text and not MAC.search(text), "o adaptador deve minimizar dados (sem MAC nem segredos)"
    before = len(fake.requests)
    assert service.overview(kind) is first and len(fake.requests) == before      # segunda leitura vem do cache

    # 6) relatório: nomes de campos, sem valores, sem credencial
    report = compatibility_report(entry, kind)
    assert report["endpoints"] and all("result" in r for r in report["endpoints"])
    blob = json.dumps(report)
    assert secret not in blob and fake.url not in blob and not MAC.search(blob)

    # 7) isolamento: com o equipamento fora do ar, o estado é "unreachable" e nada estoura
    fake.__exit__(None, None, None)
    down = IntegrationService(vault, cache_seconds=0.0).overview(kind)
    assert down["state"] == "unreachable" and down["data"] is None

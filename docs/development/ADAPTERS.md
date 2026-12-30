> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Contribuir](../../CONTRIBUTING.md) · [Segurança](../../SECURITY.md) · [Backlog](../TODO.md)

# Como adicionar um sistema ao NETRA (integrações)

O NETRA foi desenhado para falar com **vários sistemas** (firewalls, switches, controladores Wi-Fi, hipervisores, no-breaks…). Cada um é uma *integração*: um módulo pequeno que ensina o **Core** a **ler** aquele sistema. O Core cuida de tudo o que precisa ser igual e seguro para todos.

> [!IMPORTANT]
> Estado real: o registro de integrações e o kit de testes estão **implementados e testados** (pfSense e UniFi usam o mesmo mecanismo, validados em equipamentos reais pelo mantenedor). **Nenhum terceiro ainda escreveu uma integração**; este guia é novo e pode ter lacunas. Abra uma issue "Nova integração" antes de começar.

## O que o Core garante, igual para todo sistema

| Garantia | Quem cuida |
|:--|:--|
| Credencial cifrada (AES-256-GCM), nunca em log, nunca no celular | Core (cofre) |
| **Identidade do equipamento fixada** (SHA-256 da chave pública) e conferida antes de enviar a credencial | Core (`PinnedHttp`) |
| Cliente **somente leitura**: não existe método de escrita | Core (`ReadOnlyClient`) |
| Cache curto, estados explícitos (`connected`, `credential_rejected`, `unreachable`…) e isolamento: um sistema fora do ar não derruba os outros | Core (`IntegrationService`) |
| Central, terminal (`netra integracao …`) e relatório de compatibilidade | Core |
| Ações em equipamentos: senha a cada ação, confirmação, limites, auditoria e kill switch | Motor de ações (separado) |

O que **você** escreve: como autenticar, quais endpoints ler e como transformar a resposta em um resumo **sem dados sensíveis**.

## Passo a passo

1. **Abra uma issue** "Nova integração" (modelo em `.github/ISSUE_TEMPLATE`) dizendo o sistema, a versão e a API que pretende usar.
2. **Comece lendo.** Uma integração nova é somente leitura. Ações vêm depois, em outro PR, com o catálogo do motor de ações.
3. **Copie o exemplo testado:** [`docs/development/examples/demo_adapter.py`](examples/demo_adapter.py) para `server/app/integrations/contrib/<seu_sistema>.py` (todo módulo ali é carregado na partida; um módulo com defeito é registrado no log e **não** derruba o Core).
4. **Implemente quatro funções** e registre:

| Peça | Contrato |
|:--|:--|
| `make_client(entry, timeout)` | Devolve um cliente que só lê (`ReadOnlyClient`) com a credencial do sistema (cabeçalho, token…). Se o sistema exige login por sessão, estenda `PinnedHttp` como em `unifi_classic.py`. |
| `make_adapter(client, entry)` | Objeto com `detect() -> versão ou None` e `overview() -> dict` JSON-serializável. Campo ausente vira `None`; **nunca invente valores**. |
| `summarize(adapter, overview)` | Lista de notas curtas (contagens) mostradas ao conectar. |
| `report(client, entry)` | Linhas do relatório de compatibilidade usando `report.probe` (só nomes de campos). |

5. **Registre** com `register(IntegrationSpec(kind="seu_sistema", label="Seu Sistema", …))`. O `kind` é estável: minúsculas, números e `_`, até 30 caracteres, nunca terminando em `-actions` (reservado às chaves de ação). Não é possível sobrescrever uma integração existente.
6. **Teste com o kit de contrato** (obrigatório no PR):

```python
from tests.adapter_contract import check_integration_contract
from tests.fake_equipment import FakeEquipment

routes = {"/v1/status": lambda q: {"version": "1.0"}, ...}                    # dados SINTÉTICOS
with FakeEquipment(tmp_path / "fake", routes, header="Authorization", key="Bearer SEGREDO-FALSO") as fake:
    check_integration_contract("seu_sistema", fake, "SEGREDO-FALSO", tmp_path)
```

O kit confirma: identidade errada não envia nem salva nada; credencial recusada é clara; o cliente não tem método de escrita; o segredo nunca aparece nas notas, nos dados nem no relatório; **nenhum MAC** na saída; segunda leitura vem do cache; sistema fora do ar vira `unreachable`. Veja o exemplo em `server/tests/test_integration_registry.py`.

7. **Rode o conjunto completo** (abaixo), documente em `docs/operations/INTEGRACOES.md` (como criar a credencial **mínima**, só leitura) e adicione a tarefa ao [backlog](../TODO.md) com `ADP-xx`.

## Regras de segurança (revisadas em todo PR)

- **Somente leitura.** Nada de `POST`/`PUT`/`DELETE` no adaptador. A única escrita tolerada é o **login** de sessão, fixo e restrito ao caminho de login.
- **Credencial mínima.** Documente como criar uma conta/chave dedicada de leitura; recuse contas com 2FA/SSO pessoais quando a API exigir interação humana.
- **Minimização.** Sem MAC, sem e-mail, sem nomes de pessoas. Limite o tamanho das listas.
- **Sem segredo em mensagens de erro**, URLs completas ou logs.
- **Dados sintéticos.** Testes e exemplos só com endereços reservados (RFC 5737) e nomes fictícios. Nunca inclua dados de uma rede real.
- **Falha clara.** Resposta fora do formato → `BadResponse`; recurso ausente → `NotSupported`; nunca um valor chutado.

## Ações (escrita) são outro assunto

Reiniciar, ciclar porta, enviar Wake-on-LAN etc. **não** fazem parte de um adaptador de leitura. Entram no [motor de ações](../operations/ACOES.md): entrada no catálogo com **camada de risco**, parâmetros validados, chave de ação separada da de leitura, cliente de escrita com *allowlist* exata de caminho e corpo, reautenticação por senha, limites, auditoria e verificação posterior, tudo desligado por padrão. Proponha na issue antes de codar.

## Limites atuais (honestos)

- O **app Android** só desenha pfSense e UniFi. Uma integração nova aparece na Central e no terminal (`netra integracao …`, `netra status`), mas ainda não no app: falta o **modelo canônico** (`ADP-07`).
- As rotas tipadas do contrato OpenAPI do Core (`/integrations/pfsense`, `/integrations/unifi`) cobrem só os dois sistemas embutidos (`core_api=True`). Expor um terceiro exige evoluir o contrato.
- Só carregamos módulos **dentro do repositório** (revisados em PR). Plugins externos instalados em tempo de execução não existem, de propósito.

## Conjunto de verificação local

```bash
python3 -m venv .venv && .venv/bin/pip install -e './server[dev]'
.venv/bin/ruff check server scripts
.venv/bin/python -m pytest server/tests -q                 # cobertura mínima de 85% no CI
.venv/bin/python scripts/check_contracts.py && .venv/bin/python scripts/check_docs.py
```

Decisão de arquitetura: [ADR 0012](../adr/0012-registro-de-integracoes.md).

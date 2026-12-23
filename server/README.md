> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Contratos](https://github.com/DevFalconszz/netra/blob/main/contracts/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md)

# ⬡ NETRA Core

O **Core Master** é o servidor principal planejado de cada instalação NETRA: deverá executar em um computador Linux ou Windows, manter dados e módulos locais e continuar ativo com o Android desconectado. O operador autorizado mantém o controle; o app não acessa equipamentos diretamente. Um único Master por instalação é previsto inicialmente. A execução como serviço, inicialização automática, instalação, atualização, backup e recuperação nos dois sistemas ainda não foram validados. Este guia descreve apenas o esqueleto local de desenvolvimento; os comandos abaixo não são instruções de implantação segura.

O primeiro uso terá um assistente local protegido. Há agora um **comando experimental** para criar o primeiro admin, sem senha padrão; ele ainda não é o assistente completo. Identidade da instalação, TLS, vinculação e recuperação de confiança estão planejados em [ADR 0007](../docs/adr/0007-master-client.md) e `SETUP-01..04`.

### Primeiro administrador experimental

Em ambiente de desenvolvimento descartável, aplique as migrações e, a partir de `server/`, execute `../.venv/bin/python -m app.setup_admin` em um terminal interativo. O comando solicita e confirma a senha sem eco e não aceita senha em argumentos. Requer SQLite atualizado, nenhum usuário e senha de 12 a 256 caracteres; usuário em minúsculas com 3–120 caracteres (`a-z`, `0-9`, `.`, `_`, `-`). Ele registra a conclusão na mesma transação e recusa execuções posteriores, inclusive se o usuário for removido. Não existe endpoint HTTP de setup.

O seed contém usuários sintéticos e por isso é **incompatível** com esse provisionamento no mesmo banco. Para testes locais, após o setup há uma carga separada `python -m app.demo_dataset` que não cria usuários; veja o [roteiro](../docs/RUNBOOK.md). Um TTY pode ser remoto (por exemplo, SSH): o acesso deve ser limitado pelas permissões do host e do arquivo SQLite; o comando não prova presença física nem substitui segurança do sistema. Não use em produção: recuperação segura, auditoria e revisão independente ainda estão pendentes. Não remova o marcador nem reverta a migração como método de recuperação.

Backend FastAPI do NETRA. **Estado: esqueleto em implementação** — existem saúde, OpenAPI, schema SQLite, autenticação, inventário, métricas e incidentes somente leitura experimentais. A transição de estado de incidente não é executada no MVP. Exemplos de request/response estão em [`docs/API.md`](../docs/API.md); o passo a passo local, em Docker e Compose está no [roteiro de execução](../docs/RUNBOOK.md).

> [!IMPORTANT]
> Nada aqui atende tráfego real. `GET /health/ready` só responde **200** depois de aplicar as migrações. Sem banco, responde **503** de propósito.

## O que já funciona

| Recurso | Rota | Tarefa | Estado |
|:--|:--|:--|:--|
| Liveness | `GET /api/v1/health` | `CORE-04` | ✅ 200 |
| Readiness | `GET /api/v1/health/ready` | `CORE-04` | ✅ 200 após migração; 503 sem banco |
| OpenAPI | `GET /api/v1/openapi.json` | `CORE-01` | ✅ 200 |
| Swagger UI | `GET /api/v1/docs` | `CORE-01` | ✅ 200 |
| Config por ambiente | `NETRA_*` + `.env` | `CORE-02` | ✅ |
| Banco + migrações | SQLAlchemy 2.x + Alembic | `CORE-05` | ✅ schema versionado |
| Logging estruturado | JSON + `trace_id` | `CORE-03` | ✅ |
| Seed sintético | fixtures → SQLite | `CORE-07` | ✅ somente em banco vazio |
| Repositórios read-only | ativos, métricas, incidentes, auditoria | `CORE-06` | ✅ consultas testadas |
| Inventário | `GET /api/v1/assets` e `/{id}` | `CORE-08` | ✅ autenticado e auditado |
| Métricas | `GET /api/v1/assets/{id}/metrics` e `/latest` | `CORE-09` | ✅ autenticado e auditado |
| Incidentes | `GET /api/v1/incidents` e `/{id}` | `CORE-10` | ✅ somente leitura, autenticado e auditado |
| Auditoria | `GET /api/v1/audit` | `CORE-13` | ✅ admin, filtros e leitura auditada |
| Erros padronizados | envelope único 4xx/5xx | `CORE-14` | ✅ sem stack trace |

O restante do contrato em [contracts/openapi.yaml](../contracts/openapi.yaml) ainda **não está implementado**.

## Requisitos

- Python 3.10+
- Nenhum serviço externo para rodar o esqueleto

## Instalação

```bash
python3 -m venv .venv
.venv/bin/pip install -e './server[dev]'
```

## Rodar

```bash
cd server
cp .env.example .env        # opcional; defaults já são seguros
../.venv/bin/alembic upgrade head
../.venv/bin/python -m app.seed
../.venv/bin/uvicorn app.main:app --reload --port 8000 --no-access-log
```

O banco padrão é `server/data/netra.db` (ignorado pelo Git). Depois acesse:

O seed usa usuários sem senha válida. Para testar login, use outro banco vazio e siga a opção de primeiro administrador no [roteiro de execução](../docs/RUNBOOK.md); seed e setup são incompatíveis no mesmo banco.

- `http://127.0.0.1:8000/api/v1/health`
- `http://127.0.0.1:8000/api/v1/docs`

## Docker

A imagem executa as migrações no início e roda como usuário sem privilégios. O volume `/app/data` guarda o SQLite.

```bash
docker build -t netra-core:local server
docker volume create netra-runbook-data
docker run --rm -p 127.0.0.1:8080:8080 -v netra-runbook-data:/app/data netra-core:local
```

Em outro terminal:

```bash
curl http://127.0.0.1:8080/api/v1/health/ready
```

O processo escuta em `0.0.0.0:8080` dentro do container. A imagem **não** inclui TLS, proxy, backup, coleta, scheduler nem usuário inicial; não a exponha diretamente à internet. O volume precisa ser gravável pelo UID 10001 (`netra`). A imagem foi construída e validada localmente com healthcheck e readiness; não há publicação em registry nem teste em outra arquitetura.

## Testar

```bash
cd server
../.venv/bin/pytest

# lint (da raiz, regras em ruff.toml)
cd ..
.venv/bin/ruff check server scripts contracts/fixtures/validate.py
```

Cobertura atual: liveness, readiness com e sem banco, migração, tabelas esperadas, OpenAPI, docs, configuração por ambiente, logging/trace, seed reproduzível com recusa em banco preenchido, repositórios read-only e envelope de erros. Estratégia, lacunas e comandos estão em [`docs/QUALITY.md`](../docs/QUALITY.md).

## Banco e migrações

| Comando | Uso |
|:--|:--|
| `alembic upgrade head` | Aplica o schema e habilita readiness 200. |
| `alembic current` | Mostra a revisão aplicada. |
| `alembic downgrade base` | Remove o schema (ambiente local). |
| `alembic revision --autogenerate -m "..."` | Gera nova migração a partir dos modelos. |

O schema inicial (`migrations/versions/0001_*.py`) cria `site`, `asset`, `interface`, `service`, `metric_sample`, `incident`, `incident_event`, `user`, `session` e `audit_event`, com os índices de [DATA-MODEL.md](../docs/architecture/DATA-MODEL.md).

Regras:

- Migração é a fonte de verdade do schema; não use `create_all` em produção.
- Toda alteração de modelo entra com migração e teste.
- O arquivo SQLite fica em `server/data/` e é ignorado pelo Git.

## Seed sintético

```bash
../.venv/bin/python -m app.seed
```

O comando carrega as [fixtures](../contracts/fixtures/README.md) apenas em banco vazio e recusa nova execução se houver dados. Não apaga nem substitui registros. Use um banco local descartável e não execute o seed concorrentemente com outros processos. IDs, horários e valores vêm das fixtures; quando uma amostra não traz `received_at`, o seed usa o próprio `captured_at` em vez do relógio da máquina, então duas bases semeadas ficam idênticas.

| Entidade | Itens |
|:--|:--|
| Site | 1 |
| Usuário | 2 |
| Ativo | 4 (saudável, degradado, fora do ar, sem telemetria) |
| Interface / serviço | 5 / 5 |
| Amostra de métrica | 19 |
| Incidente / evento | 3 / 5 |

Nunca use o seed em produção: os dados são fictícios e as senhas são hashes inválidos de propósito.

## Repositórios

A camada `app/repositories/` contém consultas read-only, sem dependência de HTTP:

| Módulo | Consultas |
|:--|:--|
| `assets.py` | Lista com filtros/paginação; detalhe com interfaces e serviços. |
| `metrics.py` | Última amostra por métrica; série por janela. |
| `incidents.py` | Lista por severidade/status; detalhe com eventos. |
| `audit.py` | Eventos por ator, ação e janela. |

Regras aplicadas: ordenação determinística, total separado da página, ausência de métrica vira `null`, e `limit` mantém as amostras mais recentes da série.

## Erros

Toda falha usa o mesmo envelope, inclusive 404 de rota inexistente e 500 inesperado:

```json
{
  "error": {
    "code": "not_found",
    "message": "Recurso não encontrado.",
    "details": {},
    "trace_id": "4f1c2b7e8a9d"
  }
}
```

| HTTP | Código | Uso |
|:--|:--|:--|
| `400` | `invalid_request` | Requisição malformada. |
| `401` | `unauthorized` | Sem sessão válida. |
| `403` | `forbidden` | Sem permissão. |
| `404` | `not_found` | Inexistente ou não acessível. |
| `405` | `method_not_allowed` | Método não suportado. |
| `409` | `conflict` | Conflito de estado. |
| `422` | `validation_error` | Corpo/parâmetro inválido; `details.fields` é seguro. |
| `429` | `rate_limited` | Limite excedido. |
| `500` | `internal_error` | Falha inesperada, sem stack trace na resposta. |

- Use `raise ApiError(status, code, message, details)` para erros de aplicação.
- `X-Trace-Id` acompanha toda resposta, inclusive erro.
- O log JSON registra o tipo da exceção, sem stack trace no corpo da resposta; outros handlers de logging podem ter políticas diferentes.

## Autenticação em construção

`app/core/credentials.py` contém primitivas internas testadas: Argon2id com salt aleatório (64 MiB, 3 iterações, paralelismo 4) e tokens opacos de 32 bytes com hash SHA-256. `app/core/sessions.py` contém criação, validação, revogação e rotação com detecção de reuso; a migração `0002` guarda hashes consumidos. Os endpoints HTTP de login, refresh e logout são **experimentais** e as rotas de dados exigem access token. O comando inicial é parcial; autorização por recurso e proteção de proxy continuam pendentes em `CORE-12` e `SEC-07`. Os usuários das fixtures não possuem senhas válidas. A retenção e limpeza dos hashes consumidos ainda precisam de política e implementação; a retenção de auditoria é manual (abaixo).

O limitador interno `app/core/auth_rate_limit.py` usa contadores persistentes no SQLite (`0003`), com janela fixa de cinco minutos: até 30 tentativas por origem e 10 por usuário no login; refresh tem limite de 30 por origem. Está conectado aos endpoints experimentais e usa o endereço de conexão direta, sem confiar em cabeçalhos de proxy. A política de proxy confiável continua pendente. Contadores usam hashes pseudonimizados, não anônimos; janelas antigas são removidas na próxima tentativa. O backend ainda não está pronto para exposição pública.

`app/core/authorization.py` fornece dependências experimentais que validam a sessão e aplicam escopos `viewer`/`admin`, negando permissões desconhecidas. As rotas de inventário usam `assets:read`, as de métricas usam `metrics:read` e as de incidentes usam `incidents:read`. Todas registram as consultas autorizadas. Autorização granular por recurso e revisão de segurança continuam pendentes (`CORE-12`).

### Inventário experimental (`CORE-08`)

`GET /api/v1/assets` aceita `limit`, `offset`, `site_id`, `status`, `type` e `q`; `GET /api/v1/assets/{asset_id}` retorna interfaces e serviços. Ambos exigem Bearer de sessão `viewer` ou `admin` e consultam somente o banco local, sem acessar equipamento ou adaptador externo. Leituras e recursos inexistentes após autenticação são auditados, sem query nem token. Se a gravação de auditoria falhar, os dados não são devolvidos. Dados das fixtures são sintéticos e históricos.

O seed completo contém usuários com hashes inválidos e exige banco vazio; não combina com o provisionamento de administrador. Para testar **somente o inventário** após criar o administrador, existe uma alternativa local:

```bash
../.venv/bin/python -m app.mock_inventory
```

Esse comando aceita apenas `NETRA_ENV=development` e SQLite; carrega quatro ativos, interfaces e serviços do adaptador mock, sem métricas ou incidentes. Ele exige inventário vazio e não remove nem altera usuários, sessões ou auditoria. Caso já haja dados de inventário, recusa a operação; falhas revertem a importação. Use exclusivamente banco de desenvolvimento descartável. Os testes `QA-03` cobrem provisionamento, importação mock e consulta autenticada sem rede. Este comando não usa equipamentos reais; para isso há as [integrações somente leitura](../docs/operations/INTEGRACOES.md). O scheduler não inicia com a API.

### Métricas experimentais (`CORE-09`)

`GET /api/v1/assets/{asset_id}/metrics/latest` devolve a amostra mais recente por métrica; `metric` é opcional. `GET /api/v1/assets/{asset_id}/metrics?metric=...` devolve a série ordenada, com janela padrão de uma hora, máximo de sete dias e `limit` de 1 a 1000 (as amostras mais recentes são mantidas). Datas exigem fuso explícito. Ativo inexistente retorna **404** e é auditado como negado. A ausência de amostras retorna coleção vazia, nunca valor zero inventado. Ambas as rotas exigem `metrics:read`, consultam somente o banco local e auditam a leitura; a gravação da auditoria precisa concluir para os dados serem entregues. Não há coleta, agregação, retenção automática nem conexão com equipamentos reais.

### Incidentes experimentais (`CORE-10`)

`GET /api/v1/incidents` lista incidentes priorizados por severidade e recência, com filtros `status`, `severity` e `asset_id` e paginação de 1 a 200. `GET /api/v1/incidents/{incident_id}` devolve o incidente com a linha do tempo ordenada. Ambos exigem `incidents:read`, consultam somente o banco local e auditam a leitura; ativo ou incidente inexistente retorna **404**. Incidentes resolvidos continuam consultáveis. O método `PATCH` do contrato **não** está implementado: o MVP é somente leitura e nenhuma transição de estado é executada pelo app ou pela IA. Reconhecer ou resolver exigirá autorização própria, confirmação humana, auditoria e limites.

### Auditoria e retenção (`CORE-13`)

`GET /api/v1/audit` é exclusivo de `admin` (`audit:read`) e aceita `limit`, `offset`, `actor_id`, `action`, `from` e `to`. Datas exigem fuso explícito; janela invertida retorna **400**. A consulta é somente leitura e não contém senha, token, query nem payload. O próprio acesso à auditoria é registrado como leitura. Login, refresh e logout registram sucesso, recusa ou bloqueio; as leituras de ativos, métricas, incidentes e auditoria também são registradas. Como o enum do contrato não possui `refresh`, a continuação de sessão usa `action=login` com `resource_type=session_refresh`, o que mantém o filtro de login sem alterar o contrato. O login e o logout gravam o evento na mesma transação da sessão ou revogação; o refresh grava sucesso ou recusa junto da rotação. Falhas de validação anteriores ao endpoint ainda não geram evento.

O comando abaixo aplica a retenção manual de **90 dias** por padrão. Sem `--apply`, apenas simula e não apaga nada. Com `--apply`, remove eventos mais antigos e registra a manutenção como `config_change`; o mínimo aceito é 30 dias.

```bash
cd server
../.venv/bin/python -m app.audit_retention
../.venv/bin/python -m app.audit_retention --apply
```

A retenção ainda não é agendada automaticamente, não exporta eventos antes de apagar e não substitui backup. Limpeza dos hashes de refresh consumidos permanece pendente.

## Configuração

Variáveis com prefixo `NETRA_` (ver [`.env.example`](.env.example)):

| Variável | Default | Uso |
|:--|:--|:--|
| `NETRA_ENV` | `development` | Ambiente declarado |
| `NETRA_VERSION` | `0.1.0` | Versão exposta em `/health` |
| `NETRA_API_PREFIX` | `/api/v1` | Prefixo das rotas |
| `NETRA_DATABASE_URL` | `sqlite:///./data/netra.db` | Banco do MVP (ainda não usado) |
| `NETRA_LOG_LEVEL` | `INFO` | Nível do logging JSON |
| `NETRA_AUDIT_RETENTION_DAYS` | `90` | Retenção manual de auditoria (30–3650 dias) |

Segredos reais nunca entram no repositório (`SEC-03`). O `.env` é ignorado pelo Git.

## Logs

Cada requisição gera uma linha JSON com `trace_id`, método, caminho, status e duração:

```json
{"ts":"2026-12-07T14:02:11Z","level":"INFO","logger":"netra.access","message":"request completed","trace_id":"7bae8e589fab0db3","method":"GET","path":"/api/v1/health","status_code":200,"duration_ms":10.86,"event":"request"}
```

Regras:

- `X-Request-ID` válido (até 64 caracteres `[A-Za-z0-9._-]`) é reaproveitado; inválido é substituído.
- A resposta sempre inclui `X-Trace-Id`.
- Query string, headers, corpo, token, senha e mensagem de exceção **não** entram no log; o formato JSON registra apenas o tipo da exceção.
- O access log padrão do Uvicorn é desativado porque incluiria a query string; `httpx`/`httpcore` ficam em `WARNING` para não registrar a URL completa.

## Estrutura

```text
server/
├── app/
│   ├── main.py          # app FastAPI, docs e OpenAPI
│   ├── db.py            # engine, sessão e Base
│   ├── models.py        # modelos do Core e sessões
│   ├── seed.py          # carrega as fixtures sintéticas
│   ├── repositories/    # consultas read-only
│   ├── api/
│   │   ├── errors.py    # envelope 4xx/5xx
│   │   ├── health.py    # /health e /health/ready
│   │   └── models.py    # modelos de resposta
│   └── core/
│       ├── config.py    # Settings (NETRA_*)
│       └── logging.py   # JSON + trace_id
├── migrations/          # Alembic: env.py + versions/0001
├── tests/
│   ├── conftest.py
│   ├── test_errors.py
│   ├── test_health.py
│   ├── test_logging.py
│   ├── test_repositories.py
│   └── test_seed.py
├── alembic.ini
├── pyproject.toml
└── .env.example
```

## Próximos passos

| Tarefa | Objetivo |
|:--|:--|
| `CORE-11` | Autenticação (login, refresh e logout) |
| `CORE-12` | Autorização por recurso e revisão de escopos |
| `CORE-13` | Auditoria de refresh e política de retenção |

> [!NOTE]
> O gerador OpenAPI do FastAPI está fixado em **3.0.3** para bater com o contrato. `scripts/check_contracts.py` verifica versão, rotas, status e schemas no CI (`CON-09`).

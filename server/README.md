> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Contratos](https://github.com/DevFalconszz/netra/blob/main/contracts/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md)

# ⬡ NETRA Core

Backend FastAPI do NETRA. **Estado: esqueleto em implementação** — existem apenas saúde e documentação OpenAPI. Inventário, métricas, incidentes, autenticação e persistência são planejados (M2).

> [!IMPORTANT]
> Nada aqui atende tráfego real. `GET /health/ready` responde **503** de propósito enquanto o banco não existe (`CORE-05`). Isso é honestidade de estado, não bug.

## O que já funciona

| Recurso | Rota | Tarefa | Estado |
|:--|:--|:--|:--|
| Liveness | `GET /api/v1/health` | `CORE-04` | ✅ 200 |
| Readiness | `GET /api/v1/health/ready` | `CORE-04` | ✅ 503 até o banco existir |
| OpenAPI | `GET /api/v1/openapi.json` | `CORE-01` | ✅ 200 |
| Swagger UI | `GET /api/v1/docs` | `CORE-01` | ✅ 200 |
| Config por ambiente | `NETRA_*` + `.env` | `CORE-02` | ✅ |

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
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

Depois acesse:

- `http://127.0.0.1:8000/api/v1/health`
- `http://127.0.0.1:8000/api/v1/docs`

## Testar

```bash
cd server
../.venv/bin/pytest
```

Cobertura atual: liveness, readiness honesto, OpenAPI, docs e leitura de configuração por ambiente.

## Configuração

Variáveis com prefixo `NETRA_` (ver [`.env.example`](.env.example)):

| Variável | Default | Uso |
|:--|:--|:--|
| `NETRA_ENV` | `development` | Ambiente declarado |
| `NETRA_VERSION` | `0.1.0` | Versão exposta em `/health` |
| `NETRA_API_PREFIX` | `/api/v1` | Prefixo das rotas |
| `NETRA_DATABASE_URL` | `sqlite:///./data/netra.db` | Banco do MVP (ainda não usado) |

Segredos reais nunca entram no repositório (`SEC-03`). O `.env` é ignorado pelo Git.

## Estrutura

```text
server/
├── app/
│   ├── main.py          # app FastAPI, docs e OpenAPI
│   ├── api/
│   │   ├── health.py    # /health e /health/ready
│   │   └── models.py    # modelos de resposta
│   └── core/
│       └── config.py    # Settings (NETRA_*)
├── tests/
│   └── test_health.py
├── pyproject.toml
└── .env.example
```

## Próximos passos

| Tarefa | Objetivo |
|:--|:--|
| `CORE-05` | Banco SQLite + Alembic; readiness passa a 200 |
| `CORE-03` | Logging estruturado com trace id |
| `CORE-06` | Modelos e repositórios read-only |
| `CON-09` | Contract tests comparando `openapi.yaml` com a implementação |

> O contrato está em **OpenAPI 3.0.3**, mas o FastAPI gera **3.1.0**. Alinhar isso é parte de `CON-09`; não é considerado resolvido ainda.

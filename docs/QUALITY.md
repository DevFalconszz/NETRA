> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Contratos](https://github.com/DevFalconszz/netra/blob/main/contracts/README.md) · [Core](../server/README.md)

# 🧪 NETRA · Estratégia de testes

Como o NETRA verifica o que afirma. O documento separa o que é **implementado e testado** do que é **planejado**; nenhum teste com dados sintéticos prova operação com equipamento real.

## Objetivos

1. Impedir que uma rota, schema ou exemplo do contrato divirja da implementação.
2. Cobrir os fluxos de autenticação, leitura e auditoria com dados sintéticos reproduzíveis.
3. Falhar cedo em regressões de segurança óbvias: token vazado, PII em log, escopo ausente.
4. Manter a suíte rápida, determinística e executável sem rede, equipamento ou Android.

**Fora do escopo atual:** carga concorrente, caos, DAST, teste em aparelho Android, integração com UniFi/pfSense e validação de TLS real. Há apenas uma medição sequencial sintética de referência.

## Pirâmide adotada

| Nível | O que cobre | Ferramenta | Estado |
|:--|:--|:--|:--|
| Unitário | Credenciais, sessões, rate limit, seed, adaptadores e taxonomia de erros. | `pytest` | ✅ implementado |
| Integração | Repositórios sobre SQLite migrado; rotas via `TestClient` com banco temporário. | `pytest`, `httpx`/`TestClient`, Alembic | ✅ implementado |
| Contrato | OpenAPI 3.0.3, exemplos, fixtures e paridade de operações/status. | `check_contracts.py`, `jsonschema`, `openapi-spec-validator` | ✅ no CI |
| Compatibilidade | Diferenças entre versões do contrato. | `oasdiff` fixado + cenários sintéticos | ✅ no CI de pull request |
| Container | Build, migrações no start, readiness e volume. | Docker/Compose | ✅ manual local |
| E2E | Cliente Kotlin JVM → Core TLS → dados sintéticos. | `scripts/test_mobile_integration.py` | 🟡 validado localmente na JVM; interface e runtime Android pendentes |
| Segurança | SAST/DAST e casos negativos ampliados. | A definir | ⬜ `SEC-13`, `QA-06` |
| Desempenho | Listagem sequencial de 200 ativos sintéticos por TestClient. | `app.qa.benchmark` | 🟡 baseline local; carga concorrente pendente (`QA-07`) |

A base é larga porque o cliente Android ainda é experimental e não foi validado em dispositivo; a pirâmide será reequilibrada quando o app e as integrações reais forem testados. Não tratar a contagem atual como meta final.

## Ferramentas e isolamento

- **Python 3.10+** com dependências de `server[dev]`; ambiente em `.venv`.
- **Lint com `ruff`** (também em `server[dev]`), regras `E4`, `E7`, `E9`, `F` e `I` definidas em `ruff.toml`; sem regra de comprimento de linha e sem formatação automática.
- **Cobertura com `pytest-cov`**: `make coverage` mede linhas e ramos de `server/app` na suíte local. O CI usa limite provisório agregado de 85%; o relatório individual também deve ser revisado, pois um total alto não cobre automaticamente caminhos de segurança nem testes de outros processos.
- **SQLite temporário por teste**: `migrated_engine` aplica todas as migrações Alembic em `tmp_path`; nenhum teste toca `server/data/netra.db`.
- **Sobrescrita de dependência**: `app.dependency_overrides[get_db]` isola cada sessão; overrides são removidos no `finally`.
- **Dados sintéticos**: seed carrega as fixtures versionadas e recusa banco não vazio.
- **Relógio fixo onde importa**: o teste de rate limit fixa `time.time` para não cruzar a janela de 300 s; o seed não usa o relógio para `received_at`.
- **Sem rede**: mock e testes de API não fazem chamadas externas. `httpx`/`httpcore` ficam em `WARNING` para não registrar URL ou query.

## Comandos

Com GNU Make, `make install` prepara o ambiente e `make check` roda lint, links locais, estrutura básica HTML, fixtures, contrato e testes. `make help` lista os comandos; `OASDIFF_BIN=/caminho/oasdiff make compatibility` executa separadamente os cenários de compatibilidade. O Makefile usa shell Unix; Windows não foi validado. O verificador de documentação não cobre ortografia, links externos, âncoras Markdown ou conformidade HTML completa; veja o [guia de estilo](STYLE.md).

```bash
# lint (raiz do repositório)
.venv/bin/ruff check server scripts contracts/fixtures/validate.py

# suíte do Core
cd server
../.venv/bin/pytest

# contrato + exemplos + fixtures + paridade com a implementação
cd ..
.venv/bin/python scripts/check_contracts.py

# compatibilidade entre versões (binário oasdiff 1.42.0)
OASDIFF_BIN=/caminho/oasdiff .venv/bin/python scripts/test_api_compatibility.py

# container e readiness local
NETRA_PORT=18081 docker compose up --build -d
curl http://127.0.0.1:18081/api/v1/health/ready
docker compose down -v
```

O workflow [Contracts & Core tests](../.github/workflows/contracts.yml) executa testes e contrato em pushes e pull requests que tocam `server/`, `contracts/` ou `scripts/`. A proteção de `main` exigindo esse check ainda é uma configuração pendente.

## Cobertura por área

| Área | Evidência | Lacuna |
|:--|:--|:--|
| Saúde e readiness | `test_health.py` | Sem teste de dependência externa real. |
| Autenticação | `test_auth_api.py`, `test_sessions.py`, `test_credentials.py`, `test_auth_rate_limit.py` | Sem MFA, recuperação ou revogação administrativa em massa. |
| Autorização | `test_authorization.py` e rotas com escopo | Sem autorização por recurso nem revisão independente. |
| Inventário | `test_assets_api.py` | Sem adaptador real. |
| Métricas | `test_metrics_api.py` | Sem coleta, agregação ou retenção automática. |
| Incidentes | `test_incidents_api.py` | `PATCH` fora do MVP. |
| Auditoria | `test_audit_api.py`, `test_audit_retention.py` | Sem exportação, agendamento ou revisão de PII com dados reais. |
| Seed e fixtures | `test_seed.py`, `scripts/check_contracts.py` | Sem dataset de volume. |
| Listas | `test_list_conventions.py` | Sem teste de concorrência de escrita (MVP é leitura). |
| Polling e scheduler | `test_polling_policy.py`, `test_synthetic_scheduler.py` | Scheduler sintético isolado com contadores voláteis, sem persistência nem coordenação entre processos; timeout não cancela chamada bloqueada. |
| Métricas canônicas | `test_metric_normalization.py` | Validação na fronteira do adaptador; tradução por fornecedor e revalidação de dados já persistidos não implementadas. |
| Regras e cenários sintéticos | `test_sentinel_rules.py`, `test_telemetry_scenarios.py` | Avaliação em memória; não cria incidentes nem executa regras periodicamente. |
| Deduplicação e snooze | `test_sentinel_silencing.py` | Política em memória; sem persistência, integração ou notificações reais. |
| Retenção de métricas | `test_metric_retention.py` | SQLite e execução manual; sem agendamento nem backup automático. |
| Resiliência sintética | `test_resilience.py`, `test_adapter_runner.py` | Recuperação e retry locais; sem testes de rede real, isolamento de processo ou caos. |
| Cliente Android experimental | Testes JVM de URL, HTTPS mock, refresh serializado e integração `scripts/test_mobile_integration.py` contra Core TLS temporário. | Sem testes de UI ou execução em dispositivo; identidade da instalação e armazenamento seguro pendentes. |
| Replay sintético Sentinel | `server/tests/test_synthetic_replay.py` integra adaptador mock, avaliador e simulação de deduplicação em memória; cobre transições, repetição e ausência de efeitos nos incidentes do mock. | Não simula ciclos ausentes, snooze, scheduler, envio, persistência nem fontes reais. |
| Container | Validação manual registrada no [runbook](../server/README.md) | Sem teste automatizado em CI. |

Em 10/12/2026, `make coverage` executou 215 testes e mediu **91,23% agregado de linhas e ramos** em `server/app` no Python 3.10. Esse valor é um retrato local, não uma garantia para outros ambientes. O mínimo de 85% é provisório, não uma meta acordada; sua revisão permanece em `QA-02`. O relatório aponta lacunas, por exemplo, em comandos CLI e tratamento de erros. Scripts fora de `server/app`, Android, subprocessos e equipamentos reais não integram essa medição.

### Baseline de desempenho sintético

Em 10/12/2026, `make benchmark` (equivalente a `cd server && ../.venv/bin/python -m app.qa.benchmark --requests 100`) criou SQLite temporário, aplicou migrações, gerou 200 ativos fictícios e mediu 100 chamadas sequenciais autenticadas de `GET /assets?limit=200` via TestClient, após uma chamada de aquecimento. No ambiente local Linux x86_64, Python 3.10.12, Intel Core i5-3470, 4 CPUs visíveis: **p95 34,09 ms**, zero respostas não-200. O percentil usa a posição `ceil(0,95 × N)` na lista ordenada; inclui processamento da aplicação e auditoria local, sem transporte TCP.

O valor ficou abaixo da hipótese `NFR-01` de 300 ms **nessa única execução**, mas não valida carga concorrente, rede, outros hosts ou produção. A ferramenta usa banco temporário, não modifica o banco configurado e não mede throughput sob carga. A meta e o relatório de carga mais amplo permanecem em `QA-07`.

## Regras para novos testes

1. Todo endpoint implementado entra com sucesso, `401`, `403` quando aplicável, `404`/`422`/`400` relevantes e auditoria.
2. Todo evento de auditoria novo precisa de teste que prove ausência de senha, token e payload.
3. Teste de contrato não substitui teste de comportamento; os dois são necessários.
4. Nada de `sleep` para sincronizar; use banco temporário, relógio fixo ou barreira explícita.
5. Teste que dependa de ordem de lista deve declarar o desempate; a convenção está no [guia de contratos](../contracts/README.md).
6. Falha intermitente é bug: corrigir a origem ou tornar o teste determinístico, não repetir até passar.
7. Não usar dados reais, IP público, MAC real, credencial ou topologia de cliente em fixture.

## Critérios para avançar de marco

- **M2:** suíte do Core verde, contrato validado no CI, seed reproduzível e fluxo autenticado de leitura coberto. Ainda falta o app Android para E2E.
- **M3:** adaptadores reais com testes de timeout, erro e reconexão; nenhum teste com equipamento de produção.
- **M4:** TLS/proxy e autenticação do gateway testados; DAST básico (`SEC-13`).
- **M5:** operações supervisionadas com confirmação, auditoria e recuperação testadas antes de qualquer escrita real.

## Pendências registradas

| Tarefa | O que falta |
|:--|:--|
| `QA-02` | Revisar e acordar meta de cobertura; medição local e gate provisório de 85% adicionados ao workflow. |
| `QA-05` | Fluxo Kotlin/Core validado na JVM; falta executar UI e fluxo completo em dispositivo Android. |
| `QA-06` | Casos negativos de authz e revisão de segurança. |
| `QA-07` | Baseline sequencial sintético registrado; faltam teste concorrente e relatório de carga mais amplo. |
| `QA-12` | Relatório de qualidade por release. |
| `SEC-13` | SAST/DAST no pipeline. |
| `INFRA-04` | Lint e testes rodam no CI; falta configurar a proteção de `main` exigindo o check. |

> Este documento descreve a estratégia; a evidência executável está nos testes e no CI. Se um comando ou cobertura mudar, atualize os dois na mesma entrega.

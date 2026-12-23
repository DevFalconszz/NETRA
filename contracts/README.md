> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md) · [AuthZ](https://github.com/DevFalconszz/netra/blob/main/docs/security/AUTHZ.md)

# 🔌 NETRA · Contratos da API

Contrato **v0** da API do Core. Ele é a fronteira entre app, Core, adaptadores e testes.

> [!IMPORTANT]
> Estado: **parcialmente implementado**: saúde, readiness, autenticação experimental, inventário, métricas, incidentes, auditoria, integrações somente leitura e ações (experimentais, desligadas por padrão) existem no Core. `PATCH /incidents/{id}` está no contrato, mas **não** foi implementado no MVP. Compatibilidade e testes continuam em evolução; ver [server/](../server/README.md) e [exemplos da API](../docs/API.md).

O contrato é servido por cada Core Master e consumido por cliente Android após seleção de instalação, validação de identidade e TLS. Cada Core mantém contas e sessões próprias. Provisionamento inicial, identidade de instalação, consulta/revogação administrativa de sessões e descoberta/QR ainda não têm contrato nem implementação; serão definidos sem pressupor que descoberta ou QR provem identidade (`SETUP-01..04`, `MOB-13..16`). Não adicionar rotas hipotéticas ao OpenAPI como se estivessem prontas.

## Arquivos

| Arquivo | Conteúdo |
|:--|:--|
| [openapi.yaml](openapi.yaml) | Especificação OpenAPI 3.0.3 com rotas, schemas, exemplos e erros. |
| [fixtures/](fixtures/README.md) | Dataset sintético determinístico (ativos, métricas, incidentes) e validador. |
| [docs/API.md](../docs/API.md) | Exemplos de request/response por endpoint, derivados do contrato e do seed. |
| [SDK-EVALUATION.md](SDK-EVALUATION.md) | Avaliação do gerador Kotlin e condições de adoção; nenhum SDK publicado. |

Schemas vivem em `components/schemas` dentro do OpenAPI para evitar duplicação. As tarefas `CON-02`, `CON-03` e `CON-04` são atendidas por esses componentes.

## Versão e base

| Item | Valor |
|:--|:--|
| Versão do contrato | `0.1.0` |
| Prefixo | `/api/v1` |
| Formato | JSON UTF-8 |
| Datas | ISO 8601 em UTC |
| IDs | UUID v4 em texto |
| Autenticação | Bearer token opaco (ADR 0003) |

## Autenticação

| Rota | Auth | Papel |
|:--|:--|:--|
| `GET /health`, `GET /health/ready` | Pública | — |
| `POST /auth/login` | Pública, com rate limit | — |
| `POST /auth/refresh` | Refresh token | — |
| `POST /auth/logout` | Access token | viewer/admin |
| Demais rotas | Access token | viewer/admin, conforme escopo |
| `PATCH /incidents/{id}` | Access token | admin |
| `GET /audit` | Access token | admin |

Regras completas em [docs/security/AUTHZ.md](../docs/security/AUTHZ.md).

```http
Authorization: Bearer <access_token>
```

## Endpoints

| Método | Rota | Resumo | Requisito |
|:--|:--|:--|:--|
| `GET` | `/health` | Saúde do processo | `FR-01` |
| `GET` | `/health/ready` | Prontidão e dependências | `FR-01` |
| `POST` | `/auth/login` | Login | `FR-09` |
| `POST` | `/auth/refresh` | Renovação rotativa | `FR-09` |
| `POST` | `/auth/logout` | Logout e revogação | `FR-09` |
| `GET` | `/assets` | Lista de ativos | `FR-02` |
| `GET` | `/assets/{asset_id}` | Detalhe do ativo | `FR-03` |
| `GET` | `/assets/{asset_id}/metrics/latest` | Métricas atuais | `FR-04` |
| `GET` | `/assets/{asset_id}/metrics` | Histórico | `FR-05` |
| `GET` | `/incidents` | Lista de incidentes | `FR-06` |
| `GET` | `/incidents/{incident_id}` | Detalhe e linha do tempo | `FR-07` |
| `PATCH` | `/incidents/{incident_id}` | Transição de estado (admin) — **não implementada** | `FR-07` |
| `GET` | `/audit` | Auditoria (admin) | `FR-11` |
| `GET` | `/integrations`, `/integrations/link`, `/integrations/pfsense`, `/integrations/unifi` | Leitura de pfSense/UniFi | `ADP-13` |
| `GET` | `/integrations/unifi/clients` | Clientes do UniFi (admin) | `ADP-13` |
| `GET` | `/actions/status` | Modo e catálogo | `AUTO-01` |
| `POST` | `/actions/preview`, `/actions/execute` | Pré-visualizar e executar (admin) | `AUTO-07`, `AUTO-04` |
| `GET` | `/actions/executions`, `/actions/executions/{execution_id}` | Histórico (admin) | `AUTO-06` |

## Paginação, filtros e ordenação

Convenção única para as listas do Core (`CON-06`). Ela descreve o que já está implementado; não introduz parâmetro novo.

**Paginação.** Listas de recursos usam `limit` (1–200, padrão 50), `offset` (≥ 0, padrão 0) e devolvem `pagination: {limit, offset, total}`. `total` conta todos os itens que atendem aos filtros, antes da página. `offset` além do total devolve `data: []`, nunca erro. `limit`/`offset` fora da faixa retornam `422`.

**Filtros.** Filtros de enum, UUID e texto exato são combinados com AND. `q` em `/assets` é busca parcial, sem diferenciar maiúsculas, sobre o nome; `%` e `_` são tratados como literais. Parâmetro de filtro desconhecido é ignorado pelo FastAPI e não pode ser usado como contrato. Valor fora do enum ou UUID inválido retorna `422`.

**Datas.** `from` e `to` são inclusivos e exigem fuso explícito; sem fuso retornam `400`. Janela invertida retorna `400`. Em métricas, a janela padrão é de 1 hora e o máximo é de 7 dias; em auditoria, a ausência de janela não limita o período.

**Ordenação.** Cada lista tem ordem fixa, sem parâmetro `sort`, e um desempate estável por `id` para que a paginação não repita nem pule itens:

| Lista | Ordem | Desempate |
|:--|:--|:--|
| `GET /assets` | `name` ascendente | `id` ascendente |
| `GET /incidents` | severidade (`critical` → `low`) e `opened_at` descendente | `id` ascendente |
| `GET /audit` | `created_at` descendente | `id` ascendente |
| `GET /assets/{id}/metrics` | `captured_at` ascendente; `limit` mantém as amostras mais recentes | `id` |
| Eventos de um incidente | `created_at` ascendente | `id` ascendente |

Mudar a ordem padrão de uma lista é uma mudança de comportamento observável e exige análise de compatibilidade, documentação e teste na mesma entrega. Um parâmetro `sort` futuro só pode ser adicionado de forma opcional e compatível.

## Envelope de erro

Toda falha usa o mesmo formato:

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

| Código HTTP | Uso |
|:--|:--|
| `400` | Parâmetro inválido. |
| `401` | Sem token, token inválido ou sessão revogada. |
| `403` | Autenticado sem permissão. |
| `404` | Inexistente **ou** não acessível. |
| `409` | Transição de estado inválida. |
| `422` | Corpo válido em formato, inválido em regra. |
| `429` | Rate limit excedido. |
| `500` | Erro interno, sem stack trace. |

**Nunca** retornar senha, token, stack trace, caminho interno ou payload sensível em `details`.

## Schemas principais

| Schema | Campos essenciais | Tarefa |
|:--|:--|:--|
| `Asset` | `id`, `site_id`, `name`, `type`, `status`, `source`, timestamps | `CON-02` |
| `AssetDetail` | `Asset` + `interfaces`, `services` | `CON-02` |
| `MetricSample` | `asset_id`, `metric`, `value`, `unit`, `captured_at` | `CON-03` |
| `LatestMetrics` | `asset_id`, `captured_at`, `metrics{}` | `CON-03` |
| `MetricSeries` | `metric`, `unit`, `from`, `to`, `samples[]` | `CON-03` |
| `Incident` | `severity`, `status`, `title`, timestamps | `CON-04` |
| `IncidentDetail` | `Incident` + `events[]` | `CON-04` |
| `AuditEvent` | `action`, `resource_type`, `result`, `trace_id` | `FR-11` |
| `ErrorEnvelope` | `error.code`, `error.message`, `trace_id` | `CON-05` |

## Exemplos sintéticos

Ativo:

```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "site_id": "22222222-2222-4222-8222-222222222222",
  "name": "FW-EDGE-01",
  "type": "firewall",
  "vendor": "mock",
  "model": "NETRA-MOCK",
  "status": "healthy",
  "source": "mock",
  "last_seen_at": "2026-12-07T11:59:00Z",
  "created_at": "2026-12-01T09:00:00Z",
  "updated_at": "2026-12-07T11:59:00Z"
}
```

Métrica atual:

```json
{
  "asset_id": "11111111-1111-4111-8111-111111111111",
  "captured_at": "2026-12-07T11:59:00Z",
  "metrics": {
    "cpu": { "value": 23.5, "unit": "percent" },
    "latency": { "value": 12.4, "unit": "milliseconds" }
  }
}
```

Incidente:

```json
{
  "id": "33333333-3333-4333-8333-333333333333",
  "site_id": "22222222-2222-4222-8222-222222222222",
  "asset_id": "11111111-1111-4111-8111-111111111111",
  "severity": "high",
  "status": "open",
  "title": "Latência acima do limiar",
  "description": "Cenário sintético de degradação.",
  "opened_at": "2026-12-07T11:45:00Z",
  "acknowledged_at": null,
  "resolved_at": null
}
```

## Regras de consistência

1. `status = unknown` quando não há dado; nunca inferir `healthy`.
2. Métrica ausente é `null`, não `0`.
3. `404` também cobre recurso não acessível, para não vazar existência.
4. Listas são paginadas com `limit`, `offset` e `total`.
5. `PATCH /incidents` aceita apenas `acknowledged` e `resolved`.
6. Tokens e senhas nunca aparecem em resposta de erro ou log.
7. Campos novos entram opcionais e exigem análise de compatibilidade; remoção/renomeação exige nova geração de API quando publicada.

## Validação

```bash
python3 - <<'PY'
import yaml
spec = yaml.safe_load(open('contracts/openapi.yaml'))
print(spec['openapi'], len(spec['paths']), len(spec['components']['schemas']))
PY
```

Fixtures sintéticas:

```bash
python3 contracts/fixtures/validate.py
```

Contrato + exemplos + fixtures + paridade com a implementação:

```bash
.venv/bin/python scripts/check_contracts.py
```

O workflow [Contracts & Core tests](../.github/workflows/contracts.yml) roda essas validações e os testes do Core a cada push que toque `server/`, `contracts/` ou `scripts/`. O contrato é validado como OpenAPI 3.0.3 e o gerador do FastAPI está fixado nessa versão (`CON-09`).

### Compatibilidade entre versões (`CON-07`)

Em pull requests, o CI compara `contracts/openapi.yaml` com a versão da branch-base usando **oasdiff 1.42.0**, com versão e checksum fixados. Avisos e erros bloqueiam o check; referências externas são desativadas. Os testes sintéticos do próprio verificador cobrem contrato idêntico, mudança documental, remoção de endpoint, novo campo obrigatório e novo valor de enum em resposta.

Para executar localmente, instale oasdiff 1.42.0 de fonte confiável e use:

```bash
OASDIFF_BIN=oasdiff .venv/bin/python scripts/test_api_compatibility.py
oasdiff breaking /caminho/contrato-anterior.yaml contracts/openapi.yaml --allow-external-refs=false --fail-on WARN
```

Mesmo na fase `0.x`, o gate é conservador: uma quebra detectada requer análise e migração conforme o ADR. Alterações emergenciais exigem revisão explícita do mantenedor; não há exceção automática. Pushes diretos e execução manual não comparam com a branch-base, portanto proteger `main` e exigir o check no GitHub é uma configuração operacional **ainda pendente**. O verificador não detecta toda mudança semântica nem substitui revisão humana, testes de respostas reais ou testes do Android.

## Compatibilidade

| Mudança | Classificação |
|:--|:--|
| Campo opcional novo | Condicional: ver diferenças entre requisição e resposta no ADR. |
| Campo obrigatório novo | Quebra compatibilidade. |
| Remoção ou renomeação | Quebra compatibilidade. |
| Novo endpoint | Compatível. |
| Mudança de tipo ou enum | Potencialmente incompatível, inclusive nova opção em resposta. |
| Correção de exemplo | Compatível. |

Decisão arquitetural e regras completas em [ADR 0008](../docs/adr/0008-versionamento-api.md) (`ARCH-07`). O gate básico de compatibilidade em pull requests é `CON-07`; validação abrangente da implementação e do cliente continua pendente em `CON-09` e `QA-05`.

## Pendências conhecidas

| Item | Tarefa |
|:--|:--|
| Convenção de filtros/ordenação | `CON-06` |
| Cliente/SDK gerado | Avaliação `CON-11` concluída; adoção, implementação Android e validação seguem pendentes. |
| `PATCH /incidents/{id}` | Fora do MVP; exige autorização, confirmação e auditoria próprias. |

> O contrato é a fonte de verdade para o app e o Core. Mudou uma rota ou schema? Atualize este README, o `openapi.yaml` e os testes na mesma entrega.

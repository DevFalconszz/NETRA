> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Contratos](https://github.com/DevFalconszz/netra/blob/main/contracts/README.md) · [Core](../server/README.md)

# 🔌 NETRA · Exemplos da API

Exemplos de requisição e resposta por endpoint do Core. Eles refletem o contrato [`contracts/openapi.yaml`](../contracts/openapi.yaml) e o **seed sintético** descrito nas [fixtures](../contracts/fixtures/README.md). O contrato é a fonte de verdade; se um exemplo divergir, o contrato e os testes vencem.

> [!IMPORTANT]
> Estado real: as rotas de leitura, a autenticação e a auditoria são **experimentais**. A leitura de pfSense e UniFi tem validação real parcial e as ações só foram testadas com equipamentos falsos. Não há proxy confiável nem provisionamento completo, e o protótipo Android não foi validado em dispositivo. Os exemplos abaixo **não** comprovam operação em produção.
>
> Implementado: `GET /health`, `GET /health/ready`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /assets`, `GET /assets/{id}`, `GET /assets/{id}/metrics/latest`, `GET /assets/{id}/metrics`, `GET /incidents`, `GET /incidents/{id}`, `GET /audit`, as rotas [`/integrations`](#integrações) e [`/actions`](#ações).
>
> Planejado e **não implementado**: `PATCH /incidents/{id}`. O MVP é somente leitura e nenhuma transição de estado de incidente é executada por app ou IA.

## Base e convenções

| Item | Valor |
|:--|:--|
| Prefixo local | `http://127.0.0.1:8000/api/v1` |
| Prefixo no container | `http://127.0.0.1:8080/api/v1` |
| Versão do contrato | `0.1.0` |
| Formato | JSON UTF-8 |
| Datas | ISO 8601 com fuso explícito, normalizadas em UTC |
| IDs | UUID v4 em texto |
| Autenticação | Bearer token opaco (ADR 0003) |

Regras que valem para todos os exemplos:

- Toda rota de dados exige `Authorization: Bearer <access_token>`; `health`, `login` e `refresh` são públicos. `logout` exige access token.
- Listas de recursos (`/assets`, `/incidents`, `/audit`) usam `limit` (1–200, padrão 50), `offset` (≥ 0) e devolvem `pagination: {limit, offset, total}`. A série de métricas tem limite e janela próprios, descritos abaixo.
- Ausência de dado é `null` ou coleção vazia, **nunca** zero inventado.
- Erros usam sempre o envelope `ErrorEnvelope` com `error.code`, `error.message`, `error.details` e `error.trace_id`.
- Nenhuma resposta, log ou exemplo contém senha, token, configuração de equipamento ou payload sensível.

## Saúde

### `GET /health`

```http
GET /api/v1/health
```

```json
{
  "status": "ok",
  "version": "0.1.0",
  "time": "2026-12-07T12:00:00Z"
}
```

`503` com `"status": "degraded"` indica processo degradado. A resposta não expõe stack trace.

### `GET /health/ready`

```http
GET /api/v1/health/ready
```

```json
{
  "status": "ready",
  "checks": {
    "database": "ok",
    "migrations": "ok"
  }
}
```

Readiness só retorna `200` depois das migrações. Sem banco ou com migração pendente, retorna `503` com `status: not_ready` e `checks` em `error`/`pending`.

## Autenticação

A sessão usa access token de **15 minutos** e refresh rotativo de **30 dias**. O refresh é de uso único: reutilizar um refresh já consumido revoga a sessão inteira.

### `POST /auth/login`

```http
POST /api/v1/auth/login
Content-Type: application/json
```

```json
{
  "username": "ana",
  "password": "senha-sintetica"
}
```

```json
{
  "access_token": "access_synthetic_token",
  "refresh_token": "refresh_synthetic_token",
  "token_type": "Bearer",
  "expires_in": 900,
  "refresh_expires_in": 2592000
}
```

Resposta `200` traz `Cache-Control: no-store`. Credencial inválida, usuário inexistente ou usuário desativado retornam o **mesmo** `401` genérico, sem revelar qual condição falhou. O login tem limite de 30 tentativas por origem e 10 por usuário em janela fixa de cinco minutos; exceder retorna `429` com `Retry-After`.

```json
{
  "error": {
    "code": "unauthorized",
    "message": "Credenciais inválidas.",
    "details": {},
    "trace_id": "4f1c2b7e8a9d"
  }
}
```

### `POST /auth/refresh`

```http
POST /api/v1/auth/refresh
Content-Type: application/json
```

```json
{
  "refresh_token": "refresh_synthetic_token"
}
```

A resposta `200` tem o mesmo formato do login, com um novo par de tokens. Refresh inválido, expirado ou reutilizado retorna `401` (`"Sessão inválida."`). Reuso de token consumido também revoga a sessão. O limite é de 30 tentativas por origem em cinco minutos.

### `POST /auth/logout`

```http
POST /api/v1/auth/logout
Authorization: Bearer <access_token>
```

Resposta `204` sem corpo. Repetir a chamada com o mesmo token já revogado retorna `401` (`"Sessão inválida."`); o estado no servidor continua revogado. A revogação e o evento de auditoria compartilham a transação.

## Inventário

### `GET /assets`

```http
GET /api/v1/assets?limit=2&status=healthy&type=firewall
Authorization: Bearer <access_token>
```

Parâmetros: `limit`, `offset`, `site_id`, `status`, `type` e `q` (busca por nome, até 120 caracteres). Ordenação padrão por nome.

```json
{
  "data": [
    {
      "id": "11111111-1111-4111-8111-111111111111",
      "site_id": "22222222-2222-4222-8222-222222222222",
      "name": "FW-EDGE-01",
      "type": "firewall",
      "vendor": "mock",
      "model": "NETRA-MOCK-FW",
      "status": "healthy",
      "source": "mock",
      "last_seen_at": "2026-12-07T12:00:00Z",
      "created_at": "2026-12-01T09:00:00Z",
      "updated_at": "2026-12-07T12:00:00Z"
    }
  ],
  "pagination": {
    "limit": 2,
    "offset": 0,
    "total": 1
  }
}
```

`status` usa `healthy`, `degraded`, `down` ou `unknown`. `unknown` significa ausência de dado, não saúde inferida. `source` é `mock`, `pfsense` ou `unifi`; no inventário, apenas `mock` é gravado hoje. As leituras de pfSense e UniFi saem pelas rotas [`/integrations`](#integrações) e não entram no inventário. Filtro inválido retorna `422`, não lista vazia silenciosa.

### `GET /assets/{asset_id}`

```http
GET /api/v1/assets/11111111-1111-4111-8111-111111111111
Authorization: Bearer <access_token>
```

```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "site_id": "22222222-2222-4222-8222-222222222222",
  "name": "FW-EDGE-01",
  "type": "firewall",
  "vendor": "mock",
  "model": "NETRA-MOCK-FW",
  "status": "healthy",
  "source": "mock",
  "last_seen_at": "2026-12-07T12:00:00Z",
  "created_at": "2026-12-01T09:00:00Z",
  "updated_at": "2026-12-07T12:00:00Z",
  "interfaces": [
    {
      "id": "33333333-3333-4333-8333-333333333331",
      "asset_id": "11111111-1111-4111-8111-111111111111",
      "name": "wan",
      "mac": "02:00:5e:10:00:01",
      "ip_address": "192.0.2.1",
      "prefix": 24,
      "vlan_id": null,
      "status": "up"
    }
  ],
  "services": [
    {
      "id": "44444444-4444-4444-8444-444444444441",
      "asset_id": "11111111-1111-4111-8111-111111111111",
      "name": "dns",
      "protocol": "udp",
      "port": 53,
      "state": "running"
    }
  ]
}
```

Ativo inexistente retorna `404` com o mesmo envelope de recurso não acessível, para não vazar existência. MAC e IP dos exemplos são sintéticos (`192.0.2.0/24`).

## Métricas

### `GET /assets/{asset_id}/metrics/latest`

```http
GET /api/v1/assets/11111111-1111-4111-8111-111111111111/metrics/latest
Authorization: Bearer <access_token>
```

```json
{
  "asset_id": "11111111-1111-4111-8111-111111111111",
  "captured_at": "2026-12-07T12:00:00Z",
  "metrics": {
    "cpu": { "value": 23.5, "unit": "percent" },
    "memory": { "value": 41.2, "unit": "percent" },
    "latency": { "value": 13.1, "unit": "milliseconds" },
    "packet_loss": { "value": 0.0, "unit": "percent" }
  }
}
```

O parâmetro opcional `metric` restringe a uma métrica (`cpu`, `memory`, `uptime`, `latency`, `packet_loss`). Ativo sem amostras retorna `captured_at: null` e `metrics: {}` — nunca valores inventados.

```json
{
  "asset_id": "11111111-1111-4111-8111-111111111114",
  "captured_at": null,
  "metrics": {}
}
```

### `GET /assets/{asset_id}/metrics`

```http
GET /api/v1/assets/11111111-1111-4111-8111-111111111111/metrics?metric=latency&from=2026-12-07T11:00:00Z&to=2026-12-07T12:00:00Z
Authorization: Bearer <access_token>
```

`metric` é obrigatório. `from` e `to` exigem fuso explícito; a janela padrão é de **1 hora** e o máximo é de **7 dias**. `limit` vai de 1 a 1000 (padrão 240) e mantém as amostras mais recentes. Datas ausentes usam a janela padrão relativa ao servidor.

```json
{
  "asset_id": "11111111-1111-4111-8111-111111111111",
  "metric": "latency",
  "unit": "milliseconds",
  "from": "2026-12-07T11:00:00Z",
  "to": "2026-12-07T12:00:00Z",
  "samples": [
    { "captured_at": "2026-12-07T11:58:00Z", "value": 11.8 },
    { "captured_at": "2026-12-07T11:59:00Z", "value": 12.4 },
    { "captured_at": "2026-12-07T12:00:00Z", "value": 13.1 }
  ]
}
```

Série vazia é `samples: []`. Data sem fuso, janela invertida ou acima de sete dias retorna `400`; métrica desconhecida ou `limit` fora da faixa retorna `422`; ativo inexistente retorna `404`.

## Incidentes

### `GET /incidents`

```http
GET /api/v1/incidents?limit=2&status=open
Authorization: Bearer <access_token>
```

Parâmetros: `limit`, `offset`, `status`, `severity` e `asset_id`. A ordenação padrão é por severidade (`critical`, `high`, `medium`, `low`) e, dentro dela, pela abertura mais recente. Incidentes resolvidos continuam consultáveis.

```json
{
  "data": [
    {
      "id": "66666666-6666-4666-8666-666666666661",
      "site_id": "22222222-2222-4222-8222-222222222222",
      "asset_id": "11111111-1111-4111-8111-111111111113",
      "severity": "critical",
      "status": "open",
      "title": "Perda de pacotes acima do limiar",
      "description": "Cenário sintético: AP-LOBBY-01 com perda de 6,5%.",
      "opened_at": "2026-12-07T11:53:00Z",
      "acknowledged_at": null,
      "resolved_at": null
    }
  ],
  "pagination": {
    "limit": 2,
    "offset": 0,
    "total": 1
  }
}
```

### `GET /incidents/{incident_id}`

```http
GET /api/v1/incidents/66666666-6666-4666-8666-666666666662
Authorization: Bearer <access_token>
```

```json
{
  "id": "66666666-6666-4666-8666-666666666662",
  "site_id": "22222222-2222-4222-8222-222222222222",
  "asset_id": "11111111-1111-4111-8111-111111111112",
  "severity": "high",
  "status": "acknowledged",
  "title": "Latência elevada no switch core",
  "description": "Cenário sintético: SW-CORE-01 acima de 100 ms.",
  "opened_at": "2026-12-07T11:45:00Z",
  "acknowledged_at": "2026-12-07T11:50:00Z",
  "resolved_at": null,
  "events": [
    {
      "id": "77777777-7777-4777-8777-777777777772",
      "incident_id": "66666666-6666-4666-8666-666666666662",
      "type": "opened",
      "message": "Regra de latência abriu o incidente.",
      "actor_id": null,
      "created_at": "2026-12-07T11:45:00Z"
    },
    {
      "id": "77777777-7777-4777-8777-777777777773",
      "incident_id": "66666666-6666-4666-8666-666666666662",
      "type": "acknowledged",
      "message": "Triagem iniciada.",
      "actor_id": "88888888-8888-4888-8888-888888888881",
      "created_at": "2026-12-07T11:50:00Z"
    }
  ]
}
```

`events[].type` é `opened`, `acknowledged`, `resolved` ou `note`. Incidente inexistente retorna `404`.

### `PATCH /incidents/{incident_id}` — planejado

O contrato descreve a transição para `acknowledged` ou `resolved`, exclusiva de `admin`, com corpo `{"status": "...", "note": "..."}`. **Não está implementado**: retorna `405`/erro de rota no Core atual. O app do MVP não altera estado de incidente. Reconhecer ou resolver exigirá autorização própria, confirmação humana, validação de transição, auditoria e limites.

## Auditoria

### `GET /audit`

```http
GET /api/v1/audit?limit=1&action=read
Authorization: Bearer <access_token de admin>
```

Exclusivo de `admin` (`audit:read`). Parâmetros: `limit`, `offset`, `actor_id`, `action`, `from` e `to`. Eventos vêm do mais recente para o mais antigo.

```json
{
  "data": [
    {
      "id": "99999999-9999-4999-8999-999999999992",
      "actor_id": "88888888-8888-4888-8888-888888888881",
      "action": "read",
      "resource_type": "incident",
      "resource_id": "66666666-6666-4666-8666-666666666662",
      "result": "success",
      "trace_id": "4f1c2b7e8a9d",
      "created_at": "2026-12-07T12:00:05Z"
    }
  ],
  "pagination": {
    "limit": 1,
    "offset": 0,
    "total": 1
  }
}
```

`action` é `read`, `login`, `logout` ou `config_change`; `result` é `success`, `denied` ou `error`. Como o contrato não tem ação `refresh`, a continuação de sessão é registrada como `action=login` com `resource_type=session_refresh`. A consulta à própria auditoria também é auditada. Datas sem fuso ou janela invertida retornam `400`. `viewer` recebe `403`.

Senhas, tokens, IP, query e payload não aparecem nos eventos. A retenção é manual, padrão de 90 dias, via `python -m app.audit_retention` (veja o [runbook do Core](../server/README.md)).

## Integrações

Leitura de pfSense e UniFi feita pelo Core ([guia](operations/INTEGRACOES.md)). Todas exigem `integrations:read` (`viewer` e `admin`), exceto a lista de clientes, que exige `clients:read` (só `admin`). Cada leitura é auditada. Nenhuma resposta traz credencial, URL interna, impressão digital ou MAC.

Equipamento não conectado **não é erro HTTP**: a resposta é `200` com `state` igual a `not_configured`, `credential_rejected`, `identity_changed`, `unsupported_version`, `unreachable`, `bad_response` ou `vault_error`; com tudo certo, `connected`.

| Rota | Conteúdo |
|:--|:--|
| `GET /integrations` | Estado, versão e horário de cada integração. |
| `GET /integrations/link` | Gateways de saída e situação geral (`ok`, `degraded`, `down`, `unknown`). |
| `GET /integrations/pfsense` | `data` com sistema, gateways, interfaces e serviços. |
| `GET /integrations/unifi` | `data` com site, dispositivos e totais de clientes. |
| `GET /integrations/unifi/clients` | `data` com nome, tipo, IP, horário de conexão e dispositivo de acesso. |

```http
GET /api/v1/integrations/link
Authorization: Bearer <access_token>
```

```json
{
  "state": "connected",
  "overall": "ok",
  "gateways": [
    { "name": "WAN_EXEMPLO", "status": "online", "latency_ms": 16.2, "loss_percent": 0, "jitter_ms": 0.4 }
  ],
  "retrieved_at": "2026-12-21T12:00:00Z"
}
```

Sem integração, `data` é `null`:

```json
{ "state": "not_configured", "version": null, "retrieved_at": "2026-12-21T12:00:00Z", "data": null }
```

## Ações

Modo de interação **experimental**, desligado por padrão, ligado só no computador do Core e testado apenas com equipamentos falsos ([guia](operations/ACOES.md)). `GET /actions/status` exige `integrations:read`; as demais rotas exigem `actions:execute` (só `admin`). O app envia o id de uma ação do catálogo e parâmetros validados, nunca comando ou endpoint.

| Rota | Uso |
|:--|:--|
| `GET /actions/status` | Modo (`read_only` ou `interactive`) e catálogo com o que está habilitado. |
| `POST /actions/preview` | Resolve o alvo sem escrever e devolve impacto e `preview_id` de uso único (2 minutos). |
| `POST /actions/execute` | Executa a pré-visualização, com senha e chave de idempotência; ações `T2` exigem digitar o nome do alvo. |
| `GET /actions/executions` | Histórico (`limit` de 1 a 100, padrão 30). |
| `GET /actions/executions/{execution_id}` | Acompanha uma execução (`executing`, `sent`, `verified`, `unverified` ou `failed`). |

Ids do catálogo: `unifi.device.restart`, `unifi.port.powercycle`, `pfsense.service.restart`, `pfsense.wol.send` e `pfsense.system.reboot`.

```json
{ "mode": "read_only", "changed_at": null, "actions": [] }
```

Corpo de `POST /actions/execute` (valores sintéticos):

```json
{
  "preview_id": "preview-sintetico-0001",
  "password": "senha-sintetica",
  "confirm_text": "AP-LOBBY-01",
  "idempotency_key": "chave-sintetica-000001"
}
```

Recusas usam o envelope de erro: `403` (modo somente leitura, ação não habilitada ou senha incorreta), `404` (ação, alvo ou pré-visualização inexistente), `409` (pré-condição, chave de ação ausente ou alvo ocupado), `429` (cooldown, teto por hora ou tentativas demais) e `502` (equipamento indisponível). Os schemas completos estão no [OpenAPI](../contracts/openapi.yaml).

## Erros

Formato único:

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

| HTTP | `code` típico | Quando |
|:--|:--|:--|
| `400` | `invalid_request` | Data sem fuso, janela invertida ou parâmetro fora de regra. |
| `401` | `unauthorized` | Sem token, token inválido, sessão revogada ou credencial inválida. |
| `403` | `forbidden` | Autenticado sem o escopo necessário. |
| `404` | `not_found` | Recurso inexistente **ou** não acessível. |
| `422` | `validation_error` | Formato válido, valor inválido (enum, UUID, faixa). |
| `429` | `rate_limited` | Limite de autenticação excedido; inclui `Retry-After`. |
| `500` | `internal_error` | Falha interna, sem stack trace. |

Exemplo de `401` sem token:

```json
{
  "error": {
    "code": "unauthorized",
    "message": "Autenticação necessária.",
    "details": {},
    "trace_id": "4f1c2b7e8a9d"
  }
}
```

Exemplo de `422` por valor inválido:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Dados inválidos.",
    "details": {
      "fields": [
        { "field": "status", "message": "Valor inválido." }
      ]
    },
    "trace_id": "4f1c2b7e8a9d"
  }
}
```

O header `X-Trace-Id` acompanha toda resposta e correlaciona o erro com o log JSON. O `trace_id` do corpo pode ser reaproveitado de `X-Request-ID` quando enviado.

## Limites conhecidos

- Não há TLS configurado por padrão, proxy confiável, CORS, versionamento de instalação nem descoberta de Core nesta camada; o exemplo local usa HTTP em `127.0.0.1`. TLS temporário com Uvicorn é usado apenas nos testes sintéticos documentados.
- Rate limit usa o endereço direto da conexão, sem confiar em cabeçalhos de proxy.
- A autorização ainda não é granular por recurso; os escopos atuais são por papel.
- Não há coleta periódica persistida, agregação nem retenção automática de métricas. A leitura de UniFi e pfSense é sob demanda, com cache curto, e não alimenta o inventário.
- `GET /audit` não exporta eventos e a retenção não é agendada.
- O protótipo Android ainda não foi validado em dispositivo; o cliente Kotlin foi exercitado contra Core TLS sintético na JVM.

## Veja também

- [Contrato OpenAPI](../contracts/openapi.yaml) e [guia de contratos](../contracts/README.md)
- [Runbook do Core](../server/README.md)
- [AuthN/AuthZ](security/AUTHZ.md)
- [Classificação de dados](security/DATA-CLASSIFICATION.md)
- [ADR 0003 — sessões opacas](adr/0003-autenticacao-sessao-opaca.md)
- [ADR 0008 — versionamento da API](adr/0008-versionamento-api.md)

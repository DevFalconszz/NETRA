> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Arquitetura](README.md) · [ADRs](../adr/README.md) · [Glossário](../GLOSSARY.md)

# 🗃️ NETRA · Modelo de dados

Modelo canônico do MVP. Vale para o banco SQLite e para os schemas da API. O app consome **este** modelo, nunca o formato bruto de um fornecedor.

> [!IMPORTANT]
> Todos os exemplos são sintéticos. IDs são UUID v4 em texto, timestamps em UTC e nenhum campo armazena segredo de equipamento.

## Diagrama entidade-relacionamento

```mermaid
erDiagram
    SITE ||--o{ ASSET : contains
    ASSET ||--o{ INTERFACE : has
    ASSET ||--o{ SERVICE : runs
    ASSET ||--o{ METRIC_SAMPLE : emits
    ASSET ||--o{ INCIDENT : relates
    INCIDENT ||--o{ INCIDENT_EVENT : records
    USER ||--o{ SESSION : owns
    USER ||--o{ AUDIT_EVENT : performs
    SITE ||--o{ INCIDENT : groups
```

## Entidades

### SITE

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID (texto) | PK. |
| `name` | texto | Obrigatório, 1–120 caracteres. |
| `description` | texto | Opcional. |
| `created_at` | timestamp UTC | Obrigatório. |

No MVP existe **um site** por instância. A tabela já existe para evitar migração destrutiva quando multi-site entrar.

### ASSET

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `site_id` | UUID | FK → `SITE`. |
| `name` | texto | Obrigatório. |
| `type` | enum | `firewall`, `switch`, `access_point`, `server`, `service`, `unknown`. |
| `vendor` | texto | Opcional; `mock` no MVP. |
| `model` | texto | Opcional. |
| `status` | enum | `healthy`, `degraded`, `down`, `unknown`. |
| `source` | enum | `mock`, `pfsense`, `unifi`. |
| `last_seen_at` | timestamp UTC | Nulo até a primeira coleta. |
| `created_at` | timestamp UTC | Obrigatório. |
| `updated_at` | timestamp UTC | Atualizado a cada mudança. |

**Regras**

- `status = unknown` quando não há métrica recente; nunca inferir `healthy`.
- `source` é obrigatório para rastrear a origem do dado.
- Nome e tipo são exibidos com rótulo textual no app.

### INTERFACE

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `asset_id` | UUID | FK → `ASSET`. |
| `name` | texto | Ex.: `eth0`, `wan`, `port-1`. |
| `mac` | texto | **Somente sintético** no MVP. |
| `ip_address` | texto | Pode ser nulo. |
| `prefix` | inteiro | 0–128; nulo se não houver IP. |
| `vlan_id` | inteiro | 1–4094; nulo se não aplicável. |
| `status` | enum | `up`, `down`, `unknown`. |

### SERVICE

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `asset_id` | UUID | FK → `ASSET`. |
| `name` | texto | Ex.: `dns`, `dhcp`, `https`. |
| `protocol` | enum | `tcp`, `udp`, `icmp`, `other`. |
| `port` | inteiro | 0–65535; nulo quando não se aplica. |
| `state` | enum | `running`, `stopped`, `unknown`. |

### METRIC_SAMPLE

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `asset_id` | UUID | FK → `ASSET`. |
| `metric` | enum | `cpu`, `memory`, `uptime`, `latency`, `packet_loss`. |
| `value` | decimal | Obrigatório. |
| `unit` | enum | `percent`, `seconds`, `milliseconds`, `bytes`. |
| `captured_at` | timestamp UTC | Obrigatório; indexado. |

**Regras**

- Ausência de amostra é `null` na API, não `0`.
- `latency` e `packet_loss` são medidas contra um alvo documentado.
- Retenção padrão do MVP: **7 dias** de amostras sintéticas, ajustável em `SENT-04`.

### INCIDENT

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `site_id` | UUID | FK → `SITE`. |
| `asset_id` | UUID | FK → `ASSET`, opcional para incidente de site. |
| `severity` | enum | `critical`, `high`, `medium`, `low`. |
| `status` | enum | `open`, `acknowledged`, `resolved`. |
| `title` | texto | Obrigatório. |
| `description` | texto | Opcional, sem dado sensível. |
| `opened_at` | timestamp UTC | Obrigatório. |
| `acknowledged_at` | timestamp UTC | Nulo até reconhecer. |
| `resolved_at` | timestamp UTC | Nulo até resolver. |

**Transições permitidas**

```text
open → acknowledged → resolved
open → resolved
resolved → (final)
```

Transição inválida retorna `409` padronizado (`CON-05`).

### INCIDENT_EVENT

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `incident_id` | UUID | FK → `INCIDENT`. |
| `type` | enum | `opened`, `acknowledged`, `resolved`, `note`. |
| `message` | texto | Sem PII. |
| `actor_id` | UUID | FK → `USER`; nulo para evento automático. |
| `created_at` | timestamp UTC | Obrigatório. |

### USER

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `username` | texto | Único, normalizado. |
| `password_hash` | texto | Argon2id; nunca retornado pela API. |
| `role` | enum | `admin`, `viewer`. |
| `created_at` | timestamp UTC | Obrigatório. |
| `disabled_at` | timestamp UTC | Nulo enquanto ativo. |

### SESSION

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `user_id` | UUID | FK → `USER`. |
| `access_hash` | texto | Hash SHA-256 do access token; nunca o token em claro. |
| `refresh_hash` | texto | Hash SHA-256 do refresh token. |
| `access_expires_at` | timestamp UTC | 15 minutos (ADR 0003). |
| `refresh_expires_at` | timestamp UTC | 30 dias, com rotação. |
| `device_label` | texto | Opcional; útil para revogação. |
| `created_at` | timestamp UTC | Obrigatório. |
| `revoked_at` | timestamp UTC | Nulo enquanto válida. |

### AUDIT_EVENT

| Campo | Tipo | Regra |
|:--|:--|:--|
| `id` | UUID | PK. |
| `actor_id` | UUID | FK → `USER`; nulo para sistema. |
| `action` | enum | `read`, `login`, `logout`, `config_change`. |
| `resource_type` | texto | Ex.: `asset`, `incident`, `session`. |
| `resource_id` | texto | ID do recurso; opcional. |
| `result` | enum | `success`, `denied`, `error`. |
| `trace_id` | texto | Correlação com logs. |
| `created_at` | timestamp UTC | Obrigatório; indexado. |

**Regra:** nunca armazenar payload completo, senha, token ou IP público real.

## Índices mínimos

| Tabela | Índice | Motivo |
|:--|:--|:--|
| `ASSET` | `(site_id, status)` | Dashboard por estado. |
| `ASSET` | `(name)` | Busca e ordenação. |
| `METRIC_SAMPLE` | `(asset_id, metric, captured_at)` | Série temporal. |
| `INCIDENT` | `(status, severity, opened_at)` | Lista priorizada. |
| `INCIDENT_EVENT` | `(incident_id, created_at)` | Linha do tempo. |
| `SESSION` | `(access_hash)`, `(refresh_hash)` | Validação e rotação. |
| `AUDIT_EVENT` | `(actor_id, created_at)` | Consulta por ator. |

## Convenções

| Tema | Convenção |
|:--|:--|
| IDs | UUID v4 em texto; nunca sequencial exposto. |
| Tempo | UTC no banco e ISO 8601 na API. |
| Dinheiro | Não se aplica no MVP. |
| Nulos | Explícitos; nunca usar sentinela como `-1`. |
| Enums | Valores estáveis em inglês; rótulos em português no app. |
| Exclusão | Soft delete apenas onde histórico importa; documentar. |
| Segredos | Fora do banco do MVP; cofre em fase posterior. |

## Migrações e evolução

1. Toda mudança de schema tem migração versionada (`CORE-05`).
2. Migração destrutiva exige backup e plano de rollback.
3. Campos novos começam opcionais; obrigatoriedade vem depois.
4. SQLite é o alvo do MVP; compatibilidade com PostgreSQL é avaliada em `ARCH-04`.
5. Contrato público versionado em `CON-01`; mudança quebra compatibilidade exige `CON-07`.

## Dados que nunca entram neste modelo

- Senha de equipamento ou chave privada.
- IP público real, MAC real ou topologia de cliente.
- Conteúdo de pacote ou payload de usuário.
- Dados pessoais além do necessário para login.

> Este modelo é a base de `CON-02`, `CON-03`, `CON-04` e `CORE-05`. Mudou uma entidade? Atualize o diagrama, os schemas e a migração na mesma entrega.

> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Definição de produto](../product/README.md) · [ADRs](../adr/README.md) · [Glossário](../GLOSSARY.md)

# 🏗️ NETRA · Arquitetura (C4)

Visão de arquitetura do MVP e dos limites planejados. Os diagramas usam **C4 nível 1 (contexto)** e **nível 2 (containers)**. Tudo aqui é **planejado**: não há implementação validada.

> [!IMPORTANT]
> Regra de ouro: o app **nunca** fala diretamente com pfSense, UniFi ou qualquer console administrativo. Todo acesso passa pelo Core e, em acesso remoto, pelo gateway.

## C4 nível 1 — Contexto

```mermaid
flowchart TB
    Ana["👤 Ana<br/>Administradora de PME"]
    Rafael["👤 Rafael<br/>Integrador / MSP"]
    Camila["👤 Camila<br/>Homelab"]

    Netra["🟢 NETRA<br/>Observabilidade e inventário<br/>de redes autorizadas"]

    Pf["🔥 pfSense<br/>firewall"]
    Uni["📶 UniFi<br/>Wi-Fi e switching"]
    Net["🌐 Rede monitorada<br/>ativos e serviços"]
    Mail["✉️ E-mail / webhook<br/>fase M3"]
    CA["🔐 Autoridade TLS<br/>certificados"]

    Ana -->|"consulta estado<br/>e incidentes"| Netra
    Rafael -->|"instala, opera<br/>e audita"| Netra
    Camila -->|"auto-hospeda<br/>e consulta"| Netra

    Netra -->|"leitura autorizada<br/>M3"| Pf
    Netra -->|"leitura autorizada<br/>M3"| Uni
    Netra -->|"inventário e telemetria<br/>M2 sintético"| Net
    Netra -.->|"notificações<br/>M3"| Mail
    Netra -.->|"TLS<br/>M4"| CA
```

### Fronteiras

| Fronteira | Dentro | Fora |
|:--|:--|:--|
| **Sistema NETRA** | Core, Sentinel, adaptadores, banco, app Android. | Consoles de fornecedores, SIEM, nuvem obrigatória. |
| **Confiança** | Host auto-hospedado e rede local administrada. | Internet e redes de terceiros. |
| **Dados** | Inventário, métricas, incidentes e auditoria. | Credenciais de cliente, dados pessoais desnecessários. |
| **Operação** | Leitura no MVP. | Escrita e automação irrestrita. |

### Sistemas externos

| Sistema | Relação | Marco | Observação |
|:--|:--|:--|:--|
| pfSense | Leitura de inventário e métricas | M3 | API oficial, credencial mínima. |
| UniFi | Leitura de controlador e dispositivos | M3 | API oficial, credencial mínima. |
| E-mail / webhook | Notificação de incidentes | M3 | Opcional e configurável. |
| Autoridade TLS | Certificado do gateway | M4 | Renovação automatizada. |
| GitHub | Código, CI e Pages | M0 | Já em uso para documentação e site. |

## C4 nível 2 — Containers

```mermaid
flowchart TB
    subgraph User["Usuário autorizado"]
        App["📱 App Android<br/>Kotlin · UI leve"]
    end

    subgraph Edge["Borda de confiança"]
        GW["⬡ Gateway<br/>TLS · auth · rate limit<br/>M4"]
    end

    subgraph Host["Host auto-hospedado"]
        API["⚙️ Core API<br/>FastAPI · authz · inventário"]
        SCH["⏱️ Scheduler<br/>coleta periódica"]
        SEN["📈 Sentinel<br/>normalização · regras"]
        ADP["🔌 Adaptadores<br/>mock · pfSense · UniFi"]
        DB[("🗄️ Banco<br/>SQLite no MVP")]
        AUD["📝 Auditoria<br/>eventos sem PII"]
    end

    subgraph Sources["Fontes"]
        MOCK["🧪 Mock / fixtures<br/>M2"]
        REAL["🔥📶 Equipamentos reais<br/>M3"]
    end

    App -->|"HTTPS + token"| GW
    GW -->|"HTTP interno"| API
    API --> DB
    API --> AUD
    API --> SEN
    SCH --> ADP
    ADP --> MOCK
    ADP -.->|"somente leitura"| REAL
    SEN --> DB
    SCH --> DB
```

### Responsabilidades

| Container | Responsabilidade | Não faz | Estado |
|:--|:--|:--|:--|
| **App Android** | Dashboard, ativos, incidentes, estados offline. | Falar com equipamento, executar ação. | Planejado |
| **Gateway** | TLS, autenticação de borda, rate limit, roteamento. | Lógica de inventário. | Planejado (M4) |
| **Core API** | Contratos, authz, inventário, consulta, auditoria. | Coletar direto do equipamento. | Planejado |
| **Scheduler** | Disparar coleta periódica com lock. | Decidir regra de alerta. | Planejado |
| **Sentinel** | Normalizar métricas, avaliar regras, abrir incidentes. | Persistir segredo de fornecedor. | Planejado |
| **Adaptadores** | Traduzir fornecedor para modelo canônico. | Escrever configuração. | Mock no M2 |
| **Banco** | Persistir estado, histórico e auditoria. | Ser fonte de verdade externa. | Planejado |
| **Auditoria** | Registrar leitura sensível e ação. | Guardar payload sensível. | Planejado |

## Fluxo de uma requisição (MVP)

```mermaid
sequenceDiagram
    autonumber
    participant App as App Android
    participant API as Core API
    participant Auth as Auth/AuthZ
    participant DB as Banco
    participant Aud as Auditoria

    App->>API: GET /assets (Bearer token)
    API->>Auth: validar token e papel
    Auth-->>API: ator + permissão
    API->>DB: consultar ativos
    DB-->>API: lista canônica
    API->>Aud: registrar leitura
    API-->>App: 200 JSON + metadados
```

## Implantação do MVP

```text
┌──────────────── host Linux ────────────────┐
│  docker compose (ou processo local)        │
│  ├── core-api :8000                        │
│  ├── scheduler (mesmo processo/worker)     │
│  └── volume: ./data/netra.db               │
│                                            │
│  app Android → http://<host>:8000 (dev)    │
│  produção → gateway TLS (M4)               │
└────────────────────────────────────────────┘
```

| Decisão | MVP | Pós-MVP |
|:--|:--|:--|
| Banco | SQLite em volume local | PostgreSQL (`ARCH-04`). |
| Execução | Container único + volume | Separação de worker e API. |
| Acesso | Local/rede confiável | Gateway TLS (`M4`). |
| Coleta | Mock/fixtures | Adaptadores reais (`M3`). |
| Escala | Single-node | Avaliação de HA. |

## Atributos de qualidade

| Atributo | Como a arquitetura responde |
|:--|:--|
| **Segurança** | Auth no Core, gateway na borda, sem console exposto, auditoria. |
| **Modularidade** | Adaptadores atrás de uma interface canônica. |
| **Leveza** | Android só consome JSON; processamento no Core. |
| **Reprodutibilidade** | SQLite, seed determinístico e compose local. |
| **Observabilidade** | Logs estruturados, health e métricas do serviço. |
| **Evolução** | SQLite → PostgreSQL e mock → real sem mudar o app. |

## Riscos arquiteturais

| Risco | Mitigação |
|:--|:--|
| Acoplamento ao fornecedor | Interface de adaptador + modelo canônico (`ARCH-06`). |
| API de fornecedor mudar | Fixtures por versão e matriz de compatibilidade. |
| SQLite limitar concorrência | Escrita única, WAL e caminho claro para PostgreSQL. |
| Gateway virar gargalo | Métricas e limite por rota; escala vertical no 1.0. |
| Auditoria crescer demais | Retenção e eventos sem payload sensível. |

## Requisitos de implantação

| Item | MVP | Observação |
|:--|:--|:--|
| Host | Linux x86_64, 1 vCPU, 512 MB RAM, 1 GB livre | Valores mínimos a validar. |
| Porta interna | `8000/tcp` para a API | Só localhost ou rede confiável no MVP. |
| Porta externa | `443/tcp` via gateway | Somente em M4. |
| Volume | `./data` → banco e backups | Backup não fica no mesmo disco ideal. |
| Variáveis | `NETRA_ENV`, `NETRA_DB_URL`, `NETRA_SECRETS_*` | Sem segredo com default. |
| Processos | `core-api` + worker de coleta | Podem rodar no mesmo container no MVP. |
| Logs | stdout em JSON | Coletados pelo host. |
| Backup | snapshot do banco + retenção | Restore testado em `OPS-03`. |
| Upgrade | migração Alembic + rollback | Janela documentada em `OPS-02`. |
| Firewall do host | negar entrada por padrão | Liberar apenas porta necessária. |

## Documentos relacionados

- [Modelo de dados](DATA-MODEL.md)
- [Eventos e telemetria](TELEMETRY.md)
- [ADRs](../adr/README.md)
- [Definição de produto](../product/README.md)
- [Plano mestre](../PLAN.md)
- [Segurança](../../SECURITY.md)

> Mudou uma fronteira, container ou decisão estrutural? Atualize este documento **e** registre um ADR.

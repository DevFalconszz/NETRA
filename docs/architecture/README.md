> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Definição de produto](../product/README.md) · [ADRs](../adr/README.md) · [Glossário](../GLOSSARY.md)

# 🏗️ NETRA · Arquitetura (C4)

Visão **NETRA Master–Client** do MVP e dos limites planejados. Cada instalação terá um Core Master single-node em computador Linux ou Windows; o Android será cliente. O Core deverá manter processamento, dados e coleta independentemente do app. Os diagramas são alvo arquitetural, não evidência de implementação completa; o estado de cada componente está na tabela abaixo e no [status](../STATUS.md).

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

    subgraph Host["Core Master auto-hospedado · Linux / Windows planejados"]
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
| **App Android** | Dashboard, ativos, incidentes, estados offline. | Falar com equipamento, executar ação. | Protótipo com leitura, aba Rede e sessão cifrada (JVM); testes em dispositivo e offline pendentes |
| **Gateway** | Camada TLS e acesso protegido: Core HTTPS ou proxy local; proxy remoto conforme ADR 0006. | Lógica de inventário. | Planejado |
| **Core API** | Contratos, authz, inventário, consulta, auditoria. | Coletar direto do equipamento. | Esqueleto local; auth e APIs de leitura experimentais |
| **Scheduler** | Disparar coleta periódica com lock. | Decidir regra de alerta. | Scheduler mock opt-in; sem persistência ou coordenação entre processos |
| **Sentinel** | Normalizar métricas, avaliar regras, abrir incidentes. | Persistir segredo de fornecedor. | Validação e regras em memória; abertura de incidentes e integração pendentes |
| **Adaptadores** | Traduzir fornecedor para modelo canônico. | Escrever configuração. | Mock sintético; pfSense e UniFi somente leitura (validação real parcial). Escritas só pelo motor de ações experimental, desligado por padrão |
| **Banco** | Persistir estado, histórico e auditoria. | Ser fonte de verdade externa. | Schema e migrações locais; auditoria experimental |
| **Auditoria** | Registrar leitura sensível e ação. | Guardar payload sensível. | Eventos e consulta administrativa experimentais; revisão de segurança pendente |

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
┌────────── computador Core Master ──────────┐
│ Linux / Windows · serviço persistente       │
│ Core, módulos, adaptadores e dados locais  │
│ Gateway HTTPS local ou proxy protegido      │
└────────────────────────────────────────────┘
   Android → HTTPS autenticado → Core Master
```

Diagrama de destino, não um comando de instalação. O servidor atual é apenas desenvolvimento em localhost; não possui TLS e sua autenticação HTTP é experimental. O gateway remoto segue o [ADR 0006](../adr/0006-gateway-acesso-remoto.md). Suporte, serviço automático e recuperação em Linux e Windows exigem validação; não é necessário instalar o Core no firewall nem uma placa por equipamento.

| Decisão | MVP | Pós-MVP |
|:--|:--|:--|
| Banco | SQLite em volume local | PostgreSQL (`ARCH-04`). |
| Execução | Serviço único planejado em Linux ou Windows; processo local para desenvolvimento | Separação de worker e API, se necessário. |
| Acesso | HTTPS autenticado no Core ou proxy local, a validar | Proxy TLS e controles adicionais (`M4`). |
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
| Host | Linux ou Windows, single-node | Instalação, serviço, rede e recuperação ainda não validados; capacidade a medir. |
| Porta interna | `8000/tcp` para a API | Só localhost ou rede confiável no MVP. |
| Porta externa | `443/tcp` via gateway | Somente em M4. |
| Volume | `./data` → banco e backups | Backup não fica no mesmo disco ideal. |
| Variáveis | `NETRA_ENV`, `NETRA_DATABASE_URL` | Configuração atual local; gestão segura de segredos é pendente. |
| Processos | `core-api` + worker de coleta | Podem rodar no mesmo container no MVP. |
| Logs | stdout em JSON | Coletados pelo host. |
| Backup | snapshot do banco + retenção | Restore testado em `OPS-03`. |
| Upgrade | migração Alembic + rollback | Janela documentada em `OPS-02`. |
| Firewall do host | negar entrada por padrão | Liberar apenas porta necessária. |

## Documentos relacionados

- [Modelo de dados](DATA-MODEL.md)
- [Eventos e telemetria](TELEMETRY.md)
- [ADR Master–Client](../adr/0007-master-client.md)
- [ADR de versionamento da API](../adr/0008-versionamento-api.md)
- [ADRs](../adr/README.md)
- [Definição de produto](../product/README.md)
- [Plano mestre](../PLAN.md)
- [Segurança](../../SECURITY.md)

> Mudou uma fronteira, container ou decisão estrutural? Atualize este documento **e** registre um ADR.

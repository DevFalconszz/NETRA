> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Arquitetura](../PROJECT.md) · [Glossário](../GLOSSARY.md)

# 🧭 NETRA · Definição de produto

Esta pasta reúne os documentos que respondem **para quem**, **o quê** e **com quais limites** o NETRA será construído. É a base da fase **M1 — Definição**.

O produto planejado tem um Core Master independente em Linux ou Windows por instalação e um cliente Android. O app seleciona e verifica o Core antes do login; módulos e coleta deverão continuar no servidor quando o cliente desconectar. [ADR 0007](../adr/0007-master-client.md).

> [!IMPORTANT]
> Todo o conteúdo aqui é **planejamento**. Nenhum requisito descreve comportamento já implementado. O estado real continua explícito no [README](../../README.md) e no [backlog](../TODO.md).

## Documentos

| Documento | Responde | Tarefas |
|:--|:--|:--|
| [Personas e JTBD](PERSONAS.md) | Para quem o produto existe e qual trabalho resolve. | `PROD-01`, `PROD-08` |
| [Escopo e non-goals](SCOPE.md) | O que entra no MVP, o que fica fora e por quê. | `PROD-05`, `PROD-07` |
| [Requisitos funcionais](REQUIREMENTS.md) | O que o sistema deve fazer, com critério de aceitação. | `PROD-02`, `PROD-10` |
| [Requisitos não funcionais](NON-FUNCTIONAL.md) | Metas de desempenho, segurança, privacidade e qualidade. | `PROD-03` |
| [Métricas de sucesso](METRICS.md) | Como saber se o MVP resolve o problema. | `PROD-04` |
| [Fluxos de usuário](FLOWS.md) | Login, dashboard, ativos, incidentes e offline. | `PROD-06` |

## Encadeamento

```text
PERSONAS
   │  dores e jobs
   ▼
SCOPE  ──────────► non-goals
   │  fronteira do MVP
   ▼
REQUIREMENTS
   │  FR-01 … FR-15
   ▼
NON-FUNCTIONAL
   │  NFR-01 … NFR-15
   ▼
ARCH / CON / SEC / CORE / MOB
```

## Decisões já tomadas

| Decisão | Valor | Consequência |
|:--|:--|:--|
| Modelo de entrega | Auto-hospedado, single-node | Sem multi-tenant e sem HA no MVP. |
| Modo de operação | Somente leitura | Nenhuma escrita em equipamento no MVP. |
| Dados | Sintéticos | Nenhuma rede real no repositório ou nos testes. |
| Plataforma móvel | Android/Kotlin | Sem iOS no MVP. |
| Banco do MVP | SQLite | PostgreSQL é decisão separada (`ARCH-04`). |
| Autenticação | Sessões opacas, [ADR 0003](../adr/0003-autenticacao-sessao-opaca.md) | Endpoints experimentais; provisionamento seguro e autorização pendentes. |

## Decisões em aberto

| Decisão | Bloqueia | Onde será registrada |
|:--|:--|:--|
| Identidade TLS, vinculação e recuperação de confiança | Seleção segura de Core | `MOB-13`, `MOB-14`. |
| Suporte validado a Linux e Windows | Instalação e serviço | `OPS-11`, `OPS-12`. |
| Android mínimo | Build e alcance | `MOB-01`. |
| Licença | Publicação e contribuição | `DOC-03`. |

## O que ainda falta nesta fase

| Tarefa | Entrega |
|:--|:--|
| `PROD-08` | Entrevistas de validação. |
| `PROD-09` | Jornada de diagnóstico atual vs. desejada. |

## Regras de mudança

1. Mudou persona ou escopo? Atualize este índice e o [backlog](../TODO.md).
2. Mudou requisito? Atualize o critério de aceitação e a rastreabilidade.
3. Mudou meta não funcional? Registre a justificativa em [NON-FUNCTIONAL.md](NON-FUNCTIONAL.md).
4. Decisão estrutural? Crie um [ADR](../adr/README.md).
5. Termo novo? Adicione ao [glossário](../GLOSSARY.md).

> Product discovery não termina em M1: as entrevistas (`PROD-08`) podem reordenar o backlog, mas não autorizam implementar funcionalidade fora do escopo sem decisão explícita.

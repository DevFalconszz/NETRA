> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md) · [Modelo de dados](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/DATA-MODEL.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md)

# ADR 0004 — SQLite com SQLAlchemy e Alembic no MVP

- **Status:** Aceito
- **Data:** 2026-12-07
- **Decisão relacionada:** `ARCH-04`, `CORE-05`, `INFRA-09`

## Contexto

O MVP precisa de persistência simples, instalação de baixo atrito e backup fácil. O produto é auto-hospedado, single-node e mantido por uma equipe pequena. Ao mesmo tempo, o modelo de dados deve evoluir sem reescrever a aplicação quando o volume crescer.

As opções principais eram SQLite e PostgreSQL.

## Decisão

Usar **SQLite** no MVP, acessado por **SQLAlchemy 2.x** e migrado com **Alembic**.

| Item | Decisão |
|:--|:--|
| Banco | SQLite em arquivo (`./data/netra.db`). |
| Driver | `sqlite3` nativo; sem servidor externo. |
| ORM | SQLAlchemy 2.x, mapeamento declarativo. |
| Migrações | Alembic versionado no repositório. |
| Concorrência | WAL habilitado, `busy_timeout`, escrita serializada. |
| Chaves | UUID v4 em texto; sem `AUTOINCREMENT` exposto. |
| Tempo | UTC no banco. |
| Backup | Cópia consistente do arquivo + teste de restore. |
| Produção futura | PostgreSQL via o mesmo ORM, com migração avaliada. |

**Configuração inicial**

```text
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;
PRAGMA synchronous = NORMAL;
```

## Consequências

**Positivas**

- Instalação sem servidor de banco.
- Backup e portabilidade triviais.
- Desenvolvimento e testes rápidos.
- Menor consumo em homelab e PME.
- Caminho de migração preservado pelo ORM.

**Negativas**

- Escrita concorrente limitada; um escritor por vez.
- Sem HA, replicação ou failover nativos.
- Recursos avançados de PostgreSQL ausentes (JSONB, extensões, particionamento).
- Backup precisa ser feito com cuidado (WAL incluso).

**Mitigações**

| Risco | Mitigação |
|:--|:--|
| Concorrência de escrita | Fila de escrita, WAL e transações curtas. |
| Corrupção | Backup consistente e restore testado (`OPS-03`). |
| Crescimento do histórico | Retenção configurável (`SENT-04`). |
| Bloqueio de migração | Migração pequena, backup antes e rollback documentado. |

## Alternativas consideradas

| Alternativa | Por que não no MVP |
|:--|:--|
| **PostgreSQL** | Melhor concorrência, mas exige serviço, credenciais e operação extra. |
| **MariaDB/MySQL** | Mesmo custo operacional do PostgreSQL, sem vantagem clara. |
| **Banco embarcado alternativo** | Ecossistema e maturidade menores que SQLite. |
| **Arquivos JSON** | Sem integridade referencial, migração e consulta confiável. |

## Critérios de revisão

Migrar para PostgreSQL quando qualquer condição ocorrer:

- mais de um processo de escrita concorrente relevante;
- histórico ou auditoria crescerem além do confortável para backup;
- necessidade de HA, replicação ou leitura analítica;
- múltiplas instalações compartilhando um banco.

A migração deve ser um ADR novo, com plano de dados, janela e rollback.

> Implementação: `CORE-05`, `CORE-06`, `ARCH-08`. Backup: `INFRA-09`, `OPS-03`.

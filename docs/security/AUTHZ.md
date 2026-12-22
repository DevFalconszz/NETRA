> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Threat model](THREAT-MODEL.md) · [Classificação](DATA-CLASSIFICATION.md) · [ADR 0003](../adr/0003-autenticacao-sessao-opaca.md) · [Glossário](../GLOSSARY.md)

# 🔐 NETRA · Design de AuthN/AuthZ

Design de autenticação, autorização, sessão e auditoria do MVP. Implementa a decisão do [ADR 0003](../adr/0003-autenticacao-sessao-opaca.md) e os controles do [threat model](THREAT-MODEL.md).

O design está **parcialmente implementado**: endpoints experimentais de login, refresh e logout, comando interativo de primeiro admin, escopos aplicados às rotas de leitura e auditoria de sessões e leituras existem; autorização por recurso, proteção de proxy, recuperação e revisão independente ainda não. Cada Core Master mantém suas contas e sessões; selecionar um Core e validar TLS precede o login. Perfis Android não compartilham credenciais automaticamente. O provisionamento experimental depende da proteção do host e do banco; recuperação e revisão de segurança seguem pendentes (`SETUP-01..04`). Ver [ADR 0007](../adr/0007-master-client.md).

> [!IMPORTANT]
> O servidor é a única autoridade. A UI pode esconder ações, mas **nunca** é fonte de autorização. Negar por padrão.

## 1. Princípios

1. Toda rota de dados exige autenticação.
2. Autorização é por **recurso + ação**, não apenas por rota.
3. Negar por padrão; conceder o mínimo.
4. Sessão expira, é revogável e auditável.
5. Token em claro só existe no cliente e nunca em log.
6. Papel do cliente nunca é confiado.
7. Falha de authz não revela existência de recurso.

## 2. Papéis

| Papel | Descrição | Pode | Não pode |
|:--|:--|:--|:--|
| `viewer` | Operador de leitura. | Ver dashboard, ativos, métricas, incidentes. | Auditar, configurar, alterar incidente, revogar sessão de outro. |
| `admin` | Responsável pela instância. | Tudo do viewer + auditoria + configuração + transição de incidente + revogar sessões. | Executar comando livre em equipamento ou ignorar authz. (Ações do catálogo exigem `actions:execute` e o modo de interação: [guia](../operations/ACOES.md).) |
| `system` | Ator interno (scheduler/Sentinel). | Escrever métricas e abrir incidentes. | Login de usuário, configuração, auditoria de leitura. |

**Fora do MVP:** `owner`, `support`, contas de serviço externas e SSO.

## 3. Escopos

| Escopo | Ações | `viewer` | `admin` |
|:--|:--|:--:|:--:|
| `assets:read` | Listar e detalhar ativos. | ✅ | ✅ |
| `integrations:read` | Estado e visões do pfSense e UniFi lidas pelo Core (sem dados pessoais). | ✅ | ✅ |
| `actions:execute` | Pré-visualizar e executar ações em equipamentos, ver o histórico (exige ainda modo de interação, ação habilitada, chave de ação e senha). | ❌ | ✅ |
| `clients:read` | Lista de clientes conectados (dados pessoais; sem MAC). | ❌ | ✅ |
| `metrics:read` | Ler métricas atuais e histórico. | ✅ | ✅ |
| `incidents:read` | Listar e detalhar incidentes. | ✅ | ✅ |
| `incidents:write` | Reconhecer/resolver incidente. | ❌ | ✅ |
| `audit:read` | Consultar eventos de auditoria. | ❌ | ✅ |
| `config:read` | Ler configuração sanitizada. | ❌ | ✅ |
| `config:write` | Alterar configuração local. | ❌ | ✅ |
| `sessions:revoke` | Revogar sessões de outros usuários. | ❌ | ✅ |
| `users:manage` | Criar/desativar usuários. | ❌ | ✅ (pós-MVP) |

## 4. Matriz de endpoints do MVP

| Método | Rota | Auth | Papel | Escopo | Observação |
|:--|:--|:--:|:--|:--|:--|
| `POST` | `/auth/login` | Público | — | — | Rate limit obrigatório. |
| `POST` | `/auth/refresh` | Refresh | — | — | Rotação; reuso revoga. |
| `POST` | `/auth/logout` | Access | viewer/admin | — | Revoga a sessão atual. |
| `GET` | `/health` | Público | — | — | Sem detalhe interno. |
| `GET` | `/assets` | Access | viewer/admin | `assets:read` | Paginação e filtro. |
| `GET` | `/assets/{id}` | Access | viewer/admin | `assets:read` | 404 se não acessível. |
| `GET` | `/assets/{id}/metrics/latest` | Access | viewer/admin | `metrics:read` | `null` quando ausente. |
| `GET` | `/assets/{id}/metrics` | Access | viewer/admin | `metrics:read` | Janela limitada. |
| `GET` | `/incidents` | Access | viewer/admin | `incidents:read` | Ordenado por severidade. |
| `GET` | `/incidents/{id}` | Access | viewer/admin | `incidents:read` | Inclui eventos. |
| `PATCH` | `/incidents/{id}` | Access | admin | `incidents:write` | Transição validada. |
| `GET` | `/audit` | Access | admin | `audit:read` | Filtros e retenção. |
| `GET` | `/config` | Access | admin | `config:read` | Sem segredo. |
| `PATCH` | `/config` | Access | admin | `config:write` | Auditado. |
| `POST` | `/sessions/{id}/revoke` | Access | admin | `sessions:revoke` | Também próprio logout. |

> No app do MVP, `PATCH /incidents/{id}` não é exposto. A rota está proposta no contrato, mas ainda não foi implementada; quando existir, será restrita a `admin`.

## 5. Ciclo de sessão

```mermaid
sequenceDiagram
    autonumber
    participant App
    participant API
    participant DB

    App->>API: POST /auth/login
    API->>DB: buscar usuário + verificar Argon2id
    DB-->>API: usuário e papel
    API->>DB: criar sessão com hashes
    API-->>App: access (15m) + refresh (30d)
    App->>API: GET /assets (Bearer access)
    API->>DB: validar hash e expiração
    DB-->>API: sessão válida
    API-->>App: 200
    App->>API: POST /auth/refresh (refresh)
    API->>DB: validar, rotacionar refresh
    API-->>App: novo par de tokens
    App->>API: POST /auth/logout
    API->>DB: revoked_at = agora
    API-->>App: 204
```

### Regras

| Situação | Resposta |
|:--|:--|
| Sem token | `401` com envelope padrão. |
| Token inválido/expirado | `401`; cliente tenta refresh uma vez. |
| Refresh inválido/expirado | `401`; cliente volta ao login. |
| Refresh reutilizado | Revoga a cadeia e `401`. |
| Autenticado sem permissão | `403` quando a rota é conhecida; `404` quando revelaria recurso. |
| Usuário desativado | `401` e sessões revogadas. |
| Sessão revogada | `401`. |

## 6. Armazenamento e transporte

| Item | Regra |
|:--|:--|
| Senha | Argon2id; parâmetros versionados; nunca logada. |
| Access/refresh em claro | Somente no Android Keystore. |
| Hash no banco | SHA-256 do token; comparação em tempo constante. |
| Transporte | TLS obrigatório fora de `localhost`. |
| Log | Cabeçalho `Authorization` sempre redigido. |
| Cache | Sem token em cache HTTP; `Cache-Control: no-store` em auth. |
| Backup | Sessões podem ser descartadas; usuários não. |

## 7. Auditoria

| Evento | Quando | Campos |
|:--|:--|:--|
| `login.success` | Login válido. | ator, IP de origem, user agent, trace. |
| `login.failure` | Credencial inválida. | usuário tentado (hash), IP, trace. |
| `logout` | Logout explícito. | ator, sessão, trace. |
| `session.revoked` | Revogação administrativa. | ator, sessão alvo, motivo. |
| `read.sensitive` | Consulta a ativo/incidente/auditoria. | ator, recurso, resultado. |
| `access.denied` | `401`/`403` em rota sensível. | ator ou anônimo, rota, motivo. |
| `config.change` | Alteração de configuração. | ator, campo, valor antigo/novo seguro. |

**Nunca registrar:** senha, token, refresh, payload completo, IP público real de cliente, MAC real.

> Implementação atual: os eventos registram ator, ação, tipo de recurso, resultado, `trace_id` e horário. Nome tentado, IP de origem, user agent e motivo **não** são gravados; foram omitidos por minimização e só entram com revisão explícita de PII e retenção (`SEC-09`). Não trate a tabela acima como evidência de que esses campos já existem.

## 8. Casos de teste obrigatórios

| ID | Cenário | Esperado |
|:--|:--|:--|
| `T-AUTH-01` | Sem token em `/assets`. | `401`. |
| `T-AUTH-02` | Token expirado. | `401` + refresh tentado. |
| `T-AUTH-03` | Refresh reutilizado. | Cadeia revogada + `401`. |
| `T-AUTH-04` | `viewer` em `/audit`. | `403`. |
| `T-AUTH-05` | `viewer` em `PATCH /incidents/{id}`. | `403`. |
| `T-AUTH-06` | `admin` em `/audit`. | `200` + evento auditado. |
| `T-AUTH-07` | Token de usuário desativado. | `401`. |
| `T-AUTH-08` | ID de ativo inexistente. | `404` sem vazar existência. |
| `T-AUTH-09` | Papel forjado no corpo. | Ignorado; papel vem do banco. |
| `T-AUTH-10` | Logout e reuso do access. | `401`. |

## 9. Implementação

| Tarefa | Entrega |
|:--|:--|
| `CORE-11` | Login, refresh, logout e validação. |
| `CORE-12` | Middleware de authz por escopo. |
| `CORE-13` | Auditoria de leitura. |
| `SEC-05` | Expiração, rotação e revogação. |
| `SEC-07` | Rate limit e força bruta. |
| `MOB-05` | Keystore e renovação no app. |
| `QA-06` | Casos negativos de authz. |

> Mudou papel, escopo ou rota? Atualize esta matriz, os testes e o [threat model](THREAT-MODEL.md) na mesma entrega.

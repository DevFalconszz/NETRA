> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Personas](PERSONAS.md) · [Escopo](SCOPE.md) · [Glossário](../GLOSSARY.md)

# 📋 NETRA · Requisitos funcionais do MVP

Requisitos do MVP **somente leitura**, derivados das [personas](PERSONAS.md) e do [escopo](SCOPE.md). Cada requisito tem prioridade, marco, tarefas do [backlog](../TODO.md) e critérios de aceitação verificáveis.

> [!IMPORTANT]
> `Must` = caminho crítico do MVP. `Should` = desejável se não atrasar o Must. `Could` = pós-MVP imediato. Requisito sem critério de aceitação não entra em desenvolvimento.

## Visão geral

| ID | Requisito | Pri | Marco | Tarefas |
|:--|:--|:--|:--|:--|
| `FR-01` | Saúde do Core | Must | M2 | `CORE-01`, `CORE-04` |
| `FR-02` | Catálogo de ativos | Must | M2 | `CORE-08`, `MOB-07` |
| `FR-03` | Detalhe do ativo | Must | M2 | `CORE-06`, `CORE-08`, `MOB-07` |
| `FR-04` | Métricas atuais | Must | M2 | `CORE-09`, `SENT-03`, `MOB-06` |
| `FR-05` | Histórico de métricas | Should | M2/M3 | `CORE-09`, `SENT-04` |
| `FR-06` | Lista de incidentes | Must | M2 | `CORE-10`, `MOB-08` |
| `FR-07` | Detalhe do incidente | Must | M2 | `CORE-10`, `MOB-08` |
| `FR-08` | Visão geral de saúde | Must | M2 | `CORE-09`, `CORE-10`, `MOB-06` |
| `FR-09` | Login de operador | Must | M2 | `CORE-11`, `MOB-05` |
| `FR-10` | Autorização por papel | Should | M2 | `CORE-12`, `SEC-04` |
| `FR-11` | Auditoria de leitura | Should | M2 | `CORE-13`, `SEC-08` |
| `FR-12` | Fonte de dados mock | Must | M2 | `ADP-02`, `CON-08`, `CORE-07` |
| `FR-13` | Configuração de conexão no app | Must | M2 | `MOB-04`, `MOB-05` |
| `FR-14` | Estados de carregamento, erro e offline | Should | M2 | `MOB-09` |
| `FR-15` | Busca e filtro de ativos | Could | Pós-MVP | `MOB-07` |

## Requisitos detalhados

### FR-01 — Saúde do Core

**História:** como operador, quero confirmar que o serviço está no ar antes de investigar a rede.

**Critérios de aceitação**

- [ ] `GET /health` responde `200` com estado e versão quando o processo está saudável.
- [ ] `GET /health/ready` diferencia processo vivo de dependências prontas.
- [ ] Resposta não expõe segredo, caminho interno ou stack trace.
- [ ] O app mostra “serviço indisponível” quando o health falha.

### FR-02 — Catálogo de ativos

**História:** como operador, quero ver todos os ativos da instalação em uma lista única.

**Critérios de aceitação**

- [ ] `GET /assets` retorna lista paginada com `id`, `name`, `type`, `status` e `site`.
- [ ] A lista funciona com o seed sintético sem configuração manual.
- [ ] Ativos sem métrica recente aparecem como `unknown`, não como saudáveis.
- [ ] O app exibe nome, tipo e status com rótulo textual, não apenas cor.
- [ ] Lista vazia tem estado vazio explicativo.

### FR-03 — Detalhe do ativo

**História:** como operador, quero abrir um ativo e ver interfaces, VLANs e serviços relacionados.

**Critérios de aceitação**

- [ ] `GET /assets/{id}` retorna o ativo, interfaces, endereços e serviços fictícios.
- [ ] `404` padronizado quando o ID não existe.
- [ ] O detalhe mostra a última atualização e a origem do dado (`mock`).
- [ ] Nenhum campo do detalhe permite comando ou alteração de configuração.

### FR-04 — Métricas atuais

**História:** como operador, quero ver o estado atual de CPU, memória, uptime e latência de um ativo.

**Critérios de aceitação**

- [ ] `GET /assets/{id}/metrics/latest` retorna métricas normalizadas com unidade e timestamp.
- [ ] Métrica ausente retorna `null` explícito, nunca zero inventado.
- [ ] O app distingue “sem dado” de “valor zero”.
- [ ] Dados vêm do adapter mock; nenhuma chamada real no MVP.

### FR-05 — Histórico de métricas

**História:** como operador, quero ver uma janela curta de histórico para entender tendência.

**Critérios de aceitação**

- [ ] `GET /assets/{id}/metrics?from=&to=` retorna série ordenada e paginada.
- [ ] Janela padrão é documentada e limitada no servidor.
- [ ] Período inválido retorna `400` padronizado.
- [ ] Retenção sintética é suficiente para demonstrar normal, degradado e falha.

### FR-06 — Lista de incidentes

**História:** como operador, quero ver incidentes e alertas em uma lista priorizada.

**Critérios de aceitação**

- [ ] `GET /incidents` retorna `id`, `severity`, `status`, `title`, `asset_id` e `opened_at`.
- [ ] Ordenação padrão é por severidade e recência.
- [ ] Incidente resolvido permanece consultável.
- [ ] O app exibe severidade com texto e ícone, não só cor.

### FR-07 — Detalhe do incidente

**História:** como operador, quero entender o que aconteceu e qual ativo está envolvido.

**Critérios de aceitação**

- [ ] `GET /incidents/{id}` retorna descrição, linha do tempo e ativo relacionado.
- [ ] Estado permitido: `open`, `acknowledged`, `resolved`.
- [ ] Transições inválidas retornam `409` ou `422` padronizado.
- [ ] Nenhuma ação de correção é executada no MVP; o detalhe é informativo.

### FR-08 — Visão geral de saúde

**História:** como operador, quero uma tela inicial que responda “a rede está saudável?”.

**Critérios de aceitação**

- [ ] Dashboard mostra contagem de ativos por estado e incidentes abertos.
- [ ] Saúde é derivada de regra documentada, não de opinião da UI.
- [ ] Quando não há dados, o dashboard mostra `unknown`, não “tudo ok”.
- [ ] Dados sintéticos produzem ao menos um cenário saudável e um degradado.

### FR-09 — Login de operador

**História:** como operador, quero autenticar antes de ver dados da instalação.

**Critérios de aceitação**

- [ ] `POST /auth/login` valida credencial sintética e devolve sessão/token com expiração.
- [ ] Credencial inválida retorna `401` sem revelar se o usuário existe.
- [ ] Rotas de dados exigem autenticação.
- [ ] Logout invalida a sessão no servidor.
- [ ] O app armazena o token no Keystore, nunca em texto plano.

### FR-10 — Autorização por papel

**História:** como administrador, quero limitar o que cada papel pode consultar.

**Critérios de aceitação**

- [ ] Papéis iniciais: `admin` e `viewer`.
- [ ] `viewer` acessa leitura; `admin` acessa leitura e configuração local.
- [ ] Rota protegida retorna `403` padronizado quando o papel não permite.
- [ ] O app esconde ou desabilita ações não permitidas, sem confiar apenas na UI.

### FR-11 — Auditoria de leitura

**História:** como responsável pela instalação, quero saber quem consultou dados sensíveis.

**Critérios de aceitação**

- [ ] Evento registra ator, rota, ativo consultado, timestamp e resultado.
- [ ] Log não contém senha, token, IP público real ou payload sensível.
- [ ] Eventos são consultáveis por administrador.
- [ ] Falha de auditoria não bloqueia leitura no MVP, mas é registrada.

### FR-12 — Fonte de dados mock

**História:** como desenvolvedor, quero uma fonte sintética estável para testar sem equipamento.

**Critérios de aceitação**

- [ ] Seed determinístico cria ativos, métricas e incidentes reproduzíveis.
- [ ] O adapter mock implementa a mesma interface dos adapters reais.
- [ ] Fixtures cobrem cenário normal, degradado e falha.
- [ ] Testes não dependem de internet nem de credencial real.

### FR-13 — Configuração de conexão no app

**História:** como operador, quero apontar o app para a minha instância local.

**Critérios de aceitação**

- [ ] A URL base é configurável e validada.
- [ ] URL inválida mostra erro claro e não derruba o app.
- [ ] Configuração não é sincronizada para nuvem.
- [ ] Valor padrão aponta para ambiente local de desenvolvimento.

### FR-14 — Estados de carregamento, erro e offline

**História:** como operador, quero entender quando o app está carregando, sem rede ou com erro.

**Critérios de aceitação**

- [ ] Cada tela tem estado de carregamento, vazio, erro e sucesso.
- [ ] Erro de rede oferece “tentar novamente”.
- [ ] Conteúdo já carregado permanece visível quando possível, com aviso de desatualização.
- [ ] Nenhuma tela fica em branco sem explicação.

### FR-15 — Busca e filtro de ativos

**História:** como operador, quero encontrar um ativo pelo nome, tipo ou status.

**Critérios de aceitação**

- [ ] Busca por nome funciona localmente no app.
- [ ] Filtro por tipo e status combina com a busca.
- [ ] Resultado vazio explica como limpar filtros.
- [ ] Não é caminho crítico do MVP; pode entrar depois do Must.

## Rastreabilidade persona → requisito

| Persona | Requisitos principais |
|:--|:--|
| **Ana** | `FR-01`, `FR-02`, `FR-03`, `FR-04`, `FR-06`, `FR-08`, `FR-14` |
| **Rafael** | `FR-09`, `FR-10`, `FR-11`, `FR-12`, `FR-13` |
| **Camila** | `FR-01`, `FR-02`, `FR-12`, `FR-13` |

## Fora destes requisitos

- Qualquer escrita em equipamento.
- Execução de comando ou shell.
- Coleta de rede real de terceiros.
- Multi-tenant, cobrança e SSO.
- Notificação externa (fica em M3).

> Ao implementar, o PR deve citar o `FR-xx` e a tarefa do backlog correspondente. Ao mudar um critério, atualize este documento e o [backlog](../TODO.md).

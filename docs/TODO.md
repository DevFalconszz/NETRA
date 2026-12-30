> [!NOTE]
> **NETRA · Navegação**
> [Visão](../README.md) · [Documentação](README.md) · [Plano mestre](PLAN.md) · [Arquitetura](PROJECT.md) · [Roadmap](../ROADMAP.md) · [Segurança](../SECURITY.md) · [Glossário](GLOSSARY.md)

# ✅ NETRA · Backlog executável

Este é o **to-do list completo** do projeto, do estado atual até uma versão operável. A estratégia, os marcos e os riscos estão em [PLAN.md](PLAN.md). O resumo por fases está em [ROADMAP.md](../ROADMAP.md).

> [!IMPORTANT]
> Nada aqui é promessa de prazo. O backlog é vivo: tarefas podem ser divididas, fundidas ou reordenadas. Uma tarefa só muda para concluída quando atende à [definição de pronto](PLAN.md#6-definição-de-pronto-global).

## Legenda

| Símbolo | Significado |
|:--|:--|
| ✅ | Concluído e verificável |
| 🟡 | Em andamento |
| ⬜ | A fazer |
| ⛔ | Bloqueado |
| 🔮 | Futuro, fora do MVP |

**Prioridade:** `P0` caminho crítico do MVP · `P1` necessário para produção/segurança · `P2` importante pós-MVP · `P3` opcional/exploratório.

## Agora — próximos 10

| # | ID | Tarefa | Por que agora |
|:--|:--|:--|:--|
| 1 | `ARCH-11` | Spike técnico da stack | Prova FastAPI + Android juntos. |
| 2 | `CORE-11` | Autenticação | Sessões antes de expor dados protegidos. |
| 3 | `SENT-05` | Regras de alerta | Definir comportamento seguro para regras sintéticas. |
| 4 | `DOC-09` | Auditoria de links | Adicionar verificação reproduzível antes de `INFRA-06`. |
| 5 | `QA-05` | Integração mobile/backend | Validar fluxo crítico quando cliente e API existirem. |
| 6 | `ADP-07` | Normalização por fornecedor | As primeiras leituras reais já chegaram. |
| 7 | `QA-10` | Resiliência | Ampliar testes de falha antes de conexões reais. |
| 8 | `MOB-07` | Ativos | Validar busca e paginação no cliente Android. |
| 9 | `CORE-12` | Autorização | Aplicar escopos e negar por padrão. |
| 10 | `QA-02` | Cobertura backend | Definir meta e medir o que já é testado. |

## Marcos

| Marco | Foco | Critério de saída | Backlog relacionado |
|:--|:--|:--|:--|
| **M0** ✅ | Fundação | Docs, marca, site e Pages no ar | `DOC-01`, `DOC-02`, `WEB-01`, `WEB-02`, `WEB-04`, `WEB-10` |
| **M1** ⬜ | Definição | Requisitos, arquitetura, contratos v0 e threat model | `PROD`, `ARCH`, `CON`, `SEC-01` |
| **M2** ⬜ | MVP read-only | Core + mock + Android com dados sintéticos | `CORE`, `SENT-01..03`, `ADP-01/02`, `MOB`, `QA-01..05` |
| **M3** ⬜ | Integrações | pfSense/UniFi read-only, histórico e alertas | `ADP-03..11`, `SENT-04..10`, `QA-10` |
| **M4** ⬜ | Acesso remoto | Gateway, TLS, auth, authz e rate limit | `GATE`, `SEC-04..08`, `QA-06` |
| **M5** ⬜ | Operações | Ações allowlist com aprovação e rollback | `AUTO`, `SEC-10`, `OPS-03/04` |
| **M6** ⬜ | Release 1.0 | Licença, runbooks, backup, upgrade e suporte | `REL`, `OPS`, `DOC-03..09` |

---

## DOC — Documentação e governança

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `DOC-01` | ✅ | Backlog completo e plano mestre | P0 | — | `PLAN.md` e `TODO.md` publicados e linkados |
| `DOC-02` | ✅ | Glossário de termos | P1 | — | `GLOSSARY.md` cobre rede, produto e segurança |
| `DOC-03` | ⬜ | Definir licença | P1 | — | `LICENSE` aprovado e badge atualizado |
| `DOC-04` | ⬜ | Código de conduta | P2 | — | `CODE_OF_CONDUCT.md` publicado |
| `DOC-05` | ✅ | Templates de issue e PR | P1 | — | Templates revisados e utilizáveis |
| `DOC-06` | ✅ | Guia de estilo da documentação | P2 | `DOC-01` | Tom, estados, links, exemplos sintéticos e limites de revisão em `docs/STYLE.md` |
| `DOC-07` | ✅ | Política de versionamento e releases | P1 | `DOC-03` | [Política de versões](RELEASE.md): `MAJOR.MINOR.PATCH-experimental`, mesma versão em Core, Android e tag (CI confere), só a última coberta |
| `DOC-08` | ✅ | Checklist de release | P1 | `DOC-07` | [Checklist de release](RELEASE.md) reproduzível, com evidência por item |
| `DOC-09` | 🟡 | Auditoria de links e ortografia | P2 | `INFRA-04` | CI verifica links locais comuns; ortografia, links externos e âncoras Markdown dependem de revisão manual |
| `DOC-10` | ⬜ | Revisão de ADRs e riscos por marco | P1 | — | Registro revisado a cada marco |
| `DOC-11` | ✅ | Guia de contribuição com docs | P2 | `DOC-06` | Passos de edição, verificação e revisão em `CONTRIBUTING.md` |
| `DOC-12` | ✅ | Página de status do projeto | P2 | `PROD-04` | `docs/STATUS.md` distingue estado por componente, evidências e validações pendentes |
| `DOC-13` | 🟡 | Alinhar a documentação ao código | P1 | `DOC-06` | Estados de integrações, ações, marcos, segurança, versões e exemplos da API revisados contra o código; aguarda revisão do mantenedor |

## PROD — Produto e requisitos

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `PROD-01` | ✅ | Personas e jobs-to-be-done | P0 | — | 2–3 personas com dores e tarefas |
| `PROD-02` | ✅ | Requisitos funcionais do MVP | P0 | `PROD-01` | Lista priorizada com critérios de aceitação |
| `PROD-03` | ✅ | Requisitos não funcionais | P0 | `PROD-01` | Metas de latência, RAM, bateria e segurança |
| `PROD-04` | ✅ | Métricas de sucesso | P1 | `PROD-02` | 3–5 métricas com forma de medir |
| `PROD-05` | ✅ | Escopo e non-goals | P0 | `PROD-01` | Dentro/fora explícito e assinado |
| `PROD-06` | ✅ | Fluxos de usuário do app | P0 | `PROD-02` | Login, dashboard, ativo e incidente |
| `PROD-07` | ✅ | Priorização MoSCoW | P1 | `PROD-02` | Must/Should/Could/Won't acordados |
| `PROD-08` | ⬜ | Entrevistas com 3–5 usuários | P1 | `PROD-01` | Notas e insights registrados |
| `PROD-09` | ⬜ | Jornada de diagnóstico | P2 | `PROD-08` | Atual vs. desejada documentada |
| `PROD-10` | ✅ | Critérios de aceitação por feature | P0 | `PROD-02` | Cada feature tem cenário verificável |

## ARCH — Arquitetura e decisões

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `ARCH-01` | ✅ | C4 nível 1 — contexto | P0 | `PROD-05` | Diagrama e fronteiras externas |
| `ARCH-02` | ✅ | C4 nível 2 — containers | P0 | `ARCH-01` | Mobile, gateway, core, banco e adaptadores |
| `ARCH-03` | ✅ | ADR de autenticação | P0 | `ARCH-02` | Decisão e consequências registradas |
| `ARCH-04` | ✅ | ADR de persistência | P0 | `ARCH-02` | SQLite ou PostgreSQL decidido |
| `ARCH-05` | ✅ | ADR de gateway/túnel | P1 | `ARCH-02`, `SEC-01` | Opção alinhada ao threat model |
| `ARCH-06` | ✅ | ADR de adaptadores | P0 | `ARCH-02` | Interface, erros e testes definidos |
| `ARCH-07` | ✅ | ADR de versionamento de API | P1 | `CON-01` | [ADR 0008](adr/0008-versionamento-api.md): decisão e política de compatibilidade |
| `ARCH-08` | ✅ | Modelo de dados (ER) | P0 | `PROD-02` | Entidades, relações e índices |
| `ARCH-09` | ✅ | Estratégia de eventos/telemetria | P1 | `ARCH-08` | Modelo de séries e incidentes |
| `ARCH-10` | ✅ | Requisitos de implantação | P1 | `ARCH-02` | Single-node, portas, volumes e backup |
| `ARCH-11` | 🟡 | Spike técnico da stack | P0 | `ARCH-02` | Cliente Kotlin testado contra FastAPI local por TLS na JVM; execução em dispositivo Android pendente |
| `ARCH-12` | ⬜ | Revisão de arquitetura | P1 | `ARCH-01..10` | Revisão registrada e ajustes |

## SEC — Segurança e privacidade

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `SEC-01` | ✅ | Threat model STRIDE | P0 | `ARCH-02` | Ativos, ameaças e controles mapeados |
| `SEC-02` | ✅ | Classificação de dados | P1 | `SEC-01` | Público, interno, sensível e secreto |
| `SEC-03` | ✅ | Política de segredos | P1 | `SEC-02` | [Política de armazenamento, rotação e proibições](security/SECRETS.md); implementação de cofre permanece pendente |
| `SEC-04` | ✅ | Design de AuthN/AuthZ | P0 | `ARCH-03` | Papéis, escopos e fluxos |
| `SEC-05` | ✅ | Sessões, tokens e revogação | P1 | `SEC-04` | Expiração de access/refresh, rotação com reuso revogando a cadeia, logout e usuário desativado testados; revogação administrativa em massa não exposta |
| `SEC-06` | 🟡 | TLS e headers de segurança | P1 | `GATE-02` | Core envia `nosniff`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`, CSP restritiva (exceto na página de docs) e HSTS só quando a requisição chega por HTTPS (`test_security_headers.py`); HSTS atrás de proxy, certificado público e revisão pendentes |
| `SEC-07` | 🟡 | Rate limit e brute force | P1 | `GATE-03` | Contadores integrados ao login/refresh; proxy confiável e proteção completa pendentes |
| `SEC-08` | ✅ | Auditoria e logs sem PII | P1 | `CORE-13` | Eventos consultáveis e sem senha/token/payload; logs JSON sem query, header, mensagem de exceção ou stack trace |
| `SEC-09` | ⬜ | Privacidade e LGPD | P1 | `SEC-02` | Base legal, retenção e exclusão |
| `SEC-10` | ⬜ | Checklist de hardening | P1 | `SEC-06` | Host, container e app revisados |
| `SEC-11` | ⬜ | Resposta a incidentes | P1 | `SEC-08` | Contatos, triagem e comunicação |
| `SEC-12` | ✅ | SCA e dependências | P1 | `INFRA-04` | [dependabot.yml](../.github/dependabot.yml) (pip, gradle, npm, actions; semanal e agrupado) e alertas de vulnerabilidade e correções de segurança do Dependabot habilitados no repositório |
| `SEC-13` | 🟡 | SAST/DAST | P1 | `QA-06` | [CodeQL](../.github/workflows/codeql.yml) (Python, JavaScript e Actions) em push, PR e semanal; DAST não existe |
| `SEC-14` | ✅ | Política de disclosure | P1 | `DOC-03` | Relato privado de vulnerabilidades do GitHub habilitado; política com metas de resposta (melhor esforço) e escopo em [SECURITY.md](../SECURITY.md) |

## CON — Contratos e dados

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `CON-01` | ✅ | OpenAPI v0 | P0 | `PROD-02` | Health, ativos, métricas e incidentes |
| `CON-02` | ✅ | Schema de ativos | P0 | `ARCH-08` | Campos, tipos e exemplos |
| `CON-03` | ✅ | Schema de métricas/eventos | P0 | `ARCH-09` | Série temporal e evento |
| `CON-04` | ✅ | Schema de alertas/incidentes | P0 | `ARCH-09` | Estado, severidade e histórico |
| `CON-05` | ✅ | Envelope de erro | P0 | `CON-01` | Código, mensagem, detalhe e trace |
| `CON-06` | ✅ | Paginação, filtros e ordenação | P1 | `CON-01` | Convenção única documentada, ordem fixa com desempate e paginação estável testada |
| `CON-07` | ✅ | Versionamento e compatibilidade | P1 | `ARCH-07` | ADR 0008 e gate de pull requests com testes sintéticos; proteção de branch e testes E2E separados |
| `CON-08` | ✅ | Fixtures sintéticas | P0 | `CON-02..04` | Dataset reproduzível |
| `CON-09` | ✅ | Contract tests | P0 | `CON-01`, `QA-04` | CI valida schemas |
| `CON-10` | ✅ | Exemplos documentados | P1 | `CON-01` | `docs/API.md` com request/response por endpoint, estados de erro e limites; exemplos derivados do seed |
| `CON-11` | ✅ | SDK/cliente gerado | P3 | `CON-01` | Avaliação de geração Kotlin registrada e reproduzível; SDK e validação Android não implementados |

## CORE — Backend

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `CORE-01` | ✅ | Esqueleto FastAPI | P0 | `ARCH-11`, `CON-01` | `/health` 200 e OpenAPI disponível |
| `CORE-02` | ✅ | Configuração por ambiente | P0 | `CORE-01` | `.env` e defaults seguros |
| `CORE-03` | ✅ | Logging estruturado | P1 | `CORE-01` | JSON, níveis e trace id |
| `CORE-04` | ✅ | Health/readiness | P0 | `CORE-01` | Liveness e readiness separados |
| `CORE-05` | ✅ | Banco e migrações | P0 | `ARCH-04` | Schema criado e versionado |
| `CORE-06` | ✅ | Modelos e repositórios | P0 | `CORE-05`, `CON-02` | CRUD read-only testado |
| `CORE-07` | ✅ | Seed de dados sintéticos | P0 | `CON-08` | Comando único popula dataset |
| `CORE-08` | ✅ | API de inventário | P0 | `CORE-06` | Lista e detalhe autenticados, auditados e testados com dados sintéticos |
| `CORE-09` | ✅ | API de métricas | P0 | `CORE-06`, `CON-03` | Atual e série autenticadas, auditadas e testadas com janela e ausência de dados |
| `CORE-10` | ✅ | API de incidentes | P0 | `CORE-06`, `CON-04` | Lista e detalhe autenticados, auditados e testados; `PATCH` fora do MVP |
| `CORE-11` | 🟡 | Autenticação | P0 | `SEC-04`, `ARCH-03` | Endpoints experimentais, auditoria e testes HTTP; provisionamento seguro e revisão de segurança pendentes |
| `CORE-12` | 🟡 | Autorização | P1 | `CORE-11`, `SEC-04` | Escopos aplicados às rotas de leitura; autorização por recurso e revisão pendentes |
| `CORE-13` | ✅ | Auditoria de leitura | P1 | `CORE-03`, `SEC-08` | Login, refresh, logout e leituras auditados; consulta admin e retenção manual testada |
| `CORE-14` | ✅ | Validação e erros | P0 | `CON-05` | 4xx/5xx padronizados |
| `CORE-15` | ⬜ | Observabilidade do Core | P1 | `CORE-03` | Métricas e logs do serviço |
| `CORE-16` | ✅ | Dockerfile | P1 | `CORE-01` | Imagem Python 3.12 non-root, migrações no start e healthcheck validados localmente |
| `CORE-17` | ✅ | Testes unitários/integração | P0 | `QA-01` | Todos os endpoints implementados cobertos: saúde, auth, ativos, métricas, incidentes e auditoria |
| `CORE-18` | ✅ | Documentação de execução | P1 | `CORE-01` | `docs/RUNBOOK.md` cobre local, Docker e Compose, autenticação experimental e problemas comuns |

## SENT — Sentinel e telemetria

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `SENT-01` | ✅ | Modelo de coleta | P0 | `ARCH-09` | Política pura validada de intervalo, timeout, jitter e backoff |
| `SENT-02` | ✅ | Scheduler | P0 | `SENT-01` | Scheduler opt-in com mock, timeout e exclusão por UUID no processo; sem persistência, ativação automática ou lock entre processos |
| `SENT-03` | ✅ | Normalização de métricas | P0 | `CON-03` | Nomes, unidades, faixas e UTC validados na fronteira do adaptador; tradução por fornecedor permanece em `ADP-07` |
| `SENT-04` | ✅ | Histórico e retenção | P1 | `CORE-09` | Consulta por janela e retenção SQLite manual com simulação, confirmação e auditoria; sem agendamento automático |
| `SENT-05` | 🟡 | Regras de alerta | P0 | `CON-04` | Avaliador e reprodução opt-in de métricas mock integrados e testados; coleta ao vivo, incidentes e configuração persistente pendentes |
| `SENT-06` | 🟡 | Deduplicação e silenciamento | P1 | `SENT-05` | Política e simulação com replay mock testadas; persistência, autoria e integração ao envio pendentes |
| `SENT-07` | ⬜ | Notificações | P2 | `SENT-05` | E-mail/webhook configurável |
| `SENT-08` | ✅ | Fixtures de telemetria | P0 | `CON-08` | Cenários sintéticos normal, degradado, falha e ausência verificados pelo mock e testes |
| `SENT-09` | 🟡 | Testes de regras | P0 | `QA-02` | Bordas do avaliador e reprodução mock cobertas; integração de coleta e persistência ainda pendentes |
| `SENT-10` | 🟡 | Saúde do coletor | P1 | `SENT-02` | Contadores voláteis e último erro do scheduler mock testados; atraso de amostras, persistência e exposição operacional pendentes |
| `SENT-11` | ⬜ | Integração segura do scheduler | P1 | `SENT-02`, `SENT-03`, `ADP-10` | Ciclo de vida no Core, persistência idempotente, identidade de fonte e exclusão entre processos validados antes de fontes reais |

## ADP — Adaptadores

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `ADP-01` | ✅ | Interface de adaptador | P0 | `ARCH-06` | [Contrato de leitura, tipos e erros](../server/app/adapters/contracts.py), testado sem equipamento |
| `ADP-02` | ✅ | Mock adapter | P0 | `ADP-01` | [Snapshot sintético determinístico](../server/app/adapters/mock.py), testado sem rede |
| `ADP-03` | 🟡 | pfSense read-only | P0 | `ADP-01`, `SEC-03` | Adaptador (API REST pfrest) somente leitura com cliente `GET`-only, identidade fixada e leitura tolerante, testado contra servidor falso sintético; **primeira validação real (2026-12-22):** pfSense CE 2.7.2 com pfrest 2.4.3 via HTTPS, chave de leitura com privilégios mínimos (5 endpoints `GET`), identidade conferida no equipamento; Link/WAN, sistema, interfaces e serviços lidos. Ações (escrita), horários de pico e demais campos seguem não validados |
| `ADP-04` | 🟡 | UniFi read-only | P0 | `ADP-01`, `SEC-03` | Adaptador da Integration API oficial (detecção de prefixo, paginação, dispositivos, estatísticas, clientes sem MAC) testado contra servidor falso; **não** testado no UniFi real |
| `ADP-05` | ✅ | SNMP genérico — spike | P3 | `ADP-01` | [Avaliação offline e conversão sintética testada](architecture/SNMP-SPIKE.md); adaptador real não implementado |
| `ADP-06` | ✅ | Descoberta de equipamentos — escopo | P3 | `ADP-05` | [Escopo e limites documentados](architecture/DESCOBERTA.md); descoberta automática não implementada |
| `ADP-07` | ⬜ | Normalização por fornecedor | P0 | `ADP-03/04` | Modelo canônico único |
| `ADP-08` | ✅ | Timeout, retry e erros | P0 | `ADP-01` | Executor testado por fonte com espera limitada, retry e logs; limites de threads documentados |
| `ADP-09` | ⬜ | Fixtures de contrato | P0 | `ADP-03/04` | Testes sem equipamento |
| `ADP-10` | ⬜ | Credenciais mínimas | P1 | `SEC-03` | Guia por fornecedor |
| `ADP-11` | ⬜ | Matriz de compatibilidade | P1 | `ADP-03/04` | Versões suportadas |
| `ADP-12` | ✅ | Pesquisa de integração pfSense e UniFi | P1 | `ADP-06` | [Pesquisa e proposta](architecture/INTEGRACAO-PFSENSE-UNIFI.md) com APIs, autenticação, painéis, atalhos por risco, login persistente e plano de teste; nada implementado nem testado em equipamento |
| `ADP-13` | 🟡 | Conexão de teste somente leitura (pfSense e UniFi) | P0 | `ADP-10`, `ADP-11` | `python -m app.integrations add/test` com confirmação de identidade e chave sem eco ([guia](operations/INTEGRACOES.md)); falta executar contra os equipamentos reais e registrar versões em local privado |
| `ADP-14` | 🟡 | Painéis móveis pfSense, UniFi e Link/WAN | P1 | `ADP-03`, `ADP-04`, `ADP-07` | Aba **Rede** (conexões, Link/WAN, pfSense, UniFi, clientes só para admin) e módulos Firewall/Switches/Wi-Fi ligados ao estado real; leitura tolerante testada na JVM e contra o Core real sem integração; dados reais, normalização canônica (`ADP-07`) e validação em aparelho pendentes |
| `ADP-17` | ✅ | Registro de integrações e kit de contrato para novos sistemas | P0 | `ADP-03`, `ADP-16` | [Registro](../server/app/integrations/registry.py) + [integrações embutidas](../server/app/integrations/builtin.py) + pacote `contrib/` de carregamento isolado; [guia](development/ADAPTERS.md), [exemplo testado](development/examples/demo_adapter.py) e [kit de contrato](../server/tests/adapter_contract.py) (identidade fixada, credencial recusada, cliente sem escrita, sem segredo/MAC, cache, isolamento); 15 testes novos; pfSense e UniFi reais relidos pelo novo código ([ADR 0012](adr/0012-registro-de-integracoes.md)). Pendente fora deste ID: exibição genérica no app (`ADP-07`) e a licença |
| `MOB-20` | ⬜ | Migrar a cadeia de build do Android (AGP 9, Kotlin 2.5, Gradle 9, OkHttp 5) | P2 | `MOB-18` | PR automático do Dependabot (#7) **falhou o build** e foi encerrado; a migração é um conjunto (AGP, Kotlin, Gradle e testes com OkHttp 5 mudam juntos) e deve ser feita num PR próprio, com o CI e o `PackageInstaller` revalidados |
| `MOB-19` | 🟡 | Atualização automática ("ao vivo") das telas de leitura no app | P0 | `MOB-18`, `ADP-14` | [Política](../apps/mobile/app/src/main/java/dev/netra/mobile/LiveRefresh.kt) (20/30/60 s ou desligado, recuo exponencial até 5 min em falha) e ligação em *Visão geral* e *Rede*: só com a tela aberta, sem piscar nem perder a rolagem, pausa durante diálogos e resultado de ação; botão *Ao vivo* alterna o intervalo; 5 testes JVM; **não validado em aparelho** (comportamento de ciclo de vida, rolagem e consumo de bateria) |
| `ADP-16` | 🟡 | UniFi clássico: conta local somente leitura (sem 2FA) | P0 | `ADP-04`, `SEC-15` | [Adaptador](../server/app/integrations/unifi_classic.py) com login por sessão só em `/api/login` e `GET` depois, identidade fixada, MACs fora da saída; testes com controlador falso (`test_unifi_classic.py`) e **primeira leitura no UniFi Network 10.1.89 real** (4 dispositivos, 39 clientes); ações de escrita seguem exigindo a Integration API; validação no app e cobertura de outros modelos pendentes |
| `ADP-15` | 🟡 | Catálogo de atalhos e ações por camada de risco | P2 | `AUTO-01`, `ADP-14` | Atalhos no app (aba Rede) para as ações do catálogo, com pré-visualização, senha e confirmação T2, testados contra Core real e equipamentos falsos; equipamentos reais pendentes |
| `SEC-15` | 🟡 | Cofre de credenciais de integração | P0 | `SEC-03` | Cofre AES-256-GCM com chave separada `0600`, adulteração e chave ausente detectadas, nunca regenera chave; chave de ação separada e rotação automática pendentes |
| `MOB-17` | ⬜ | Biometria e confirmação reforçada (step-up) | P1 | `MOB-05` | Desbloqueio por biometria/PIN e reautenticação antes de ações T1+; validação em aparelho |

## MOB — Android

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `MOB-01` | ✅ | Projeto Android Kotlin | P0 | `ARCH-11` | Builds debug e release não assinado executados localmente; assinatura e validação em dispositivo são tarefas separadas |
| `MOB-02` | 🟡 | Tema/design system verde | P1 | `MOB-01` | Segunda rodada visual alinhada à referência (cabeçalho com sino, banner com arte, cartão de status, indicadores e módulos com ícones, barra inferior flutuante, brilho nas bordas, entrada animada); contrastes testados na JVM; revisão visual e acessibilidade em aparelho pendentes |
| `MOB-03` | 🟡 | Navegação | P0 | `MOB-01` | Login e navegação autenticada separados; barra inferior fixa e atalhos para listas, preservando detalhes; build e testes JVM passam, validação em dispositivo pendente |
| `MOB-04` | 🟡 | Cliente HTTP | P0 | `CON-01` | Cliente `HttpsURLConnection` manual testado na JVM; decisão Retrofit/OkHttp e erros completos pendentes |
| `MOB-05` | 🟡 | Auth e storage seguro | P0 | `CORE-11` | Login, refresh rotativo serializado, logout e sessão cifrada (AES-GCM, chave no Keystore) com testes JVM de adulteração, chave trocada e conteúdo inválido; Keystore real e retomada em aparelho pendentes |
| `MOB-06` | 🟡 | Dashboard | P0 | `MOB-04` | Radar tocável com filtro por estado, rosca por estado, atalhos, módulos planejados rotulados, incidentes abertos e barras por severidade; histórico real por métrica (1 h/24 h/7 dias) no detalhe do ativo com leitura por toque. Lógica testada na JVM (`ChartLogicTest`, `MetricSeriesRequestTest`); desenho, desempenho e TalkBack em aparelho pendentes |
| `MOB-07` | 🟡 | Ativos | P0 | `MOB-04` | Lista paginada, busca, detalhe e tradução de estados; seleção confirmada após resposta válida; testes de UI em dispositivo pendentes |
| `MOB-08` | 🟡 | Incidentes | P0 | `MOB-04` | Lista paginada e detalhe somente leitura; seleção confirmada após resposta válida; testes de UI em dispositivo pendentes |
| `MOB-09` | 🟡 | Offline, erro e loading | P1 | `MOB-04` | Mensagens por tipo de falha, navegação protegida durante requisição e última leitura boa reexibida só em memória (6 h, com horário e aviso) apenas em perda de rede, nunca em erro de identidade/autenticação, testadas na JVM; comportamento em aparelho sem rede pendente |
| `MOB-10` | 🟡 | Acessibilidade | P1 | `MOB-03` | Contraste WCAG AA (4,5:1) dos pares de cor usados verificado em teste JVM; rótulos persistentes, títulos para TalkBack e alvos de toque ≥ 52 dp implementados; TalkBack e toque em aparelho pendentes |
| `MOB-11` | ⬜ | Performance, RAM e bateria | P1 | `MOB-06` | Orçamento medido |
| `MOB-12` | 🟡 | Testes unitários/UI | P0 | `QA-01` | URL, HTTPS mock e integração JVM/Core testados; testes Android de UI pendentes |
| `MOB-21` | 🟡 | Build de release/assinatura | P1 | `MOB-01` | Gradle assina o release com chave fornecida por variáveis de ambiente; verificado com `apksigner` usando chave descartável e sem assinatura quando as variáveis faltam ([guia](operations/ASSINATURA-ANDROID.md)); chave de produção, AAB e pipeline pendentes |
| `MOB-22` | 🟡 | Documentação de instalação | P1 | `MOB-21` | Roteiro de teste em README do app, RUNBOOK e guia de assinatura; instalação do release assinado em aparelho não validada |

## GATE — Gateway e acesso remoto

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `GATE-01` | ⬜ | Escolha da arquitetura | P1 | `ARCH-05`, `SEC-01` | Decisão e ADR |
| `GATE-02` | ⬜ | TLS | P1 | `GATE-01` | Certificado válido e renovação |
| `GATE-03` | ⬜ | Auth no gateway | P1 | `SEC-04` | Sem bypass |
| `GATE-04` | ⬜ | Rate limit/WAF básico | P1 | `GATE-03` | Limites testados |
| `GATE-05` | ⬜ | Sem consoles expostos | P1 | `GATE-01` | Varredura confirma |
| `GATE-06` | ⬜ | Hardening do host | P1 | `SEC-10` | Checklist aplicado |
| `GATE-07` | ⬜ | Auditoria de acesso | P1 | `SEC-08` | Logs de conexão e auth |
| `GATE-08` | ⬜ | Teste de penetração interno | P1 | `QA-06` | Relatório e correções |
| `GATE-09` | ⬜ | Runbook de exposição/rollback | P1 | `OPS-04` | Passos e reversão |
| `GATE-10` | 🟡 | Documentação de rede | P1 | `GATE-01` | [Guia WireGuard](operations/ACESSO-REMOTO.md) com portas, fluxos e firewall e [ADR 0010](adr/0010-wireguard-acesso-remoto-operador-unico.md) proposto; nada executado em rede real; gateway reverso do ADR 0006 não documentado em detalhe |

## INFRA — Infraestrutura e DevOps

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `INFRA-01` | ✅ | Estrutura do monorepo | P0 | — | Mapa de pastas, responsabilidades funcionais e revisão transversal em `docs/MONOREPO.md`; responsáveis pessoais e `CODEOWNERS` não designados |
| `INFRA-02` | ✅ | Makefile/tasks | P1 | `INFRA-01` | Comandos locais padronizados e testados; responsabilidades funcionais em `docs/MONOREPO.md` |
| `INFRA-03` | ✅ | Docker Compose local | P1 | `CORE-16` | Core e volume sobem com `docker compose`; porta local e volume validados |
| `INFRA-04` | ✅ | CI lint + testes backend | P0 | `CORE-17` | `ruff` (regras em `ruff.toml`) e suíte rodam no workflow de contratos; proteção de `main` exigindo o check ainda pendente |
| `INFRA-05` | ✅ | CI Android | P1 | `MOB-01` | Workflow [android.yml](../.github/workflows/android.yml) (build debug, testes JVM, integração JVM/Core TLS, APK debug como artefato) executado com sucesso no GitHub nos commits `f63d579`, `8d56541` e `06e831e`; não valida o app em dispositivo |
| `INFRA-06` | 🟡 | CI docs/links | P2 | `DOC-09` | Workflow verifica links locais comuns e estrutura básica do HTML; validação completa de HTML e links externos pendente |
| `INFRA-07` | ⬜ | Staging | P2 | `INFRA-03` | Ambiente de validação |
| `INFRA-08` | ⬜ | Versionamento de imagens | P1 | `INFRA-03` | Tags por commit/release |
| `INFRA-09` | 🟡 | Backup e restore | P1 | `CORE-05` | `python -m app.backup` (cifra, manifesto, sem sobrescrita) com 7 testes e ensaio local sintético de ponta a ponta; agendamento, retenção, cópia externa e ensaio em host real pendentes |
| `INFRA-10` | ⬜ | Observabilidade do ambiente | P1 | `CORE-15` | Logs, métricas e alertas |
| `INFRA-11` | ⬜ | Hardening de containers | P1 | `CORE-16` | Non-root, limites e scan |
| `INFRA-12` | ⬜ | Documentação de deploy | P1 | `INFRA-03` | Passo a passo reproduzível |

## QA — Qualidade e testes

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `QA-01` | ✅ | Estratégia de testes | P0 | `PROD-02` | Pirâmide, ferramentas, isolamento, comandos, cobertura por área e lacunas documentados em `docs/QUALITY.md` |
| `QA-02` | 🟡 | Testes unitários backend | P0 | `CORE-17` | Cobertura de linhas/ramos medida e CI com mínimo provisório de 85%; meta definitiva depende de acordo |
| `QA-03` | ✅ | Integração com mocks | P0 | `ADP-02` | Fluxo Core→mock→banco→API autenticada testado sem rede; rollback e preservação de dados |
| `QA-04` | ✅ | Contract tests | P0 | `CON-09` | OpenAPI, exemplos, fixtures e paridade validados por `check_contracts.py` no CI |
| `QA-05` | 🟡 | E2E mobile/backend | P0 | `MOB-06` | Cliente Kotlin JVM → Core TLS sintético testado; fluxo em dispositivo Android e dashboard pendentes |
| `QA-06` | ⬜ | Testes de segurança | P1 | `SEC-13` | SAST/DAST e revisão |
| `QA-07` | 🟡 | Performance e carga | P2 | `CORE-09` | Baseline de 200 ativos sintéticos e p95 sequencial registrado; concorrência, rede e carga ampla pendentes |
| `QA-08` | ⬜ | Acessibilidade | P1 | `MOB-10` | Checklist WCAG |
| `QA-09` | ⬜ | Bateria e RAM Android | P1 | `MOB-11` | Medição em aparelho |
| `QA-10` | 🟡 | Resiliência | P1 | `ADP-08` | Falha/recuperação do banco, timeout e retry do mock testados; falhas de rede real e isolamento forte pendentes |
| `QA-11` | ✅ | Dados sintéticos reproduzíveis | P0 | `CON-08` | Seed determinístico: IDs e horários das fixtures, `received_at` sem relógio e teste comparando duas bases |
| `QA-12` | ⬜ | Relatório de qualidade | P1 | `QA-01` | Evidência por release |
| `QA-13` | ✅ | Dataset sintético com login | P0 | `CORE-07`, `CORE-11` | Carga transacional após setup, sem criar usuários; login, ativos, métricas, incidentes e logout testados |

## WEB — Site e marca

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `WEB-01` | ✅ | Landing page publicada | P0 | — | Site no ar |
| `WEB-02` | ✅ | Documentação publicada | P0 | — | Docs no repositório |
| `WEB-03` | 🟡 | Acessibilidade do site | P1 | `WEB-01` | Menu com teclado/Escape, foco visível e fallback sem movimento ou WebGL; auditoria WCAG AA completa pendente |
| `WEB-04` | ✅ | SEO, sitemap e Open Graph | P1 | — | Metadados e sitemap |
| `WEB-05` | ⬜ | Social preview do repositório | P2 | — | Upload manual da capa |
| `WEB-06` | 🟡 | Status/roadmap no site | P2 | `PROD-04` | Estado experimental e pendências visíveis; revisão periódica de precisão e roadmap detalhado pendentes |
| `WEB-07` | ⬜ | Analytics privacy-friendly | P3 | `WEB-01` | Opt-in e sem cookies |
| `WEB-08` | ⬜ | Testes de links/HTML | P2 | `INFRA-06` | CI valida o site |
| `WEB-09` | ⬜ | Otimização de imagens | P2 | `WEB-01` | PNG/WebP e lazy load |
| `WEB-10` | ✅ | Guia de identidade | P1 | — | `IDENTITY.md` atualizado |

## OPS — Operações e suporte

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `OPS-01` | ✅ | Runbook de instalação | P1 | `INFRA-12` | [Instalar](operations/INSTALAR.md) e [Central](operations/CENTRAL.md): instalação do zero no Linux (testada baixando da release) e Windows (instalador testado no CI) |
| `OPS-02` | ✅ | Runbook de upgrade | P1 | `INFRA-08` | [Atualização](RELEASE.md#atualizar-uma-instalação-existente): migrações automáticas ao iniciar com cópia anterior do banco (`netra-antes-*.db`), testadas |
| `OPS-03` | 🟡 | Runbook de backup/restore | P1 | `INFRA-09` | [Guia](operations/BACKUP.md) com comandos, garantias e limites; ensaio em host real e evidência periódica pendentes |
| `OPS-04` | ⬜ | Runbook de incidentes | P1 | `SEC-11` | Triagem e comunicação |
| `OPS-05` | ⬜ | Monitoramento do NETRA | P1 | `INFRA-10` | Sinais e alertas |
| `OPS-06` | ✅ | FAQ e suporte | P2 | — | [FAQ](FAQ.md) com as perguntas recorrentes sobre segurança, dados, instalação e modo de interação |
| `OPS-07` | ⬜ | Telemetria opt-in | P3 | `SEC-09` | Privacidade por padrão |
| `OPS-08` | ⬜ | Plano de capacidade | P2 | `QA-07` | Limites e crescimento |
| `OPS-09` | ✅ | Troubleshooting | P2 | `OPS-01` | [Solução de problemas](operations/TROUBLESHOOTING.md) por sintoma: Central, celular, integrações e ações |
| `OPS-10` | ⬜ | SLA e escopo de suporte | P2 | `OPS-06` | Expectativa explícita |

## MOD — Expansão modular

O catálogo interno é apenas metadado estático; nenhuma das funcionalidades abaixo está concluída. Ver [arquitetura modular](architecture/MODULAR.md).

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `MOD-01` | 🟡 | Fundação e gerenciador de módulos | P0 | `CORE-11`, `CORE-12`, `CORE-13` | Ciclo de vida isolado, permissões e testes; catálogo interno já iniciado |
| `MOD-02` | ⬜ | Power Manager | P2 | `MOD-01`, `AUTO-01` | Simulação, autorização, Android e laboratório validados |
| `MOD-03` | ⬜ | Topology | P1 | `MOD-01`, `CORE-08` | Evidências, conflitos, mapa Android e testes sintéticos |
| `MOD-04` | ⬜ | Switch Manager | P1 | `MOD-03` | Interfaces, criticidade e Android somente leitura testados |
| `MOD-05` | ⬜ | Firewall Manager | P1 | `MOD-01`, `ADP-03` | Adaptador, falhas e Android testados com dados sintéticos |
| `MOD-06` | ⬜ | Network Diagnostics | P1 | `MOD-01`, `SEC-04` | Escopo autorizado, falhas, histórico e Android testados |
| `MOD-07` | ⬜ | Sentinel modular | P1 | `MOD-01`, `SENT-01` | Regras, incidentes e Android validados com fixtures |
| `MOD-08` | ⬜ | Wi-Fi Manager | P1 | `MOD-03`, `ADP-04` | Capacidades, localização e Android testados |
| `MOD-09` | ⬜ | Hardware Monitor | P1 | `MOD-01` | Coleta simulada, agente seguro e Android testados |
| `MOD-10` | ⬜ | Service Manager | P1 | `MOD-01` | Dependências, falhas e Android testados |
| `MOD-11` | ⬜ | Backup & Configuration | P1 | `MOD-01`, `SEC-03` | Proteção, integridade, retenção e Android testados |
| `MOD-12` | ⬜ | Operations Center | P1 | `MOD-01`, `MOB-01` | Dashboard Android tolera falhas e módulos ausentes |
| `MOD-13` | ⬜ | Integração Intelligence | P2 | `MOD-01`, `SEC-09` | Especificação própria, contexto autorizado e testes de privacidade |
| `MOD-14` | 🔮 | Operation Manager | P2 | `AUTO-01..10` | Executor separado e simulado com aprovação e auditoria |

## Master–Client — implantação e vinculação

As tarefas abaixo ainda não estão concluídas; registrar evidências por sistema e não presumir confiança de QR ou descoberta.

> Os IDs `MOB-13` e `MOB-14` valem para as tarefas desta seção. As tarefas da seção Android que usavam os mesmos IDs passaram a ser `MOB-21` (build de release) e `MOB-22` (documentação de instalação).

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `ARCH-13` | 🟡 | Identidade da instalação e Core | P0 | `ARCH-03` | [ADR 0009](adr/0009-identidade-core-fixacao-chave.md) implementado no Core (`tls_setup`) e no app e verificado de ponta a ponta na JVM; revisão de segurança, recuperação em aparelho e troca de chave em campo pendentes |
| `SETUP-01` | ✅ | Especificar primeiro provisionamento | P0 | `ARCH-13`, `SEC-04` | [Especificação](security/PROVISIONAMENTO.md): acesso local, ameaças, interrupção e concorrência, com testes do assistente; não é revisão de segurança independente |
| `SETUP-02` | 🟡 | Criar primeiro admin sem senha padrão | P0 | `SETUP-01`, `CORE-11` | Comando experimental atômico e testes; proteção do host, recuperação e revisão de segurança pendentes |
| `SETUP-03` | 🟡 | Configurar nome, diretórios e TLS | P1 | `SETUP-01` | Assistente exige diretório privado sem alterar diretórios existentes, recusa identidade ausente após inicialização e par incompatível; testes em `test_setup_wizard.py`; nome da instalação, Windows e revisão independente pendentes |
| `SETUP-04` | 🟡 | Finalizar e bloquear assistente | P0 | `SETUP-02`, `SETUP-03` | Após a conclusão o assistente não pede nem cria administrador, não há rota HTTP de provisionamento e interrupções foram testadas; revisão de segurança e teste em host real pendentes |
| `MOB-13` | 🟡 | Cadastro de Core e validação TLS | P0 | `ARCH-13`, `MOB-01` | URL HTTPS manual, rejeição de certificado não confiável e fixação da chave pública (ADR 0009) com sonda sem credenciais testadas na JVM e contra o Core local; perfil persistente (endereço + identidade, cifrado, sem credenciais) testado na JVM; QR, múltiplos perfis (`MOB-15`) e validação em aparelho pendentes |
| `MOB-14` | ⬜ | Descoberta e QR opcionais | P2 | `MOB-13` | Escopo autorizado; não cria confiança automaticamente |
| `MOB-15` | ⬜ | Perfis isolados por Core | P1 | `MOB-13`, `MOB-05` | Contas, tokens e dados não cruzam instalações; testes |
| `MOB-16` | 🟡 | Fluxo móvel de sessão | P0 | `CORE-11`, `MOB-13` | Login, refresh, logout e retomada de sessão testados na JVM; offline e dispositivo pendentes |
| `OPS-11` | 🟡 | Serviço e instalação Linux | P1 | `SETUP-04` | Unit systemd e [guia](operations/SERVICO.md) experimentais; instalação, reinício e recuperação em host real pendentes |
| `OPS-12` | ⬜ | Serviço e instalação Windows | P1 | `SETUP-04` | Apenas orientação no [guia](operations/SERVICO.md); instalação não validada |
| `OPS-13` | 🟡 | Central de Comando (PC) | P1 | `SETUP-04`, `ADP-13` | [Central local](operations/CENTRAL.md): primeiro uso, Core, celular, conexão pfSense/UniFi em 2 passos, relatório de compatibilidade, logs e backup; console só em loopback com token, `Host`/`Origin` e CSP testados (`test_console.py`); autoteste do executável passa no Linux; uso com equipamentos reais e Windows interativo pendentes |
| `OPS-14` | 🟡 | Empacotamento e instalação de 1 clique | P1 | `OPS-13` | Executável PyInstaller, instalador Linux (`install.sh`, SHA-256, sem root) testado localmente, instalador Windows (Inno Setup) e [workflow](../.github/workflows/desktop.yml) que constrói e testa os dois no CI; [guia](operations/INSTALAR.md); pacotes não assinados, sem macOS/ARM/serviço no boot |
| `CLI-01` | 🟡 | Menu ASCII colorido com atalhos de teclado (`netra`) | P0 | `OPS-13` | [Menu](../server/app/tui/menu.py) em ANSI/`termios` (só biblioteca padrão), setas e atalhos, submenus, fallback sem cor/ASCII e sem TTY; [ADR 0011](adr/0011-terminal-primeiro.md); testado com teclas simuladas e **em terminal (pty) real neste PC**; falta paridade total com o painel e teste em outras distribuições |
| `CLI-02` | 🟡 | Comandos completos e categorizados (`netra <categoria> <ação>`) | P0 | `CLI-01` | [Comandos](../server/app/tui/commands.py): status, core, integracao, rede, modo, historico, atualizar, backup, logs, painel, configurar, com `--json`; `test_tui.py` e uso real contra pfSense/UniFi; faltam chaves de ação e relatório completo no menu |
| `CLI-03` | 🟡 | Compatibilidade multi-distro e testes do terminal | P1 | `CLI-01` | Executável real validado em contêineres Debian estável, Ubuntu 22.04, Fedora e Arch (versão, ajuda e autoteste completo com Core); `scripts/test_cli_e2e.py` (Linux, também no CI); alternativa sem cor/ASCII/sem TTY testada. Pendentes: Alpine/musl (o executável é glibc), Windows em terminal real e terminais sem UTF-8 reais |
| `CLI-04` | ✅ | Diagnóstico da instalação (`netra diagnostico`) | P1 | `CLI-02` | [Verificações](../server/app/tui/diagnostics.py) de permissões, certificado, disco, backup, Core, integrações, modo e atualização, com dicas; menu `[D]`, `--json`; 11 testes novos e uso na instalação real (apontou a ausência de backup) |
| `CLI-05` | ✅ | Autocompletar do terminal (`netra completar bash\|zsh`) | P2 | `CLI-02` | [Gerador](../server/app/tui/completion.py) a partir do `build_parser()` (comandos e opções novos entram sozinhos), ciente de posição e que pula valores de opções; testado em **bash real** (6 testes); zsh via `bashcompinit`, **não testado** |
| `OPS-15` | 🟡 | Atualização automática da Central (PC) | P1 | `OPS-14` | [Atualizador](../server/app/updater.py): consulta o GitHub oficial (6 h, desligável), identifica versão mais nova com pacote e soma completos, confere SHA-256 e tamanho, recusa durante ação em equipamento; Linux troca a pasta com reversão e Windows roda o instalador silencioso e reabre; cartão na Central e `netra-central update`; testes (`test_updater.py`, `test_console.py`), **ponta a ponta com o executável real no Linux** e contra o GitHub real; Windows validado só pelo CI; sem assinatura de código (`SEC-16`) |
| `MOB-18` | 🟡 | Atualização automática do app Android | P1 | `MOB-05` | Verificador (só versão mais nova, só URLs do repositório oficial), faixa na tela inicial com resultado guardado, download com SHA-256 e instalação pelo `PackageInstaller` (confirmação do sistema, mesma assinatura); testes JVM e verificação contra o GitHub real; permissão, instalador e interface **não validados em aparelho** |
| `SEC-16` | ⬜ | Assinatura de releases e artefatos | P1 | `OPS-15` | Assinar os pacotes (Authenticode no Windows, assinatura dos checksums) e verificar no atualizador, eliminando a dependência exclusiva do canal do GitHub |

## AUTO — Automação supervisionada

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `AUTO-01` | ✅ | Catálogo de ações | P2 | `SEC-10` | Catálogo (allowlist) em código com 5 ações em camadas T1/T2, impacto, cooldown, limite e reversão descritos; teste impede ações destrutivas ou de comando livre; [guia](operations/ACOES.md) |
| `AUTO-02` | 🟡 | Modelo de aprovação | P2 | `AUTO-01` | Modelo atual de um administrador: modo ligado só na Central + ação habilitada + senha a cada execução + digitação do alvo (T2); aprovação por segunda pessoa não existe |
| `AUTO-03` | ✅ | Pré-condições | P2 | `AUTO-01` | Pré-visualização resolve o alvo e checa pré-condições (existe, online, serviço permitido, MAC/porta válidos) antes de qualquer escrita; testada com equipamentos falsos |
| `AUTO-04` | ✅ | Execução com limites | P2 | `AUTO-02` | Timeout por chamada, uma execução por vez por alvo, cooldown, teto por hora e idempotência, todos testados; verificação posterior em segundo plano |
| `AUTO-05` | ⬜ | Rollback | P2 | `AUTO-03` | Nenhuma das ações atuais tem reversão a testar (reiniciar/ciclar voltam sozinhas); ações com reversão (por exemplo, bloqueio de endereço) não existem |
| `AUTO-06` | 🟡 | Auditoria e notificação | P2 | `AUTO-04` | Trilha de execuções e eventos de auditoria (sucesso, negação, erro) sem segredos, com histórico no app e na Central; notificação ao operador pendente |
| `AUTO-07` | ✅ | Dry-run | P2 | `AUTO-03` | Pré-visualização é a simulação sem efeito (`/actions/preview`), testada: não escreve nada e não cria execução |
| `AUTO-08` | ✅ | Kill switch | P2 | `AUTO-04` | Kill switch: modo somente leitura por padrão, arquivo adulterado ou ilegível falha fechado, `NETRA_FORCE_READ_ONLY`, botão de pânico na Central; vale na hora, inclusive entre preview e execução (testado) |
| `AUTO-09` | 🟡 | Testes de falha | P2 | `AUTO-05` | Falhas simuladas contra equipamentos falsos: chave revogada, identidade trocada, equipamento inalcançável, preview expirado, senha errada; falhas em equipamento real e cenários destrutivos pendentes |
| `AUTO-10` | 🔮 | Revisão de segurança | P2 | `AUTO-01..09` | Aprovação para release |

## REL — Release e comunidade

| ID | St | Tarefa | Pri | Dep | Pronto quando |
|:--|:--|:--|:--|:--|:--|
| `REL-01` | ⬜ | Licença | P1 | — | Arquivo `LICENSE` |
| `REL-02` | ✅ | Política de versões | P1 | `REL-01` | [Política de versões](RELEASE.md) (SemVer com pré-release, suporte só à mais recente) |
| `REL-03` | ✅ | Checklist de release | P1 | `REL-02` | [Checklist de release](RELEASE.md) com etapas e responsável |
| `REL-04` | ✅ | Notas de release | P1 | `REL-03` | Modelo de [notas de release](RELEASE.md) e histórico em [Releases](https://github.com/DevFalconszz/NETRA/releases) |
| `REL-05` | ✅ | Tag e artefatos | P1 | `REL-03` | Tag `vX.Y.Z-experimental`, artefatos anexados pelo CI e `SHA256SUMS` (APK e desktop) publicados em cada pré-release |
| `REL-06` | ✅ | GitHub Releases | P1 | `REL-05` | Pré-releases publicadas no GitHub Releases (v0.1.0 a v0.1.9); release estável depende da licença (`REL-01`) |
| `REL-07` | ⬜ | Código de conduta | P2 | — | `CODE_OF_CONDUCT.md` |
| `REL-08` | ✅ | Security policy | P1 | `SEC-14` | [SECURITY.md](../SECURITY.md) revisado: canal privado, metas de resposta, versões cobertas e fora de escopo |
| `REL-09` | ⬜ | Templates | P1 | `DOC-05` | Issue/PR revisados |
| `REL-10` | ⬜ | Roadmap público | P1 | `PLAN` | `ROADMAP.md` alinhado |
| `REL-11` | ⬜ | Guia de contribuição | P1 | `DOC-06` | `CONTRIBUTING` completo |
| `REL-12` | ⬜ | Retrospectiva pós-release | P2 | `REL-06` | Lições e ações |

---

## Fora de escopo (por enquanto)

- Execução remota arbitrária ou shell em equipamentos.
- Substituir firewall, switch ou controlador do fornecedor.
- Acesso a redes sem autorização explícita.
- Multi-tenant, faturamento e SLA enterprise no 1.0.
- App iOS no MVP.
- SSO empresarial no MVP.
- Automação irrestrita ou sem aprovação humana.
- Coleta de dados reais de clientes no repositório público.

## Dependências externas

| Dependência | Usada em | Risco | Plano |
|:--|:--|:--|:--|
| API pfSense | `ADP-03` | Mudança de versão | Fixtures e matriz de compatibilidade |
| API UniFi | `ADP-04` | Mudança de versão | Fixtures e feature flag |
| Android SDK | `MOB` | Requisitos de build | Versões fixadas no CI |
| GitHub Actions | `INFRA` | Limites e mudanças | Workflows versionados |
| GitHub Pages | `WEB` | Publicação | Deploy validado |
| Certificado TLS | `GATE-02` | Expiração | Renovação automatizada |

## Histórico do backlog

| Data | Mudança |
|:--|:--|
| 2026-12-30 | `ADP-17`: registro de integrações aberto a contribuições; banner novo; refresh de README, STATUS e ROADMAP; versão 0.3.0-experimental. |
| 2026-12-23 | `DOC-13`: documentação alinhada ao código; linhas corrompidas em `SEC-10`, `MOB-11`, `QA-05` e nas dependências externas restauradas; IDs duplicados viraram `MOB-21` e `MOB-22`. |
| 2026-12-22 | Governança do GitHub: PRs do Dependabot #5 (Actions) e #6 (Python) mesclados após teste; #7 (Android) encerrado e `MOB-20` registrada; issues #1 e #2 concluídos, #3 e #4 atualizados; branch `develop` removida. |
| 2026-12-22 | `MOB-19`: atualização automática das telas de leitura no app (base para operações reais acompanhadas em tempo real). |
| 2026-12-22 | `CLI-01/02` (🟡): comando `netra` (menu ASCII e comandos categorizados) e [ADR 0011](adr/0011-terminal-primeiro.md); `CLI-03` (outras distribuições) pendente. |
| 2026-12-22 | `ADP-16`: UniFi clássico por conta local somente leitura (o controlador self-hosted não oferece chave de API); primeira leitura real. |
| 2026-12-22 | `ADP-03`: primeira validação em pfSense real (somente leitura); `CLI-01..03` registradas (NETRA priorizando terminal com painel ASCII). |
| 2026-12-23 | `OPS-15`, `MOB-18`: atualização automática (identificação e instalação guiada) na Central e no app, versão 0.2.1; `SEC-16` registrada (assinatura de pacotes). |
| 2026-12-22 | `AUTO-01..09`, `ADP-15`: motor de ações e modo de interação (somente testados contra equipamentos falsos); `SEC-12/13/14`, `REL-08`, `OPS-01/02/06/09`, `DOC-07/08`, `REL-02..06` concluídas ou avançadas com evidência. |
| 2026-12-22 | `OPS-13/14`: Central de Comando e empacotamento (Linux/Windows) parciais; autoteste do executável no Linux; Windows validado só pelo CI. |
| 2026-12-21 | `ADP-03/04/13` e `SEC-15` parciais: integração somente leitura com pfSense e UniFi no Core (cofre, cliente `GET`-only com identidade fixada, rotas `/integrations`), testada com servidores falsos; equipamentos reais pendentes. |
| 2026-12-21 | `ADP-12`: pesquisa de integração pfSense/UniFi publicada; novas tarefas `ADP-13..15`, `SEC-15` e `MOB-17`. |
| 2026-12-11 | `MOB-05` e `MOB-16` parciais: refresh opaco rotativo serializado em memória, sem repetição após falha ambígua; Keystore e teste em dispositivo pendentes. |
| 2026-12-11 | `MOB-07` e `MOB-08` parciais: busca de ativos e paginação de listas no cliente; validação Android em dispositivo pendente. |
| 2026-12-11 | `MOB-06` parcial: visão geral de ativos e incidentes com estados da página e saúde do processo; validação Android em dispositivo pendente. |
| 2026-12-10 | `MOB-01`: builds debug e release não assinado locais; `MOB-02..05`, `MOB-07..09`, `MOB-12`, `ARCH-11` e `QA-05` parcialmente: protótipo Android e integração Kotlin JVM/Core TLS; validação em dispositivo e funções de sessão pendentes. |
| 2026-12-10 | `QA-13`: carga sintética após setup, com login e leitura autenticada de ativos, métricas e incidentes testados; sem criar usuários. |
| 2026-12-10 | `CON-11`: avaliação estática reproduzível de gerador Kotlin; adoção adiada até cliente Android e revisão de segurança. |
| 2026-12-10 | `QA-07` parcial: benchmark reproduzível sequencial com 200 ativos sintéticos e baseline local documentado; carga concorrente pendente. |
| 2026-12-10 | `QA-02` e `QA-10` parciais: cobertura de linhas/ramos com gate provisório e testes sintéticos de queda, timeout, retry e recuperação. |
| 2026-12-10 | `DOC-12`: quadro manual de estado por componente e limites de validação em `docs/STATUS.md`. |
| 2026-12-10 | `DOC-06` e `DOC-11`: guia de estilo e passos para contribuir; `DOC-09` e `INFRA-06` parciais com verificação offline de links locais e HTML básico no CI. |
| 2026-12-10 | `SENT-10` parcial: snapshot volátil dos ciclos do scheduler sintético, contadores e erros categorizados. |
| 2026-12-10 | `SENT-06` parcial: política em memória de deduplicação e snooze testada; sem persistência ou notificações. |
| 2026-12-10 | `SENT-04`: retenção SQLite manual de métricas, simulação por padrão e exclusão auditada; consulta por janela já existente. |
| 2026-12-10 | `SENT-05`, `SENT-09` parciais e `SENT-08`: avaliador puro de regras e cenários sintéticos testados; integração de incidentes pendente. |
| 2026-12-10 | `SENT-03`: métricas canônicas validadas por nome, unidade e faixa; timestamps normalizados para UTC e respostas de adaptador revalidadas. |
| 2026-12-10 | `SENT-02`: scheduler opt-in de leitura mock, com reserva por UUID no processo, timeout, backoff e testes de concorrência; sem persistência ou coordenação entre processos. |
| 2026-12-10 | `SENT-01`: política pura de polling com validação de intervalo/timeout, jitter e backoff testados. |
| 2026-12-10 | `INFRA-01`: mapa do monorepo com responsabilidades funcionais, estado de cada área e revisão transversal; designação de pessoas permanece pendente. |
| 2026-12-10 | `INFRA-02`: Makefile com instalação, lint, fixtures, contrato, testes e compatibilidade; comandos verificados localmente. |
| 2026-12-10 | `CORE-18`: `docs/RUNBOOK.md` consolida execução local, Docker e Compose, verificação, autenticação experimental e problemas comuns. |
| 2026-12-09 | `INFRA-04`: `ruff` em `server[dev]`, regras `E4,E7,E9,F,I` em `ruff.toml` e lint no CI antes da suíte; proteção de branch ainda pendente. |
| 2026-12-09 | `QA-01`: estratégia de testes, pirâmide, ferramentas, isolamento, comandos e lacunas registrados em `docs/QUALITY.md`. |
| 2026-12-09 | `QA-04` e `CORE-17`: contrato/exemplos/fixtures/paridade no CI e todos os endpoints implementados cobertos por testes. |
| 2026-12-09 | `QA-11`: seed determinístico corrigido para `received_at`; teste compara duas bases semeadas e exige snapshots idênticos. |
| 2026-12-09 | `SEC-08`: logs JSON sem query, header ou mensagem de exceção; `httpx`/`httpcore` silenciados e eventos de auditoria redigidos testados. |
| 2026-12-09 | `SEC-05`: expiração, rotação com detecção de reuso, logout e bloqueio de usuário desativado cobertos por testes. |
| 2026-12-09 | `CON-06`: convenção de paginação, filtros e ordenação documentada; ordem fixa com desempate e paginação sem lacunas testada. |
| 2026-12-09 | `CON-10`: `docs/API.md` com exemplos de request/response, erros e limites por endpoint, derivados do contrato e do seed. |
| 2026-12-09 | `INFRA-03`: Compose local com volume nomeado, porta restrita e readiness validado. |
| 2026-12-09 | `CORE-16`: imagem Docker non-root com migrações no start, healthcheck e readiness validados localmente. |
| 2026-12-09 | `CORE-13`: auditoria de refresh, consulta administrativa e retenção manual de 90 dias; leituras de dados registradas. |
| 2026-12-09 | `CORE-10`: incidentes em lista e detalhe, com prioridade, filtros, linha do tempo e auditoria; transição de estado permanece fora do MVP. |
| 2026-12-09 | `CORE-09`: métricas atual e série por janela, autenticadas, auditadas e testadas; dados locais, sem coleta. |
| 2026-12-07 | `ADP-08`: executor de leitura com timeout de espera, retry limitado, erros seguros e testes de isolamento. |
| 2026-12-07 | `QA-03`: importação mock de inventário e consulta autenticada integradas e testadas sem rede. |
| 2026-12-07 | `CORE-08`: inventário local autenticado, auditado e testado; sem integração com equipamentos. |
| 2026-12-07 | `ADP-02`: adaptador mock para ativos, métricas e incidentes sintéticos; sem acesso à rede. |
| 2026-12-07 | `ADP-01`: interface de leitura, modelos canônicos e taxonomia de erros testados; mock e controles de E/S pendentes. |
| 2026-12-07 | `CON-07`: gate de compatibilidade em pull requests com oasdiff fixado e cenários sintéticos. |
| 2026-12-07 | `ARCH-07`: ADR 0008 registra versão da API e política de compatibilidade; automação continua pendente em `CON-07`. |
| 2026-12-07 | `CORE-13`: auditoria experimental de logout, com revogação e evento na mesma transação. |
| 2026-12-07 | `CORE-13`: auditoria experimental de sucesso, falha e bloqueio de login sem credenciais. |
| 2026-12-07 | `CORE-12`: base de autorização por escopos testada; rotas de dados ainda não existem. |
| 2026-12-07 | `SETUP-02`: comando experimental de primeiro admin; assistente e revisão de segurança continuam pendentes. |
| 2026-12-07 | `CORE-11`: endpoints experimentais de login, refresh e logout; provisionamento e auditoria pendentes. |
| 2026-12-07 | `SEC-07`: limitador SQLite interno testado, ainda sem integração HTTP. |
| 2026-12-07 | `CORE-11`: sessões internas, rotação e detecção de reuso; login HTTP ainda pendente. |
| 2026-12-07 | `CORE-11`: primitivas internas de senha Argon2id e tokens opacos; autenticação HTTP continua pendente. |
| 2026-12-07 | `SEC-03`: política de segredos; `CORE-07`: seed recusa banco preenchido sem apagar dados. |
| 2026-12-07 | M1: envelope único de erro para 4xx/5xx, com trace id e sem stack trace. |
| 2026-12-07 | M1: repositórios read-only para ativos, métricas, incidentes e auditoria. |
| 2026-12-07 | M1: seed idempotente carrega as fixtures sintéticas no SQLite. |
| 2026-12-07 | M1: contract tests no CI validam OpenAPI 3.0.3, exemplos, fixtures e paridade com o Core. |
| 2026-12-07 | M1: fixtures sintéticas com quatro cenários e validador sem dependências. |
| 2026-12-07 | M1: logging JSON com trace id por requisição, sem query string ou credencial. |
| 2026-12-07 | M1: schema SQLite versionado com SQLAlchemy 2.x e Alembic; readiness passa a 200 após migração. |
| 2026-12-07 | M1: estratégia de eventos/telemetria com polling, séries, retenção e regras. |
| 2026-12-07 | M1: esqueleto do Core com health, readiness honesto, config por ambiente e testes. |
| 2026-12-07 | M1: contrato OpenAPI v0 e schemas de ativos, métricas, incidentes e erros publicados. |
| 2026-12-07 | M1: ADR de gateway e design de AuthN/AuthZ publicados. |
| 2026-12-07 | M1: arquitetura C4, modelo de dados e ADRs 0003–0005 publicados. |
| 2026-12-07 | M1: personas, escopo, requisitos funcionais, RNF e MoSCoW publicados. |
| 2026-12-07 | Criação do plano mestre, backlog completo, glossário e alinhamento de README/roadmap. |
| 2026-12-02 | Publicação do site, metadados e nova identidade visual. |

> Atualize este histórico a cada revisão relevante do escopo.

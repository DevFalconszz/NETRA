> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Plano](PLAN.md) · [Backlog](TODO.md) · [Qualidade](QUALITY.md) · [Segurança](../SECURITY.md)

# NETRA · Status do projeto

**Atualização manual: 23 de dezembro de 2026.** Este quadro resume o repositório; não é monitoramento em tempo real nem garantia de prontidão. O [backlog](TODO.md) contém as tarefas e dependências; os testes e workflows são a evidência executável.

> [!WARNING]
> NETRA é experimental e não está pronto para produção. O MVP previsto é single-tenant e somente leitura de equipamentos; as integrações reais e as ações são experimentais. O Core Master é o servidor da instalação; o Android é um cliente experimental.

| Área | Implementado e verificado | Pendente ou não validado |
|:--|:--|:--|
| Core | API local experimental, SQLite/migrações, sessões opacas, escopos por papel, leituras de inventário, métricas, incidentes e auditoria, rotas `/integrations` e `/actions`, backup cifrado. | Segurança e recuperação para produção, autorização por recurso e deploy seguro. |
| Contrato | OpenAPI 3.0.3, fixtures, verificações e avaliação de geração Kotlin. | SDK não adotado; `PATCH /incidents/{id}` não implementado. |
| Adaptadores | Mock sintético; pfSense (pfrest) e UniFi somente leitura. Primeira leitura real no pfSense CE 2.7.2 e no UniFi Network 10.1.89 (conta local). | UniFi pela Integration API oficial só com servidor falso; switches; normalização (`ADP-07`) e matriz de compatibilidade (`ADP-11`). |
| Sentinel | Política de polling, scheduler opt-in de mock, validação de métricas, regras e snooze em memória e retenção manual com simulação. | Integração ao Core e persistência de regras/incidentes, notificações, coordenação entre processos e coleta real periódica. O scheduler não inicia com a API. |
| Android | Leitura por HTTPS, identidade do Core fixada, sessão cifrada (Keystore, testada na JVM), aba Rede, atalhos de ação, atualização automática; testes JVM. | Testes em aparelho (Keystore, interface, instalador, acessibilidade) e uso offline. |
| Infraestrutura | Docker/Compose locais, Central de Comando e `netra` no terminal, pacotes Linux/Windows, CI de Core, Android, desktop, docs e CodeQL. | TLS/proxy seguro, ensaio de restore em host real, assinatura de pacotes (`SEC-16`), proteção de branch obrigatória. |
| Produto | Personas, requisitos e métricas de sucesso documentados. | Entrevistas e validação com participantes reais (`PROD-08`); não há evidência de adoção. |
| IA e operações | Modo de interação com ações catalogadas, desligado por padrão, testado só com equipamentos falsos. | Ações em equipamentos reais, rollback; módulo de IA não implementado. |
| Governança | Documentação, backlog, guias, política de versões e de disclosure, pré-releases no GitHub. | Licença (`REL-01`) e demais decisões do mantenedor; repositório público com intenção open source, sem licença escolhida. |

## Evidências e limites

- Em 22/12/2026, o CI (workflow *Contracts & Core tests*, commit `fe265ea`, Python 3.11) executou **389 testes** e mediu **85,36% agregado de linhas e ramos** em `server/app`, pouco acima do limite provisório de 85%. Isso não representa validação de hardware, clientes reais ou produção.
- A verificação de links não cobre links externos, âncoras Markdown, ortografia ou conformidade HTML completa.
- Os workflows Android e Desktop passaram no commit `fe265ea` (22/12/2026). O APK não foi testado em emulador ou aparelho.
- As metas de produto e formas de medição estão em [métricas de sucesso](product/METRICS.md); não atribua resultados sem dados observados.

Atualize este quadro quando uma entrega mudar o estado de uma área e registre a data e a evidência verificável. Não substitua o backlog por esta página.

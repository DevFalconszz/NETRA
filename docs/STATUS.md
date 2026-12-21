> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Plano](PLAN.md) · [Backlog](TODO.md) · [Qualidade](QUALITY.md) · [Segurança](../SECURITY.md)

# NETRA · Status do projeto

**Atualização manual: 11 de dezembro de 2026.** Este quadro resume o repositório; não é monitoramento em tempo real nem garantia de prontidão. O [backlog](TODO.md) contém as tarefas e dependências; os testes e workflows são a evidência executável.

> [!WARNING]
> NETRA é experimental e não está pronto para produção. O MVP previsto é single-tenant e somente leitura de equipamentos, com dados sintéticos. O Core Master é o servidor da instalação; o Android é um cliente experimental.

| Área | Implementado e verificado | Pendente ou não validado |
|:--|:--|:--|
| Core | API local experimental, SQLite/migrações, autenticação por sessões opacas, escopos por papel e leituras de inventário, métricas, incidentes e auditoria; testes locais. | Segurança e recuperação para produção, autorização por recurso e deploy seguro. |
| Contrato | OpenAPI 3.0.3, fixtures, verificações e avaliação de geração Kotlin; 12 de 13 operações implementadas. | SDK não adotado; `PATCH /incidents/{id}` não implementado e alterações de estado seguem fora do MVP. |
| Adaptadores | Interface read-only, executor e mock sintético. | Integrações reais UniFi, pfSense e switches; validação em laboratório autorizado. |
| Sentinel | Política de polling, scheduler opt-in de mock, validação de métricas, regras e snooze em memória e retenção manual com simulação. | Integração ao Core e persistência de regras/incidentes, notificações, coordenação entre processos e coleta real. O scheduler não inicia com a API. |
| Android | Protótipo Kotlin de leitura por HTTPS, refresh rotativo com sessão cifrada (Keystore, testado na JVM), visão geral parcial, busca/paginação e testes JVM com servidor mock e Core TLS sintético. | Testes em aparelho, vínculo de identidade, validação do Keystore em aparelho e uso offline. |
| Infraestrutura | Imagem Docker e Compose local experimentais; CI de Core/contratos configurado; verificações locais de documentação adicionadas ao workflow. | TLS/proxy seguro, backup e restore, publicação de imagem e proteção de branch obrigatória; workflow novo ainda depende da execução no GitHub. |
| Produto | Personas, requisitos e métricas de sucesso documentados. | Entrevistas e validação com participantes reais (`PROD-08`); não há evidência de adoção. |
| IA e operações | Propostas documentadas com limites de segurança. | Módulo de IA e operações supervisionadas não implementados; IA não executa ações administrativas diretamente. |
| Governança | Documentação, backlog e guias de contribuição disponíveis. | Licença, política de releases e demais decisões do mantenedor pendentes; repositório público com intenção open source, sem licença escolhida. |

## Evidências e limites

- Em 10/12/2026, `make coverage` executou **215 testes** e mediu **91,23% agregado de linhas e ramos** em `server/app` no Python 3.10; o limite de CI de 85% é provisório. Isso não representa validação de hardware, clientes reais ou produção.
- A verificação de links não cobre links externos, âncoras Markdown, ortografia ou conformidade HTML completa. O workflow novo só estará confirmado após execução no GitHub.
- APK debug e release não assinado foram construídos localmente; o teste Kotlin/Core usa JVM e TLS temporário. O workflow Android ainda precisa executar no GitHub e o APK não foi testado em emulador ou aparelho.
- As metas de produto e formas de medição estão em [métricas de sucesso](product/METRICS.md); não atribua resultados sem dados observados.

Atualize este quadro quando uma entrega mudar o estado de uma área e registre a data e a evidência verificável. Não substitua o backlog por esta página.

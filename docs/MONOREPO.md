> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Arquitetura](architecture/README.md) · [Contribuição](../CONTRIBUTING.md)

# NETRA · Estrutura e responsabilidades do monorepo

Este mapa indica **onde cada tipo de mudança pertence**, não a existência de equipes ou de uma revisão automática. O Core é experimental; o MVP previsto é single-tenant, somente leitura de equipamentos e baseado em dados sintéticos. O Android é cliente do Core Master, não o servidor.

## Mapa de áreas

| Caminho | Responsabilidade e localização atual | Estado |
|:--|:--|:--|
| [`server/`](../server/README.md) | Core Master: API, sessões, autorização, persistência, migrações, auditoria, adaptadores e testes Python em `server/tests/`. | Esqueleto experimental implementado e testado localmente; não pronto para produção. |
| [`contracts/`](../contracts/README.md) | Contrato OpenAPI versionado, exemplos e fixtures sintéticas compartilhadas. Mudanças de API devem alinhar contrato, implementação e testes. | Contrato e verificações implementados; uma operação do contrato permanece planejada. |
| [`apps/mobile/`](../apps/mobile/README.md) | Cliente Android/Kotlin, consumidor da API do Core. | Protótipo experimental com builds locais e integração do cliente JVM; testes em dispositivo e funções de sessão pendentes. |
| [`apps/console/`](../apps/console/README.md) e [`hardware/`](../hardware/README.md) | Extensões de console e hardware opcionais. | Planejadas; não integram o MVP atual. |
| [`modules/`](../modules/README.md) | Documentação dos módulos e fronteiras de adaptadores. A interface, o mock e seu executor estão em `server/app/adapters/`. | Mock implementado; adaptadores reais e coleta automática planejados. |
| [`infrastructure/`](../infrastructure/README.md) | Orientação de infraestrutura; o Compose local está em [`compose.yaml`](../compose.yaml), a imagem em `server/Dockerfile`. | Container e Compose locais experimentais; deploy seguro e backup não validados. |
| [`tests/`](../tests/README.md) | Espaço para testes compartilhados futuros. | Documentação; os testes executáveis do Core estão em `server/tests/`. |
| [`scripts/`](../scripts/README.md) e [`Makefile`](../Makefile) | Verificações de contrato e compatibilidade e atalhos de desenvolvimento. | Implementados para ambiente local; compatibilidade requer `oasdiff`. |
| [`docs/`](README.md) | Documentação de produto, arquitetura, segurança, execução e site estático publicado. | Documentos e site existem; conteúdo planejado é identificado como tal. |
| [`assets/`](../assets/README.md) | Recursos visuais do projeto; o site também mantém recursos em `docs/assets/`. | Recursos existentes; não é uma fonte de dados de rede. |
| [`.github/`](../.github/workflows/) | Workflows, modelos de issue e PR e instruções do repositório. | CI de contratos/Core e publicação do site configurados; proteção de branch não confirmada. |

## Responsabilidades de mudança e revisão

O **responsável funcional** é a área da tabela, não uma pessoa designada. Quem propõe uma mudança deve envolver o mantenedor do repositório e identificar no PR todas as áreas afetadas. Não há `CODEOWNERS` configurado nem pessoas ou equipes formalmente atribuídas por este documento; atribuições e regras obrigatórias de revisão dependem de decisão do mantenedor. Não se presume que CI ou aprovação bloqueiem um merge sem proteção de branch configurada.

| Mudança | Áreas que devem ser consideradas juntas |
|:--|:--|
| Rota, schema, erro ou comportamento da API | `server/`, `contracts/`, testes do Core e exemplos em `docs/API.md`; compatibilidade conforme [ADR 0008](adr/0008-versionamento-api.md). |
| Modelo persistido | `server/app/`, migração Alembic, testes e documentação do modelo. Não alterar banco de usuário como parte da validação. |
| Auth, sessão, segredos ou auditoria | `server/`, testes negativos, contrato quando aplicável e `docs/security/`; seguir [SECURITY.md](../SECURITY.md) e ADRs relevantes. |
| Adaptador | Interface/mock em `server/app/adapters/`, testes sintéticos e `modules/`; integrações reais permanecem separadas, read-only e sujeitas a validação própria. |
| Site ou documentação | `docs/`, links e workflow de publicação quando afetado; não incluir topologia ou credenciais reais. |
| Ferramentas, CI ou container | `Makefile`, `scripts/`, `.github/workflows/`, `server/Dockerfile` ou `compose.yaml`, conforme o componente; atualizar o [roteiro](RUNBOOK.md). |

Use [CONTRIBUTING.md](../CONTRIBUTING.md) para o fluxo e [QUALITY.md](QUALITY.md) para os testes e suas limitações. Mudanças que cruzam áreas não transferem a responsabilidade de manter contrato, testes e documentação alinhados.

## Limites

- Não mover código apenas para coincidir com uma arquitetura futura: a localização acima descreve o repositório atual.
- Não presumir que pastas documentais contenham Android, coleta, integrações reais ou infraestrutura de produção.
- Não conceder à IA execução direta de operações administrativas; quaisquer escritas futuras exigem autorização separada, confirmação humana, avaliação de impacto, auditoria, limites e recuperação.
- O repositório é público com intenção open source; licença e permissões de contribuição continuam pendentes de decisão.

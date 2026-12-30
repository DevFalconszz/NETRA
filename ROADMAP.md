> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano mestre](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA — Roadmap por fases

Este roadmap é a **visão resumida** do caminho. A estratégia completa, o caminho crítico e os riscos estão no [Plano mestre](docs/PLAN.md); as tarefas acionáveis estão no [Backlog](docs/TODO.md).

> [!IMPORTANT]
> O roadmap diferencia **intenção** de **entrega verificável**. Uma fase só é marcada como concluída quando seus critérios de saída podem ser demonstrados. As estimativas são relativas, não compromissos de prazo.

## Visão geral

| Marco | Fase | Foco | Estado | Critério de saída |
|:--|:--|:--|:--|:--|
| **M0** | Fundação | Documentação, marca, site e publicação | ✅ Concluído | Docs navegáveis, site no ar, metadados configurados. |
| **M1** | Definição | Requisitos, arquitetura, contratos v0 e threat model | 🟡 Quase | ADRs 0001–0012, OpenAPI e threat model publicados; requisitos ainda sem validação com participantes reais (`PROD-08`). |
| **M2** | MVP read-only | Core + Android + terminal | ✅ Concluído (experimental) | Demo local reproduzível, CI verde, app funcionando no aparelho do mantenedor. |
| **M3** | Integrações reais | pfSense/UniFi read-only, registro para novos sistemas, histórico e alertas | 🟡 Em andamento | pfSense e UniFi lidos em equipamentos reais ✅; histórico/alertas e novos sistemas pendentes. |
| **M4** | Acesso remoto | Gateway, TLS, autenticação, autorização e rate limit | 📄 Documentado | Guia WireGuard escrito; **nada validado** em rede real. |
| **M5** | Operações supervisionadas | Ações allowlist com aprovação, dry-run e rollback | 🟡 Motor pronto | Testado com equipamentos falsos; falta uma ação completa em equipamento real. |
| **M6** | Release 1.0 | Licença, runbooks, backup, upgrade e suporte | ⬜ A fazer | Licença definida, assinatura de pacotes, runbooks testados. |

**Sequência:** `M0 ✅ → M1 ✅ → M2 ✅ → M3 🟡 → M4 → M5 → M6`

A expansão para os 11 módulos e Intelligence está detalhada em [Evolução modular](docs/architecture/MODULAR.md) e nas tarefas `MOD` do [backlog](docs/TODO.md). Eles permanecem planejados; operações administrativas ficam condicionadas aos controles de M5.

O modelo [Master–Client](docs/adr/0007-master-client.md) acrescenta provisionamento inicial local seguro, vínculo TLS e sessões por instalação antes do uso; suporte Linux e Windows só será declarado após testes de instalação, serviço, atualização e recuperação. O repositório é público com proposta open source, mas a licença depende da decisão do mantenedor (`REL-01`).

### Avaliação de licença — decisão pendente

| Opção a avaliar | Aspecto a considerar |
|:--|:--|
| MIT | Permissiva; poucas condições para redistribuição. |
| Apache 2.0 | Permissiva; inclui disposições explícitas sobre patentes e avisos. |
| GPLv3 | Copyleft para distribuição de trabalhos derivados, sujeito aos termos da licença. |
| AGPLv3 | Copyleft que também prevê disponibilização de código em determinadas interações pela rede. |

Esta comparação é orientação inicial, não aconselhamento jurídico nem escolha de licença. O mantenedor deverá definir distribuição, modificações e contribuições, registrar a decisão, publicar `LICENSE` e atualizar metadados e documentação (`REL-01`, `DOC-03`).

> [!NOTE]
> Há trabalho em M3 e M5 antes de os critérios de saída de M1 e M2 estarem demonstrados. Isso diverge da regra abaixo; manter a regra ou registrar a exceção é decisão do mantenedor.

**Regra de bloqueio:** um marco não começa se o critério de saída do anterior não estiver demonstrado. Exceção: spikes técnicos curtos, registrados como tarefa e limitados a um timebox.

## M0 — Fundação ✅

**Objetivo:** criar uma base coerente para que o projeto possa ser entendido, criticado e evoluído sem ambiguidade.

- [x] README, visão de arquitetura e diretrizes para agentes.
- [x] Modelo genérico de topologia, inventário e diagnóstico por instalação.
- [x] Identidade visual e landing page estática.
- [x] Publicação contínua no GitHub Pages.
- [x] Metadados do repositório (descrição, homepage e topics).
- [x] Templates de issue e PR.
- [x] Plano mestre e backlog executável.
- [x] Glossário de termos.
- [ ] Definir licença.
- [x] Configurar CI de qualidade (lint, testes, links).

**Critérios de saída:** documentação navegável, site no ar, plano e backlog publicados. A licença fica como pendência explícita para M6.

## M1 — Definição

**Objetivo:** decidir o que será construído antes de escrever código de produção.

- [x] Personas, jobs-to-be-done e escopo.
- [x] Requisitos funcionais e não funcionais do MVP.
- [x] C4 nível 1 e 2.
- [x] ADRs de autenticação, persistência e adaptadores.
- [x] OpenAPI v0 e schemas base.
- [x] Threat model STRIDE.
- [x] Estratégia de testes.

**Critérios de saída:** requisitos aprovados, decisões registradas, contrato v0 e ameaças mapeadas.

**Estado:** as entregas estão publicadas; falta registrar a aprovação dos requisitos e a revisão de arquitetura (`ARCH-12`).

## M2 — MVP read-only

**Objetivo:** provar o fluxo ponta a ponta com dados simulados, sem tocar em equipamentos reais.

- [x] Serviço FastAPI com health check e OpenAPI.
- [x] Banco, migrações e seed sintético.
- [x] API de inventário, métricas e incidentes.
- [x] Mock adapter e fixtures reproduzíveis.
- [ ] Dashboard Android Kotlin consumindo a API.
- [x] Testes automatizados, lint e ambiente reprodutível.
- [x] Documentação de execução local.

**Critérios de saída:** subir backend e app localmente, visualizar dados sintéticos e reproduzir os testes em uma máquina limpa.

**Estado:** o app consome a API (testado na JVM), mas o dashboard não foi validado em aparelho (`MOB-06`).

## M3 — Integrações reais

**Objetivo:** conectar fontes reais autorizadas e transformar telemetria em contexto operacional.

- [ ] Adaptadores pfSense e UniFi somente leitura.
- [ ] Coleta periódica, histórico e retenção configurável.
- [ ] Regras de alerta com limiares, silenciamento e agrupamento.
- [ ] Trilha de auditoria das leituras e integrações.
- [ ] Matriz de compatibilidade e fixtures por versão.

**Critérios de saída:** laboratório monitorado por tempo prolongado, com alertas reproduzíveis e nenhuma credencial exposta.

**Estado:** leitura de pfSense e UniFi implementada, com primeiras leituras reais (`ADP-03`, `ADP-16`). Coleta periódica persistida, histórico e alertas não existem.

## M4 — Acesso remoto seguro

**Objetivo:** permitir acesso fora da rede local sem expor consoles administrativos.

- [ ] Threat model revisado e decisão de gateway/túnel.
- [ ] TLS, autenticação forte e autorização granular.
- [ ] Rate limits, timeout de sessão e registro de acesso.
- [ ] Gateway ou túnel com superfície mínima.
- [ ] Hardening do host e teste de abuso.

**Critérios de saída:** revisão independente, testes de abuso e documentação de resposta a incidentes.

## M5 — Operações supervisionadas

**Objetivo:** executar ações de recuperação com segurança, não automação irrestrita.

- [ ] Catálogo de ações permitidas (allowlist).
- [ ] Pré-condições, dry-run e confirmação humana.
- [ ] Limites, cooldown e janela de manutenção.
- [ ] Rollback, kill switch e auditoria completa.
- [ ] Simulações de falha em ambiente controlado.

**Critérios de saída:** uma ação completa executada com sucesso, uma falha simulada e rollback comprovado.

**Estado:** catálogo, confirmação, limites, dry-run, kill switch e auditoria testados com equipamentos falsos ([guia](docs/operations/ACOES.md)). Rollback e janela de manutenção não existem.

## M6 — Release 1.0

**Objetivo:** entregar uma versão instalável, documentada e sustentável.

- [ ] Licença e política de versões.
- [ ] Runbooks de instalação, upgrade, backup e restore.
- [ ] Checklist de release e notas.
- [ ] Tag, artefatos e GitHub Releases.
- [ ] Suporte e escopo explícitos.
- [ ] Retrospectiva e revisão de riscos.

**Critérios de saída:** versão tagueada, instalação do zero reproduzível, restore testado e suporte definido.

## Fora de escopo (por enquanto)

- Execução remota arbitrária ou shell em equipamentos.
- Bypass de autenticação ou “modo debug” em produção.
- Coleta de dados de redes sem autorização.
- Multi-tenant, faturamento e SLA enterprise no 1.0.
- App iOS e SSO empresarial no MVP.
- Promessas de disponibilidade, clientes ou métricas de impacto sem evidência.

## Como acompanhar

| Recurso | Uso |
|:--|:--|
| [Plano mestre](docs/PLAN.md) | Estratégia, caminho crítico, riscos e decisões. |
| [Backlog](docs/TODO.md) | Tarefas com ID, prioridade e dependências. |
| [Issues](https://github.com/DevFalconszz/netra/issues) | Discussão e execução de tarefas. |
| [Changelog](CHANGELOG.md) | O que já mudou. |
| [Projeto técnico](docs/PROJECT.md) | Arquitetura e decisões em aberto. |

> Ao concluir uma tarefa, atualize o [backlog](docs/TODO.md), registre a evidência e, se a mudança for visível, atualize o `CHANGELOG`.

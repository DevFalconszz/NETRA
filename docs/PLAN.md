> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Arquitetura](PROJECT.md) · [Backlog](TODO.md) · [Roadmap](../ROADMAP.md) · [Segurança](../SECURITY.md) · [Glossário](GLOSSARY.md)

# 🗺️ NETRA · Plano mestre de execução

Este documento explica **como sair do conceito e chegar a uma versão operável**, conectando visão, marcos, caminho crítico, riscos e decisões. A lista acionável fica em [TODO.md](TODO.md).

> [!IMPORTANT]
> O NETRA é um projeto experimental com esqueleto de Core, não um produto operacional. O plano é uma sequência proposta, sem compromisso de prazo; nenhuma fase está concluída sem evidência verificável.

## 1. Objetivo do plano

Levar o projeto de **fundação documental** a um produto **read-only, seguro e auto-hospedado**, com integrações reais autorizadas e, só depois, automação supervisionada. O plano existe para evitar três falhas comuns:

- construir telas antes de definir contratos e ameaças;
- prometer operação remota sem autenticação, auditoria e recuperação;
- tratar documentação como subproduto, e não como parte da entrega.

## 2. Princípios de execução

1. **Uma tarefa por PR.** Todo PR referencia um ID do [backlog](TODO.md).
2. **P0 antes de P1.** Nada de polimento antes do caminho crítico.
3. **Contrato antes do código.** Schema, erro e exemplo definidos antes da implementação.
4. **Teste antes de integração real.** Fixtures e mocks primeiro; equipamento autorizado depois.
5. **Segurança é gate.** Ameaça modelada e revisada antes de expor qualquer serviço.
6. **Dados sintéticos por padrão.** Nenhuma rede de terceiros em testes.
7. **Estado sempre honesto.** README, site e roadmap refletem o que existe de verdade.
8. **Reversibilidade.** Toda ação sensível precisa de dry-run, limite e rollback.

## 3. Marcos

| Marco | Nome | Objetivo | Critério de saída | Estimativa relativa |
|:--|:--|:--|:--|:--|
| **M0** | Fundação | Documentação, marca, site e publicação | Docs navegáveis, site no ar, metadados configurados | ✅ Concluído |
| **M1** | Definição | Requisitos, arquitetura, contratos v0 e threat model | Requisitos aprovados, ADRs, OpenAPI v0, ameaças mapeadas | 1–2 semanas |
| **M2** | MVP read-only | Core + mock + Android com dados sintéticos | Demo local reproduzível, CI verde, testes essenciais | 4–6 semanas |
| **M3** | Integrações reais | pfSense/UniFi read-only, Sentinel, histórico e alertas | Laboratório monitorado, alertas reproduzíveis, auditoria | 4–6 semanas |
| **M4** | Acesso remoto seguro | Gateway, TLS, autenticação, autorização e rate limit | Acesso remoto sem console exposto + revisão de segurança | 3–4 semanas |
| **M5** | Operações supervisionadas | Ações allowlist com aprovação, dry-run e rollback | Uma ação completa testada com falha e reversão | 6–8 semanas |
| **M6** | Release 1.0 | Licença, documentação, backup, upgrade e suporte | Versão tagueada, runbooks testados, suporte definido | Contínuo |

## 4. Caminho crítico

```text
M1  PROD-01 → PROD-02 → PROD-05
        └→ ARCH-01/02/03/04 → CON-01..04 → SEC-01

M2  CORE-01..10 → ADP-01/02 → MOB-01..09
        └→ QA-02/03/05 → REL docs

M3  ADP-03/04 → SENT-01..06 → CORE-09/10
        └→ QA-03/06 → OPS-01

M4  GATE-01..07 → SEC-04..08
        └→ QA-06 → OPS-04

M5  AUTO-01..08 → SEC-10
        └→ QA-10 → OPS-03/04

M6  REL-01..12 → OPS-01..09
```

**Regra de bloqueio:** um marco não começa se o critério de saída do anterior não estiver demonstrado. Exceção: spikes técnicos curtos, registrados como tarefa e limitados a um timebox.

## 5. Frentes de trabalho

A expansão modular solicitada está detalhada em [Evolução modular](architecture/MODULAR.md) e no grupo `MOD` do backlog. Os módulos são planejados; o catálogo interno não significa habilitação ou funcionamento. Autenticação, autorização e auditoria precedem a exposição de dados protegidos.

O [ADR 0007](adr/0007-master-client.md) fixa o modelo Core Master single-node + cliente Android. O planejamento acrescenta `SETUP-01..04` (primeira instalação protegida), `MOB-13..16` (vínculo seguro, perfis e sessão), `OPS-11..12` (instalação e serviço Linux/Windows) e `ARCH-13` (identidade de instalação). Isso não antecipa conclusão de autenticação, Windows ou licença. `REL-01` depende da escolha do mantenedor; avaliar MIT, Apache 2.0, GPLv3 e AGPLv3 não constitui aprovação.

| Frente | Responsabilidade | Arquivo de referência |
|:--|:--|:--|
| **DOC** | Governança, licença, guias e consistência | [TODO](TODO.md) · [README](README.md) |
| **PROD** | Personas, requisitos, escopo e métricas | [PROJECT](PROJECT.md) |
| **ARCH** | Arquitetura, ADRs, modelo de dados | [PROJECT](PROJECT.md) · [ADRs](adr/README.md) |
| **SEC** | Threat model, auth, privacidade, resposta | [SECURITY](../SECURITY.md) |
| **CON** | OpenAPI, schemas, fixtures e compatibilidade | [contracts](../contracts/README.md) |
| **CORE** | API, persistência, inventário e auditoria | [server](../server/README.md) |
| **SENT** | Coleta, normalização, histórico e alertas | [modules](../modules/README.md) |
| **ADP** | Adaptadores pfSense, UniFi e mocks | [modules](../modules/README.md) |
| **MOB** | App Android, offline, acessibilidade | [apps/mobile](../apps/mobile/README.md) |
| **GATE** | Acesso remoto seguro e hardening | [SECURITY](../SECURITY.md) |
| **INFRA** | CI/CD, containers, ambientes | [infrastructure](../infrastructure/README.md) |
| **QA** | Pirâmide de testes e evidências | [tests](../tests/README.md) |
| **WEB** | Landing page, docs e SEO | [PAGES](PAGES.md) |
| **OPS** | Instalação, upgrade, backup e suporte | [docs](README.md) |
| **AUTO** | Ações supervisionadas e rollback | [ROADMAP](../ROADMAP.md) |
| **REL** | Licença, releases e comunidade | [CHANGELOG](../CHANGELOG.md) |

## 6. Definição de pronto (global)

Uma tarefa só é marcada como concluída quando:

- [ ] O comportamento está implementado e revisado.
- [ ] Há teste automatizado ou evidência manual registrada.
- [ ] A documentação afetada foi atualizada.
- [ ] Nenhum segredo, IP real, MAC ou dado de cliente foi incluído.
- [ ] O impacto de segurança foi considerado.
- [ ] Logs/observabilidade necessários existem.
- [ ] Há plano de rollback quando a mudança é operacional.
- [ ] O `CHANGELOG` foi atualizado quando a mudança é visível ao usuário.

## 7. Riscos

| Risco | Prob. | Impacto | Mitigação |
|:--|:--|:--|:--|
| Exposição de console administrativo | Média | Alto | Gateway dedicado, sem exposição direta, revisão e pentest. |
| Vazamento de dados reais de rede | Média | Alto | Templates `DEFAULT`, secret scanning, repositório privado para dados reais. |
| Escopo crescer antes do MVP | Alta | Médio | MoSCoW, gate P0, marcos com critério de saída. |
| APIs de fornecedores mudarem | Média | Médio | Interface de adaptador, fixtures, feature flags. |
| App pesado em Android modesto | Média | Médio | Orçamento de RAM/bateria e testes em aparelho real. |
| Projeto mantido por uma pessoa | Alta | Médio | Tarefas pequenas, automação, documentação e releases frequentes. |
| Licença indefinida | Média | Médio | Decidir antes do primeiro release público. |
| Dependências vulneráveis | Média | Médio | Dependabot, SCA e revisão periódica. |
| Backup sem restore testado | Média | Alto | Ensaio de restore obrigatório antes do 1.0. |
| Fadiga de alertas | Média | Médio | Deduplicação, limiares, silenciamento e agrupamento. |

## 8. Decisões abertas

| Decisão | Opções | Prazo sugerido | Impacto |
|:--|:--|:--|:--|
| Autenticação | Sessão + cookie, JWT curto + refresh, OIDC | M1 | Define UX, revogação e complexidade. |
| Persistência | SQLite, PostgreSQL | M1 | Define deploy e migrações. |
| Gateway | WireGuard, reverse proxy + mTLS, túnel gerenciado | M4 | Muda o threat model e a operação. |
| Primeiros fornecedores | pfSense, UniFi, ambos | M3 | Define adaptadores e fixtures. |
| Licença | MIT, Apache-2.0, AGPL, proprietária | M6 | Define uso e contribuição. |
| Pacote Android | `dev.netra.app` ou similar | M2 | Impacta publicação e assinatura. |
| Notificações | E-mail, webhook, push | M3 | Impacta dependências externas. |
| Retenção de dados | 7/30/90 dias | M3 | Impacta banco e privacidade. |
| Android mínimo | API 23, 26 ou 29 | M2 | Impacta alcance e APIs disponíveis. |
| Telemetria de uso | Nenhuma, opt-in, opt-out | M6 | Impacta privacidade e métricas. |

## 9. Cadência e governança

- **Semanal:** revisar “Agora” no [TODO](TODO.md), destravar dependências e atualizar status.
- **Por marco:** demonstrar o critério de saída, registrar decisões e atualizar o roadmap.
- **Por decisão relevante:** criar ADR em [docs/adr](adr/README.md).
- **Por release:** atualizar `CHANGELOG`, notas e checklist.
- **Mensal:** revisar riscos, dependências e dívida técnica.

## 10. Como atualizar este plano

1. Mudou o escopo? Atualize [PROJECT.md](PROJECT.md) e [TODO.md](TODO.md).
2. Mudou a sequência? Atualize o caminho crítico e os marcos.
3. Mudou uma decisão? Crie/substitua um ADR.
4. Mudou o estado real? Atualize README, site e `CHANGELOG`.

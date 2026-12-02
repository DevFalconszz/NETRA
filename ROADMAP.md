> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA — Roadmap proposto

O roadmap diferencia **intenção** de **entrega verificável**. Uma fase só é marcada como concluída quando seus critérios de saída podem ser demonstrados.

| Fase | Foco | Estado |
|:--|:--|:--|
| **0 — Fundação** | Documentação, marca, modelos e site | ✅ Concluída |
| **1 — Protótipo read-only** | FastAPI, contratos e Android com dados sintéticos | ⏳ Próxima |
| **2 — Observabilidade** | Integrações autorizadas, histórico e alertas | Planejada |
| **3 — Acesso remoto seguro** | Gateway, TLS, autenticação e autorização | Planejada |
| **4 — Operações supervisionadas** | Ações aprovadas com limites e rollback | Futura |

## Fase 0 — Fundação documental

**Objetivo:** criar uma base coerente para que o projeto possa ser entendido, criticado e evoluído sem ambiguidade.

- [x] README, visão de arquitetura e diretrizes para agentes.
- [x] Modelo genérico de topologia, inventário e diagnóstico por instalação.
- [x] Identidade visual e landing page estática.
- [x] Publicação contínua no GitHub Pages.
- [x] Metadados do repositório (descrição, homepage e topics).
- [ ] Definir licença.
- [ ] Registrar ADRs (decisões de arquitetura).
- [ ] Configurar CI de qualidade (lint, testes, links).

**Critérios de saída:** documentação navegável, site no ar, decisões registradas e licença explícita.

## Fase 1 — Protótipo somente leitura

**Objetivo:** provar o fluxo ponta a ponta com dados simulados, sem tocar em equipamentos reais.

- [ ] Serviço FastAPI com health check e OpenAPI.
- [ ] Contratos versionados para inventário, dispositivos e eventos.
- [ ] Mock de equipamentos, métricas e alertas.
- [ ] Dashboard Android Kotlin consumindo a API.
- [ ] Testes automatizados, lint e ambiente reprodutível.
- [ ] Documentação de execução local.

**Critérios de saída:** subir o backend e o app localmente, visualizar dados sintéticos e reproduzir os testes em uma máquina limpa.

## Fase 2 — Observabilidade

**Objetivo:** conectar fontes reais autorizadas e transformar telemetria em contexto operacional.

- [ ] Adaptadores pfSense e UniFi com testes baseados em fixtures.
- [ ] Coleta periódica, histórico e retenção configurável.
- [ ] Alertas com limiares, silenciamento e agrupamento.
- [ ] Trilha de auditoria das leituras e integrações.

**Critérios de saída:** ambiente de laboratório monitorado por tempo prolongado, com alertas reproduzíveis e nenhuma credencial exposta.

## Fase 3 — Acesso remoto seguro

**Objetivo:** permitir acesso fora da rede local sem expor consoles administrativos.

- [ ] Threat model e revisão de segurança.
- [ ] TLS, autenticação forte e autorização granular.
- [ ] Rate limits, timeout de sessão e registro de acesso.
- [ ] Gateway ou túnel com superfície mínima.

**Critérios de saída:** revisão independente, testes de abuso e documentação de resposta a incidentes.

## Fase 4 — Operações supervisionadas

**Objetivo:** executar ações de recuperação com segurança, não automação irrestrita.

- [ ] Fluxos com pré-condições e confirmação humana.
- [ ] Limites, cooldown e janela de manutenção.
- [ ] Rollback e procedimentos de recuperação.
- [ ] Auditoria completa e notificações.

**Critérios de saída:** simulações de falha, rollback comprovado e aprovação explícita em ambiente controlado.

## Fora de escopo (por enquanto)

- Execução remota arbitrária ou shell em equipamentos.
- Bypass de autenticação ou “modo debug” em produção.
- Coleta de dados de redes sem autorização.
- Promessas de disponibilidade, clientes ou métricas de impacto sem evidência.

## Como acompanhar

- [Issues](https://github.com/DevFalconszz/netra/issues) — tarefas e discussões.
- [Changelog](CHANGELOG.md) — o que já mudou.
- [Projeto técnico](docs/PROJECT.md) — arquitetura e decisões em aberto.

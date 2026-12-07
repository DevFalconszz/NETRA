> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Personas](PERSONAS.md) · [Requisitos](REQUIREMENTS.md) · [Glossário](../GLOSSARY.md)

# 🎯 NETRA · Escopo e non-goals

Este documento fecha a fronteira do MVP. Tudo que não está explicitamente **dentro** é **fora** até uma decisão registrada.

> [!IMPORTANT]
> O MVP é **single-tenant**, **somente leitura** e opera com **dados sintéticos**. Qualquer item fora desta fronteira exige revisão de escopo e, quando relevante, um ADR.

## Declaração de escopo

O NETRA MVP entrega uma demonstração local reproduzível em que um aplicativo Android consulta um Core FastAPI com inventário, métricas e incidentes **fictícios**, sem tocar em equipamentos reais.

**Pergunta que o MVP responde:** “consigo enxergar o estado de uma rede simulada em um só lugar, com segurança e sem depender de dados reais?”

## Dentro do MVP

| Área | Incluído |
|:--|:--|
| **Core** | FastAPI, health check, OpenAPI, configuração por ambiente, logs estruturados. |
| **Dados** | SQLite, migrações, seed determinístico e fixtures sintéticas. |
| **Inventário** | Lista e detalhe de ativos, interfaces, VLANs e serviços fictícios. |
| **Telemetria** | Métricas atuais e histórico curto, normalizados por um modelo canônico. |
| **Incidentes** | Lista, detalhe, severidade e estado. |
| **Autenticação** | Login de operador, sessão/token e autorização básica por papel. |
| **Auditoria** | Registro de leituras sensíveis, sem PII e sem segredo. |
| **Mobile** | App Android Kotlin com dashboard, ativos, incidentes e estados de erro/offline. |
| **Qualidade** | Testes unitários, integração com mock, contract tests e execução local documentada. |
| **Documentação** | Guia de execução, contratos e limites explícitos. |

## Fora do MVP

| Item | Motivo | Marco provável |
|:--|:--|:--|
| Escrita em equipamentos | Risco operacional e de segurança. | M5, supervisionado |
| Shell ou execução arbitrária | Fora do produto por princípio. | Nunca |
| pfSense/UniFi reais | Exige laboratório, credenciais e validação. | M3 |
| Alertas por e-mail/webhook/push | Dependência externa e política de notificação. | M3 |
| Acesso remoto pela internet | Exige gateway, TLS, authz e revisão. | M4 |
| Multi-tenant / multi-cliente | Muda modelo de dados, authz e operação. | Pós-1.0 |
| SSO empresarial | Complexidade desproporcional ao MVP. | Pós-1.0 |
| App iOS | Foco em Android leve. | Pós-1.0 |
| Faturamento e SLA enterprise | Modelo de negócio indefinido. | Pós-1.0 |
| Coleta de rede real de terceiros | Sem autorização explícita. | Nunca |
| Relatórios executivos em PDF | Não é caminho crítico. | Pós-MVP |
| Alta disponibilidade / cluster | Single-node é suficiente para validar. | Pós-1.0 |

## Non-goals permanentes

Estes itens não são “ainda não”; são **decisões de produto**:

- Substituir firewall, switch ou controlador do fornecedor.
- Ser uma ferramenta de invasão, varredura não autorizada ou bypass.
- Executar comandos arbitrários em nome do usuário.
- Prometer disponibilidade ou resultado sem evidência.
- Coletar dados de redes sem administração autorizada.
- Vender “automação total” sem aprovação humana.

## MoSCoW do MVP

| Prioridade | Itens |
|:--|:--|
| **Must** | Core com health/OpenAPI; dados sintéticos; inventário; métricas atuais; incidentes; dashboard Android; auth básica; testes essenciais; execução local documentada. |
| **Should** | Histórico curto de métricas; auditoria de leitura; estados offline/erro; autorização por papel; contract tests. |
| **Could** | Busca/filtro avançado; exportação CSV; tema escuro/claro; notificações locais. |
| **Won't (MVP)** | Escrita em equipamentos; acesso remoto; multi-tenant; iOS; SSO; SLA. |

## Premissas

1. Existe uma pessoa capaz de operar a instalação localmente.
2. O Android de teste tem API 26 ou superior.
3. O ambiente de desenvolvimento é Linux, macOS ou Windows com Docker ou Python.
4. Não há necessidade de dados reais para provar o fluxo.
5. A licença será definida antes do primeiro release público.

## Restrições

| Restrição | Efeito |
|:--|:--|
| Projeto mantido por equipe pequena | Tarefas pequenas, automação e escopo curto. |
| Dados sensíveis | Nada real no repositório público. |
| Segurança | Nenhum console exposto; auth desde o primeiro endpoint sensível. |
| Mobile modesto | Orçamento de RAM, bateria e tamanho do APK. |
| Documentação em português | Consistência de tom e termos no [glossário](../GLOSSARY.md). |

## Critérios de saída do MVP

- [ ] Backend e app sobem localmente seguindo apenas a documentação.
- [ ] Dashboard, ativos e incidentes exibem dados sintéticos de ponta a ponta.
- [ ] Testes essenciais passam em máquina limpa.
- [ ] Nenhuma credencial real, IP público real ou dado de cliente no repositório.
- [ ] Limites e non-goals estão visíveis no README e no app/documentação.
- [ ] CI valida lint, testes e contratos.

## Como mudar o escopo

1. Abra uma issue descrevendo o item e o problema que ele resolve.
2. Classifique: correção de MVP, próximo marco ou non-goal.
3. Se afetar arquitetura, segurança ou dados, registre um ADR.
4. Atualize este documento, o [backlog](../TODO.md) e o [plano](../PLAN.md).
5. Só então implemente.

> Regra prática: se o item não ajuda a responder à pergunta do MVP, ele não entra no MVP.

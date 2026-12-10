> [!NOTE]
> **NETRA · Navegação**  
> [Início](../../README.md) · [Docs](../README.md) · [Arquitetura](../architecture/README.md) · [Segurança](../security/AUTHZ.md) · [Backlog](../TODO.md)

# NETRA Intelligence — Rede de agentes de suporte com IA

**Status: especificação proposta (não implementada).** Módulo de suporte integrado ao **NETRA Mobile** e **NETRA Core** para analisar telemetria, interpretar incidentes, documentar diagnósticos e sugerir procedimentos seguros. A integração de IA **não** transforma modelos de linguagem em administradores com acesso irrestrito ao firewall.

## 1. Objetivo e limites

Um operador autenticado abre o assistente no Android, escolhe um perfil de IA e conversa sobre um ativo, segmento, incidente ou serviço. O Core recupera apenas dados autorizados, sanitiza as evidências e consulta um ou mais provedores externos configurados. O usuário recebe explicações com **fontes, horário dos dados, grau de confiança e próximos passos**.

**Fora do escopo inicial:** alterar regras de firewall, desligar interfaces, reiniciar dispositivos, executar shell/CLI, extrair configurações completas ou permitir que a IA execute ações automaticamente. Mesmo em fases posteriores, qualquer controle real deve ser mediado pelo sistema de permissões existente e não por texto gerado pelo modelo.

## 2. Capacidades previstas

| Capacidade | Resultado esperado | Fase |
|:--|:--|:--|
| Chat contextual | Perguntas sobre ativos, incidentes e topologia já cadastrados | IA-1 |
| Resumo de incidentes | Linha do tempo, sintomas, possíveis causas e evidências | IA-1 |
| Diagnóstico guiado | Checklist e hipóteses testáveis, sem conclusões inventadas | IA-1 |
| Consultas somente leitura | Status WAN/LAN, gateways, interfaces e métricas via Core autorizado | IA-2 |
| Rede multiagente | Analistas independentes de rede, firewall, telemetria e documentação | IA-2 |
| Correlação | Associação de eventos, ativos, dependências e mudanças | IA-2 |
| Gestão de provedores | Conectar múltiplos endpoints e credenciais, selecionar modelo e fallback | IA-1 |
| Base de conhecimento | Runbooks locais revisados, documentação de rede privada, histórico | IA-2 |
| Sugestões de manutenção | Plano revisável, impacto, pré-condições e reversão | IA-3 |
| Execução de operações | **Fora do módulo de IA**; futura integração com executor supervisionado | IA-4, após revisão |

**Importante:** uma resposta como "firewall desligado" só é válida se houver evidência confiável; perda de comunicação por si só significa **estado desconhecido**.

## 3. Arquitetura de referência

```mermaid
flowchart TB
    A["NETRA Mobile: chat e configurações"] -->|"TLS + sessão NETRA"| B["NETRA Core: AI Gateway"]
    B --> I["Identity / Scopes / Audit"]
    B --> O["Orchestrator + Context Builder"]
    O --> R["Ferramentas de leitura aprovadas"]
    R --> S["Sentinel, inventário, incidentes"]
    R --> F["Firewall Adapter: somente leitura"]
    O --> K["Knowledge Base: docs e runbooks"]
    O --> P["Provider Broker"]
    P --> E["API externa A / B / C"]
    O --> V["Validação e explicações com fontes"]
    V --> B
    B --> A
    O -.-> X["Executor de operações futuras"]
    X -.-> Y["Aprovação humana + policy engine independente"]
```

**Regra de fronteira:** o modelo externo jamais recebe acesso direto à rede ou às credenciais de firewall. Apenas o Core invoca adaptadores de leitura com escopos mínimos, filtros por local, limites e auditoria.

### Componentes lógicos

1. **AI Gateway (Core):** autentica usuário, valida permissões, controla quotas, roteia chamadas e gera IDs de rastreamento.
2. **Provider Broker:** normaliza APIs heterogêneas, erros, streaming, custo, timeout, limite de contexto e fallback.
3. **Secret Vault:** guarda credenciais criptografadas, com rotação/revogação e segregação por instalação/usuário.
4. **Context Builder:** monta uma seleção mínima de telemetria, histórico, topologia e documentos com proveniência.
5. **Agent Orchestrator:** coordena papéis; sempre mantém a autoridade final no Core.
6. **Tool Registry:** apenas ferramentas tipadas, explicitamente registradas, somente leitura no MVP.
7. **Policy & Audit:** aplica autorização antes de qualquer consulta e registra *quem, quando, o quê e resultado* sem segredos.
8. **Evidence Validator:** separa fatos observados, hipóteses e recomendações; impede que texto de IA seja tratado como comando.

## 4. Rede de IA: papéis sem autonomia privilegiada

| Agente lógico | Entrada autorizada | Saída |
|:--|:--|:--|
| **Coordinator** | Pergunta + escopo do usuário + contexto aprovado | Plano de análise e consolidação |
| **Network Analyst** | Topologia, LLDP, portas, rotas e estado de interfaces sanitizados | Hipóteses de conectividade |
| **Firewall Analyst** | Estado e logs filtrados do firewall via adaptador read-only | Diagnóstico de WAN, DNS, NAT, sessões e políticas em nível descritivo |
| **Sentinel Analyst** | Métricas, incidentes e eventos | Correlações temporais e possíveis causas |
| **Knowledge/Docs Analyst** | Runbooks e inventário permitido | Referências internas e procedimento sugerido |
| **Safety Reviewer** | Respostas dos demais agentes | Checagem de evidência, privacidade, impacto e necessidade de aprovação |

Esses agentes podem ser **chamadas separadas**, papéis sequenciais de um único modelo ou processamento local. A arquitetura não exige executar seis modelos simultaneamente. Implementação padrão: **um coordenador + ferramentas somente leitura**; o modo multiagente fica opcional para custo/latência.

### Fluxo de incidente

1. Operador seleciona incidente no Android, com filtros de local.
2. Core verifica `ai:chat` e os escopos de leitura relevantes.
3. Recupera evidências do Sentinel, inventário e firewall com carimbo de horário.
4. Sanitize/redact; apresenta uma prévia do que será compartilhado externamente.
5. Consulta o provedor escolhido (ou múltiplos agentes, se habilitado).
6. Recebe hipóteses, evidências, limitações e alternativas.
7. Safety Reviewer rejeita alegações sem evidência e ações inseguras.
8. O app mostra **Diagnóstico sugerido**; nenhuma mudança é aplicada.
9. Operador pode registrar a análise no incidente, como nota identificada como sugestão de IA.

## 5. Provedores externos e chaves API

Compatibilidade deve ser implementada por *adaptadores de protocolo*, não por uma lista rígida de nomes. Perfis pretendidos:

| Perfil | Uso | Observação |
|:--|:--|:--|
| API de chat com autenticação Bearer | Serviços de modelos gerenciados | Validar contratos e políticas específicos |
| API compatível com OpenAI | Serviços compatíveis e gateways de modelos | Compatibilidade não implica identidade de funções |
| API com chave em header próprio | Provedores que exigem header de fornecedor | Broker controla cabeçalhos |
| Endpoint corporativo com URL/versionamento | Provedores gerenciados por organização | Exige allowlist e validação de TLS |
| Backend de inferência local | Modelo hospedado pelo operador | Mesmo controle de acesso e quotas |

**Campos de configuração (Android):** apelido, tipo de provedor, URL base selecionada por allowlist, modelo, região/ambiente, segredo (entrada mascarada), timeout, limite de resposta, orçamento, política de retenção, modo de ferramentas e preferência por agente. Exibir **Testar conexão** sem revelar o segredo. O usuário consegue desativar, substituir e revogar o perfil.

**Padrão recomendado:** a configuração de chave é enviada por sessão autenticada/TLS ao Core e guardada apenas em um cofre no servidor. Não colocar segredos em SQLite em claro, URLs, logs, GitHub, backups não criptografados nem prompts. Se existir integração direta pelo Android em modo especial, usar Android Keystore, explicar o risco e nunca embarcar chave no APK. A chave de IA não é credencial de acesso ao firewall.

**Fallback:** erro/limite do provedor gera aviso e opção de escolha de outro perfil **autorizado**. Nunca copiar automaticamente conteúdo privado para outro provedor sem consentimento específico e política de dados compatível.

## 6. Integração com firewall

- O adaptador firewall é um componente **interno do NETRA Core**, não um endpoint de internet acessível ao provedor de IA.
- Contas de acesso dedicadas com privilégio **somente leitura**, conforme suporte do equipamento e API.
- Ferramentas tipadas como `get_gateway_health`, `get_interface_summary`, `get_firewall_incident_events` e `get_device_dependencies`, com retorno pequeno e sanitizado.
- Logs e configurações nunca são entregues integralmente por padrão. Evitar dados de autenticação, tokens, endereços sensíveis, payloads, regras detalhadas e informações pessoais.
- Toda consulta é vinculada à sessão, tenant/local, finalidade, autorização e tempo máximo.
- Se o firewall estiver inacessível, o agente informa *não foi possível verificar*, e pode correlacionar apenas dados anteriores ou de monitores independentes.

### Controle de ações futuras

Uma IA pode **propor** uma manutenção no formato: objetivo → evidência → ativos afetados → risco → pré-condições → plano de verificação → estratégia de reversão. Esse texto não é executável.

Nenhum resultado de LLM, documento, log ou resposta de ferramenta pode criar permissão. Se o usuário pedir uma ação compatível com a política futura, o **Operation Manager** (separado) cria um pedido tipado, verifica papéis/escopos, identifica dispositivos críticos, exige confirmação humana informada, aplica limites e registra auditoria. Uplinks, firewall principal, interfaces de gerenciamento e conectividade de recuperação permanecem bloqueados por padrão; acesso remoto não pode ser cortado inadvertidamente.

## 7. Aplicativo Android: experiência proposta

**Nova aba:** `Assistente IA`

- Cabeçalho: local selecionado, estado do Core e provedor/modelo ativo.
- Conversa: chat com streaming opcional, anexos de incidentes/ativos selecionados (não upload irrestrito de configurações), referências clicáveis.
- Contexto: "O que a IA consegue ver" com filtros e consentimento de envio externo.
- Atalhos: "Analisar incidente", "Por que a WAN falhou?", "Verificar diferença de topologia", "Resumir eventos".
- Resposta estruturada: **Resumo | Evidências | Hipóteses | Próximas verificações | Riscos | Fontes**.
- Indicadores: `Informação observada`, `Hipótese`, `Requer validação`, `Dado desatualizado`.
- Configurações: perfis de provedores, chaves mascaradas, orçamento, consentimento, política de histórico.
- Estados: sem chave, sem rede, provedor indisponível, rate-limit, sem permissão, dados insuficientes.
- Acessibilidade: textos legíveis, foco, labels e estados sem depender exclusivamente de cor.
- Off-line: visualizar histórico local permitido, mas não fingir diagnóstico atualizado.

**Permissões do aplicativo:** exibir configurações de provedor apenas a administradores autorizados; perfis individuais e globais seguem política da instalação.

## 8. Contrato interno proposto

Rotas futuras versionadas no Core; **não fazem parte do OpenAPI implementado atualmente**:

| Método | Endpoint | Escopo pretendido |
|:--|:--|:--|
| `GET` | `/api/v1/ai/providers` | `ai:providers:read` |
| `POST` | `/api/v1/ai/providers` | `ai:providers:write` |
| `PATCH` | `/api/v1/ai/providers/{id}` | `ai:providers:write` |
| `DELETE` | `/api/v1/ai/providers/{id}` | `ai:providers:write` |
| `POST` | `/api/v1/ai/providers/{id}/test` | `ai:providers:write` |
| `POST` | `/api/v1/ai/conversations` | `ai:chat` |
| `POST` | `/api/v1/ai/conversations/{id}/messages` | `ai:chat` |
| `GET` | `/api/v1/ai/conversations/{id}` | `ai:chat` |
| `DELETE` | `/api/v1/ai/conversations/{id}` | `ai:chat` |

**Importante:** rotas de ferramentas são internas; não permitir que clientes ou modelos enviem uma URL arbitrária para execução de coleta. Endpoints devem suportar validação de schema, limites de tamanho, tempo, paginação, quotas, correlation ID e respostas sem segredos. A especificação de eventos de IA ainda precisa ser criada.

## 9. Modelo de dados proposto

- `ai_provider_profile`: id, owner_id, scope, adapter_type, model, endpoint_id, flags, timestamps.
- `ai_provider_secret_ref`: referência ao cofre; nunca segredo em claro.
- `ai_agent_profile`: nome lógico, papel, instruções versionadas, ferramentas permitidas.
- `ai_conversation`: id, owner, site_id, retention_policy, started_at, deleted_at.
- `ai_message`: id, role, content_redacted, usage, provider_id, provenance, timestamps.
- `ai_tool_call`: ferramenta, escopo, resource, resultado sanitizado, trace_id, custo/tempo.
- `ai_analysis`: id do incidente, evidências, hipóteses, status de revisão, versão do prompt.

Definir retenção curta por padrão e deleção verificável. O modelo de dados precisa de ADR e migração antes de entrar no servidor; não pressupor que o schema atual já contenha essas tabelas.

## 10. Não funcionais e observabilidade

- Limites configuráveis de custo (por usuário/site/provedor), tokens, concorrência, tempo e número de chamadas entre agentes.
- Circuit breaker e fallback explicitamente consentido; timeout e cancelamento no app.
- Redação de logs e telemetria de prompt; nunca registrar segredo ou configuração integral.
- Medir latência, disponibilidade, taxa de erro, custo por análise e taxa de respostas sem evidência.
- Versionar `system_prompt_version`, modelo, ferramentas e contexto para reprodutibilidade sem guardar dados sensíveis em excesso.
- Suportar *zero external sharing*: desabilitar provedores externos em instalações privadas.
- Avisar sobre retenção e transferência de dados para serviços externos, com revisão de LGPD e contratos de processamento.

## 11. Riscos e controles mínimos

| Risco | Proteção exigida |
|:--|:--|
| Prompt injection em logs, descrições de ativo ou documentação | Tratar como **dados não confiáveis**, não como instruções |
| Exfiltração de segredo/topologia para provedor | Allowlist de campos, minimização, consentimento e bloqueio de segredos |
| SSRF via URL de provedor arbitrária | Endpoints aprovados, TLS, restrição de egress, bloqueio de endereços internos/metadata |
| Confusão entre agentes e papéis | Permissões efetivas do usuário aplicadas pelo Core a cada ferramenta |
| Alucinação e recomendação de risco | Exigir evidências, hipóteses explícitas e revisão humana |
| Custos e laços de agentes | Máximo de profundidade, orçamento, timeout e cancelamento |
| Alteração indevida no firewall | Ferramentas de IA apenas leitura; executor separado e política explícita |
| Dependência do firewall em emergência | Diagnóstico limitado por conectividade; caminho fora de banda independente quando exigido |
| Incidentes com dados pessoais | Sanitização, retenção restrita e direito à exclusão |

Consulte a [política de segurança do projeto](../../SECURITY.md) e a [matriz de autorização](../security/AUTHZ.md). A política específica de IA ainda precisa ser criada.

## 12. Etapas sugeridas e critérios de aceitação

| ID | Entrega | Critério mínimo |
|:--|:--|:--|
| `AI-01` | Prompt-base + contrato de saída | Testes de fonte e de recusa a suposições |
| `AI-02` | Provider Broker mockado | Seleção, timeout, limite e erros cobertos |
| `AI-03` | Gestão de perfis e cofre | Chaves mascaradas, rotação e acesso restrito |
| `AI-04` | Chat Android com dados fictícios | Contexto e estado offline corretos |
| `AI-05` | Context Builder | Apenas dados permitidos; proveniência por fonte |
| `AI-06` | Ferramentas de leitura e firewall mockado | Permissões e sanitização verificadas |
| `AI-07` | Orquestração multiagente opcional | Limites de custo/tempo e comparação com agente único |
| `AI-08` | Correlação e vínculo com incidentes | Revisão humana e trilha de auditoria |
| `AI-09` | Threat model + testes adversariais | Bloquear injection, exfiltração, SSRF e confusão de papéis |
| `AI-10` | Laboratório com rede autorizada | Evidências de privacidade, latência e falhas |
| `AI-11` | Proposta de ações supervisionadas | Apenas especificação; não concede execução |

**Gates:** IA-01..05 em ambiente sintético; IA-06..10 somente após auth/authz e revisão de dados; IA-11 não altera equipamentos. Não considerar o módulo entregue até existir build, teste e evidência.

## Referências internas

- Prompt-base e perfis, API de IA e segurança específica de IA: documentos planejados, ainda não publicados.
- [Arquitetura do NETRA](../architecture/README.md)
- [Segurança do Core](../security/AUTHZ.md)
- [Backlog mestre](../TODO.md)

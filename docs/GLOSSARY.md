> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Plano mestre](PLAN.md) · [Backlog](TODO.md) · [Arquitetura](PROJECT.md) · [Roadmap](../ROADMAP.md) · [Segurança](../SECURITY.md)

# 📖 NETRA · Glossário

**Core Master:** servidor principal auto-hospedado de uma instalação, previsto para Linux ou Windows. **Master–Client:** arquitetura em que o Core processa e gerencia infraestrutura autorizada e o Android atua como cliente; não implica um produto já operacional. **First-Time Setup:** assistente local planejado para provisionamento inicial seguro e único do administrador.

Termos usados no projeto, na documentação e no backlog. As definições são **contextuais**: descrevem como o NETRA emprega cada palavra, não necessariamente a definição mais ampla da indústria.

> [!TIP]
> Use `Ctrl+F` / `⌘+F` para localizar um termo. As siglas também aparecem na seção [Siglas](#siglas).

## Como ler os estados

| Estado | Significado |
|:--|:--|
| **Planejado** | Existe no escopo e no backlog, mas ainda não há código executável. |
| **Implementado** | O comportamento existe no repositório, mas pode não estar validado em ambiente real. |
| **Validado** | Há evidência reproduzível: teste, execução documentada ou demonstração. |
| **Fora de escopo** | Deliberadamente excluído do MVP ou da versão atual. |

---

## Produto e método

| Termo | Definição no NETRA |
|:--|:--|
| **MVP** | Primeira entrega útil: núcleo somente leitura, dados sintéticos e app Android consumindo a API. Não inclui automação. |
| **Read-only** | Modo em que o NETRA apenas lê inventário e telemetria; nenhuma configuração é alterada no equipamento. |
| **Persona** | Perfil de usuário que orienta requisitos, fluxos e prioridades (ex.: administrador de rede de PME). |
| **Job-to-be-done (JTBD)** | Tarefa que o usuário quer concluir; usada para justificar funcionalidades. |
| **Requisito funcional** | O que o sistema deve fazer, com critério de aceitação verificável. |
| **Requisito não funcional** | Restrição de qualidade: latência, RAM, bateria, segurança, acessibilidade. |
| **Non-goal** | O que o projeto decide **não** fazer na fase atual, para evitar expansão de escopo. |
| **MoSCoW** | Priorização em Must / Should / Could / Won't. |
| **Critério de aceitação** | Condição objetiva que precisa ser verdadeira para a tarefa ser aceita. |
| **Definição de pronto (DoD)** | Checklist global que toda tarefa precisa cumprir antes de ser marcada como concluída. |
| **Backlog** | Lista executável de tarefas com ID, prioridade, dependências e critério de pronto. |
| **Marco (milestone)** | Agrupamento de entregas com um critério de saída demonstrável (M0–M6). |
| **Caminho crítico** | Sequência de tarefas que determina o prazo e o avanço do projeto. |
| **ADR** | Architecture Decision Record: registro curto de uma decisão, contexto e consequências. |
| **Spike** | Investigação curta e com prazo fixo para reduzir incerteza técnica. |
| **Runbook** | Procedimento operacional passo a passo para instalar, atualizar, recuperar ou responder a incidentes. |
| **Playbook** | Conjunto de runbooks e respostas para um tipo de operação ou incidente. |
| **Roadmap** | Visão de fases e entregas; não é compromisso de data. |
| **CHANGELOG** | Histórico legível de mudanças visíveis ao usuário. |
| **SemVer** | Versionamento `MAJOR.MINOR.PATCH`; no projeto ainda é usado de forma flexível. |
| **Staging** | Ambiente de validação que imita produção antes do release. |
| **Release candidate (RC)** | Versão candidata a release, congelada para validação final. |
| **Golden path** | Fluxo principal que precisa funcionar de ponta a ponta antes de casos de borda. |
| **Fixture** | Conjunto de dados ou respostas simuladas usado em testes. |

## Arquitetura e engenharia

| Termo | Definição no NETRA |
|:--|:--|
| **Core** | Serviço central em Python/FastAPI: API, inventário, autenticação e auditoria. |
| **Gateway** | Ponto único de entrada seguro entre o app remoto e o Core; não expõe consoles administrativos. |
| **`netra` (terminal)** | Comando principal do NETRA: menu ASCII colorido e comandos categorizados; o painel web é opcional ([ADR 0011](adr/0011-terminal-primeiro.md)). |
| **Integração (`IntegrationSpec`)** | Registro de um sistema no Core (cliente somente leitura, adaptador, resumo e relatório); pfSense e UniFi usam o mesmo mecanismo que um terceiro usaria ([guia](development/ADAPTERS.md), [ADR 0012](adr/0012-registro-de-integracoes.md)). |
| **Adapter (adaptador)** | Módulo que traduz a API de um fornecedor (pfSense, UniFi) para o modelo canônico do NETRA. |
| **Conta local somente leitura** | Administrador do UniFi criado só no controlador (sem vínculo com a conta Ubiquiti e, por isso, sem 2FA) com o papel Somente leitura; o NETRA o usa quando não há chave de API ([INTEGRACOES](operations/INTEGRACOES.md)). |
| **Modelo canônico** | Estrutura única de dados usada internamente, independente do fornecedor. |
| **Sentinel** | Componente de coleta, normalização, histórico e alertas de telemetria. |
| **OpenAPI** | Especificação legível por máquina dos endpoints, schemas e erros da API. |
| **Contract test** | Teste que verifica se implementação e contrato (schema/OpenAPI) continuam compatíveis. |
| **Breaking change** | Mudança que quebra clientes existentes; exige versão maior ou período de compatibilidade. |
| **Idempotência** | Propriedade de repetir uma operação sem alterar o resultado além da primeira execução. |
| **Dry-run** | Simulação que mostra o efeito de uma ação sem executá-la. |
| **Rollback** | Reversão controlada de uma mudança ou ação. |
| **Kill switch** | Interruptor que interrompe imediatamente uma automação. |
| **Feature flag** | Chave que liga ou desliga um comportamento sem novo deploy. |
| **Monorepo** | Repositório único com app, backend, contratos, infra e documentação. |
| **Container** | Unidade isolada de execução empacotada com suas dependências (ex.: Docker). |
| **Migração** | Alteração versionada do schema do banco de dados. |
| **Seed** | Comando que popula o banco com dados sintéticos reproduzíveis. |
| **Health check** | Endpoint que informa se o serviço está vivo e pronto para receber tráfego. |
| **Liveness / readiness** | `liveness` indica processo vivo; `readiness` indica que pode receber requisições. |
| **Observabilidade** | Capacidade de entender o estado interno por logs, métricas e traces. |
| **Telemetria** | Dados coletados automaticamente sobre o estado e o desempenho da infraestrutura. |
| **Trace ID** | Identificador que correlaciona uma requisição entre componentes e logs. |
| **Idempotency key** | Chave que permite repetir uma requisição sem duplicar o efeito. |
| **Rate limit** | Limite de requisições por janela de tempo, por IP, usuário ou token. |
| **P95 / P99** | Percentis de latência: 95% ou 99% das requisições ficam abaixo do valor medido. |
| **SLO** | Service Level Objective: meta interna de qualidade (ex.: disponibilidade de 99%). |
| **SLA** | Service Level Agreement: compromisso formal com o usuário; o NETRA 1.0 não promete SLA enterprise. |

## Redes

| Termo | Definição no NETRA |
|:--|:--|
| **WAN** | Rede externa, normalmente a conexão com o provedor de internet. |
| **LAN** | Rede local sob administração do operador. |
| **VLAN** | Segmentação lógica da LAN para separar tráfego e políticas. |
| **Subnet / CIDR** | Faixa de endereços IP representada por prefixo, como `192.168.10.0/24`. |
| **Gateway padrão** | Endereço que encaminha o tráfego para fora da sub-rede local. |
| **Firewall** | Dispositivo ou software que filtra tráfego conforme regras. |
| **Router** | Equipamento que encaminha pacotes entre redes. |
| **Switch** | Equipamento que conecta dispositivos na mesma rede e gerencia portas/VLANs. |
| **Access point (AP)** | Ponto de acesso Wi-Fi conectado à rede cabeada. |
| **Controlador** | Serviço que gerencia vários APs ou switches (ex.: UniFi Controller). |
| **DHCP** | Protocolo que entrega endereço IP, gateway e DNS automaticamente. |
| **DNS** | Sistema que traduz nomes em endereços IP. |
| **NAT** | Tradução de endereços entre redes, comum na saída para a internet. |
| **Porta** | Identificador numérico de um serviço em um host (ex.: 443 para HTTPS). |
| **Throughput** | Vazão efetiva de dados em uma conexão. |
| **Latência** | Tempo de ida e volta de um pacote entre dois pontos. |
| **Jitter** | Variação da latência ao longo do tempo. |
| **Perda de pacotes** | Percentual de pacotes que não chegam ao destino. |
| **Topologia** | Mapa físico e lógico de como os equipamentos se conectam. |
| **Inventário** | Lista estruturada de ativos, interfaces, endereços e responsáveis. |
| **Ativo (asset)** | Qualquer equipamento, serviço ou recurso documentado no inventário. |
| **Uplink** | Link que conecta um equipamento ou segmento a uma camada superior. |
| **Trunk** | Link que transporta várias VLANs marcadas. |
| **PoE** | Power over Ethernet: energia e dados pelo mesmo cabo. |
| **SNMP** | Protocolo clássico de leitura e monitoramento de equipamentos de rede. |
| **Impressão digital (SPKI)** | SHA-256 da chave pública do Core, conferida pelo operador para fixar a identidade da instalação ([ADR 0009](adr/0009-identidade-core-fixacao-chave.md)). |
| **Polling** | Coleta periódica de dados por consulta ativa. |
| **Syslog** | Padrão de envio de logs de equipamentos para um coletor central. |
| **Ping / ICMP** | Teste básico de alcance e latência entre hosts. |
| **MTU** | Tamanho máximo de pacote em um enlace. |
| **QoS** | Priorização de tráfego por classe ou aplicação. |
| **ISP** | Provedor de acesso à internet. |
| **Uptime** | Tempo em que um serviço ou equipamento permaneceu disponível. |

## Segurança e privacidade

| Termo | Definição no NETRA |
|:--|:--|
| **Threat model** | Mapa de ativos, atores, ameaças e controles antes de expor qualquer serviço. |
| **STRIDE** | Método de categorização de ameaças: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege. |
| **Superfície de ataque** | Conjunto de pontos pelos quais um invasor poderia entrar ou agir. |
| **Least privilege** | Cada usuário ou serviço recebe apenas o mínimo de permissão necessária. |
| **AuthN (autenticação)** | Provar quem é o usuário. |
| **AuthZ (autorização)** | Decidir o que o usuário autenticado pode fazer. |
| **RBAC** | Controle de acesso baseado em papéis. |
| **Escopo (scope)** | Permissão específica associada a um token ou papel. |
| **MFA** | Autenticação com dois ou mais fatores. |
| **Sessão** | Estado autenticado com prazo, renovação e revogação. |
| **Token** | Credencial temporária que representa uma sessão ou acesso. |
| **JWT** | Token assinado com claims; útil, mas exige cuidado com expiração e revogação. |
| **Refresh token** | Credencial usada para renovar o acesso sem novo login. |
| **Revogação** | Invalidação imediata de sessão ou token. |
| **TLS** | Criptografia do transporte (HTTPS). |
| **mTLS** | TLS mútuo: cliente e servidor apresentam certificados. |
| **Certificado** | Credencial criptográfica que prova identidade de um serviço. |
| **HSTS** | Cabeçalho que força o navegador a usar HTTPS. |
| **CSP** | Content Security Policy: restringe origens de scripts e recursos. |
| **CORS** | Política que controla quais origens podem chamar a API no navegador. |
| **CSRF** | Ataque que força um usuário autenticado a executar ação indesejada. |
| **XSS** | Injeção de script malicioso em página confiável. |
| **SQL injection** | Injeção de comandos SQL por entrada não validada. |
| **Brute force** | Tentativa repetida de adivinhar credenciais. |
| **Rate limiting** | Ver [Rate limit](#arquitetura-e-engenharia). |
| **Auditoria** | Registro de quem fez o quê, quando e com qual resultado. |
| **Trilha de auditoria** | Conjunto imutável e consultável de eventos sensíveis. |
| **Log sem PII** | Log que não expõe dados pessoais ou segredos. |
| **PII** | Informação pessoal identificável. |
| **LGPD** | Lei Geral de Proteção de Dados (Brasil). |
| **Base legal** | Fundamento jurídico para tratar dados pessoais. |
| **Retenção** | Por quanto tempo um dado é mantido antes de ser descartado. |
| **Minimização** | Coletar apenas os dados necessários para a finalidade. |
| **Segredo (secret)** | Credencial que nunca deve ir para o repositório: chave, senha, token. |
| **Rotação de segredo** | Troca periódica de credenciais para limitar o impacto de vazamento. |
| **Secret scanning** | Verificação automática de segredos commitados. |
| **SCA** | Análise de dependências e vulnerabilidades conhecidas. |
| **SAST** | Análise estática do código em busca de falhas. |
| **DAST** | Análise dinâmica da aplicação em execução. |
| **Pentest** | Teste de intrusão autorizado. |
| **Disclosure** | Divulgação responsável de vulnerabilidades. |
| **Zero trust** | Princípio de não confiar implicitamente em nenhuma rede ou dispositivo. |
| **Hardening** | Redução de configurações inseguras e serviços desnecessários. |
| **WAF** | Firewall de aplicação web. |

## Operação e suporte

| Termo | Definição no NETRA |
|:--|:--|
| **Incidente** | Evento que degrada ou interrompe um serviço e exige resposta. |
| **Severidade** | Classificação de impacto e urgência de um incidente ou alerta. |
| **Triagem** | Primeira avaliação para classificar, priorizar e encaminhar. |
| **Postmortem** | Análise sem culpa após um incidente, com ações corretivas. |
| **Alerta** | Sinal gerado quando uma condição monitorada cruza um limiar. |
| **Limiar (threshold)** | Valor que dispara um alerta. |
| **Duração (for)** | Tempo mínimo que a condição precisa persistir para gerar alerta. |
| **Deduplicação** | Evitar alertas repetidos para o mesmo problema. |
| **Silenciamento (snooze)** | Suspender alertas conhecidos por um período. |
| **Agrupamento** | Combinar alertas relacionados em uma notificação. |
| **Fadiga de alertas** | Perda de atenção causada por excesso de notificações. |
| **Backup** | Cópia de dados para recuperação. |
| **Restore** | Restauração testada de um backup; só conta quando há evidência. |
| **RPO** | Perda máxima de dados aceitável, em tempo. |
| **RTO** | Tempo máximo aceitável para restaurar o serviço. |
| **Upgrade** | Atualização de versão com plano de reversão. |
| **Downgrade** | Retorno a uma versão anterior. |
| **Capacidade** | Limites de carga e crescimento planejados. |
| **Sustentação** | Operação contínua: monitorar, corrigir e evoluir. |
| **Suporte** | Canal e escopo de ajuda ao usuário; o 1.0 terá escopo explícito. |

## Siglas

| Sigla | Significado |
|:--|:--|
| **ADR** | Architecture Decision Record |
| **AP** | Access Point |
| **API** | Application Programming Interface |
| **AuthN / AuthZ** | Autenticação / Autorização |
| **CI / CD** | Integração contínua / Entrega contínua |
| **CIDR** | Classless Inter-Domain Routing |
| **CORS** | Cross-Origin Resource Sharing |
| **CSP** | Content Security Policy |
| **CSRF** | Cross-Site Request Forgery |
| **DAST** | Dynamic Application Security Testing |
| **DHCP** | Dynamic Host Configuration Protocol |
| **DNS** | Domain Name System |
| **DoD** | Definition of Done |
| **HSTS** | HTTP Strict Transport Security |
| **ISP** | Internet Service Provider |
| **JWT** | JSON Web Token |
| **LAN / WAN** | Local Area Network / Wide Area Network |
| **LGPD** | Lei Geral de Proteção de Dados |
| **MFA** | Multi-Factor Authentication |
| **MoSCoW** | Must, Should, Could, Won't |
| **mTLS** | Mutual TLS |
| **MVP** | Minimum Viable Product |
| **NAT** | Network Address Translation |
| **PII** | Personally Identifiable Information |
| **RBAC** | Role-Based Access Control |
| **RPO / RTO** | Recovery Point Objective / Recovery Time Objective |
| **SAST** | Static Application Security Testing |
| **SCA** | Software Composition Analysis |
| **SLA / SLO** | Service Level Agreement / Objective |
| **SNMP** | Simple Network Management Protocol |
| **STRIDE** | Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege |
| **TLS** | Transport Layer Security |
| **VLAN** | Virtual Local Area Network |
| **WAF** | Web Application Firewall |
| **XSS** | Cross-Site Scripting |

## Veja também

- [Plano mestre](PLAN.md) — marcos, caminho crítico e riscos.
- [Backlog](TODO.md) — tarefas, prioridades e dependências.
- [Arquitetura](PROJECT.md) — visão técnica e decisões em aberto.
- [Segurança](../SECURITY.md) — limites, dados proibidos e disclosure.
- [Identidade visual](branding/IDENTITY.md) — paleta e uso da marca.

> Este glossário é vivo. Se um termo novo entrar no backlog, adicione-o aqui na mesma mudança.

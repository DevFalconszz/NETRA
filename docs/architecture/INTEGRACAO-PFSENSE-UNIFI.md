> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Integrações futuras](INTEGRACOES-FUTURAS.md) · [Módulos](MODULAR.md) · [Segredos](../security/SECRETS.md) · [Acesso remoto](../operations/ACESSO-REMOTO.md) · [Backlog](../TODO.md) · [Segurança](../../SECURITY.md)

# Integração com pfSense e UniFi Network: pesquisa e proposta (`ADP-12`)

> [!WARNING]
> **Pesquisa e desenho de 21/12/2026.** O texto abaixo é o registro original e usa o tempo futuro para coisas que já existem em parte: a [leitura de pfSense e UniFi](../operations/INTEGRACOES.md) e o [motor de ações](../operations/ACOES.md). Para o estado atual, valem esses guias e o [backlog](../TODO.md). Há leitura real parcial (`ADP-03`, `ADP-16`); nenhuma ação foi executada em equipamento real. Os fatos sobre os fornecedores vêm de documentação pública e **precisam ser confirmados na versão instalada**.

## 1. Resumo e recomendações

1. **O app nunca fala com o pfSense nem com o UniFi, e nunca guarda as credenciais deles.** Só o Core, no computador, conversa com os equipamentos ([ADR 0007](../adr/0007-master-client.md)). O celular só enxerga o que o Core expõe, com o login do NETRA.
2. **"Login persistente" nas duas ferramentas = credencial de integração guardada no Core**, dedicada, de privilégio mínimo e revogável (chave de API), e não a senha de um administrador. No celular, a persistência continua sendo a sessão do NETRA (já cifrada no Keystore), agora com **biometria opcional** para abrir o app e para confirmar ações.
3. **UniFi tem API oficial** e é a integração mais segura de começar. **pfSense é o ponto delicado:** a API REST mais usada é um pacote de terceiros que roda como root no firewall e entrou em **modo de manutenção**. Recomendo **começar o pfSense em leitura sem instalar nada** (SNMP) e **decidir a API depois**, quando a API nativa do pfSense 26.10 estiver documentada (seção 2.1).
4. **Ações vêm depois e por camadas de risco** (seção 5). Reiniciar serviço ou ciclar uma porta PoE é muito diferente de reiniciar o firewall; cada camada exige controles diferentes. Comandos arbitrários e operações destrutivas ficam **proibidos**.
5. **O que melhor responde ao seu uso diário** (e ao "como está o link?") é um cartão **Link/WAN**: estado, latência e perda do gateway de saída, lidos do pfSense.

## 2. O que a pesquisa encontrou

### 2.1 pfSense

| Tema | Achado | Confiança |
|:--|:--|:--|
| API de terceiros | O pacote [pfSense-pkg-RESTAPI (pfrest)](https://pfrest.org/) (REST v2, 200+ endpoints) é **não oficial**. Autenticação: Basic, **chave de API (`X-API-Key`)** ou JWT; a chave herda os privilégios do usuário que a criou ([autenticação](https://pfrest.org/AUTHENTICATION_AND_AUTHORIZATION/)). Esquema OpenAPI na própria instância (`/api/v2/schema/openapi`). | Documentação oficial do pacote |
| Versões do pacote | Suporta CE 2.8.1/2.9.x e Plus 25.11.1 a 26.07.x ([instalação](https://pfrest.org/INSTALL_AND_CONFIG)); a v2.11.1 acrescenta CE 2.9.1/2.9.2 e Plus 26.07.1/26.07.2. | Documentação do pacote |
| Futuro do pacote | O mantenedor anunciou **modo de manutenção** (sem funcionalidades novas) e que o pacote **deixará de funcionar quando o pfSense remover o PHP** ([discussão #962](https://github.com/pfrest/pfSense-pkg-RESTAPI/discussions/962)). | Anúncio do mantenedor |
| pfSense 26.10 | A Netgate anunciou que CE e Plus passam a ser **uma edição só** e que a **API nativa** é o caminho suportado ([blog](https://www.netgate.com/blog/pfsense-at-20)). Quando e como essa API estará disponível por firewall **não está documentado publicamente**; o único repositório oficial encontrado ([Netgate/pfsense-api](https://github.com/Netgate/pfsense-api)) parece ser servido por um **controlador de múltiplas instâncias**, não pelo firewall. | **Baixa:** a verificar |
| Risco do pacote | É código de terceiros executado como root no firewall; instalar em versão não suportada pode causar instabilidade. Pode ser restringido por interface, lista de acesso (IP/usuário/horário) e privilégios por endpoint ([segurança](https://pfrest.org/SECURING_API_ACCESS)). | Documentação do pacote |
| SNMP | O pfSense tem serviço SNMP (e pacote `net-snmp`). É **somente leitura por natureza**, não instala código de terceiros e o NETRA já avaliou o caminho ([SNMP-SPIKE](SNMP-SPIKE.md)). Limitação: sem ações. Suporte a SNMPv3 depende do daemon/pacote: **verificar**. | Média |

**Leituras úteis via pfrest** (quando adotado): `/api/v2/status/system` (CPU, memória, uptime, versão), `/status/gateways` (estado, latência, perda), `/status/interfaces`, `/status/services`, `/status/dhcp_server/leases`, `/status/wireguard/peers`, `/diagnostics/arp_table`, `/firewall/states` (com limite), logs (sistema, firewall, DHCP, autenticação) e o estado de mudanças pendentes.

**Ações existentes no pacote** (candidatas ou **proibidas**, ver seção 5): reiniciar/parar/iniciar serviço (`/status/service`), enviar Wake-on-LAN (`/services/wake_on_lan/send`), ping (`/diagnostics/ping`), limpar ARP e estados, **reboot e halt do sistema**, e também um endpoint de **execução de comando** (`CommandPrompt`) que o NETRA **nunca** deve usar nem permitir.

### 2.2 UniFi Network

| Tema | Achado | Confiança |
|:--|:--|:--|
| API oficial | A [Integration API](https://help.ui.com/hc/en-us/articles/30076656117655-Getting-Started-with-the-Official-UniFi-API) (REST, OpenAPI por versão, ex.: [10.0.162](https://developer.ui.com/network/v10.0.162/openapi.json)) usa `X-API-KEY`. Local: `https://<console>/proxy/network/integration/v1/…`. Também existe via nuvem (Site Manager), com limite de 100 req/min por console. | Documentação oficial |
| Instalação "Network Server" | A sua instalação é um servidor próprio, não um console UniFi OS. O prefixo `/proxy/network` é de UniFi OS; em servidor próprio o caminho provavelmente é `https://<host>:8443/integration/v1/…`. | **Baixa:** a verificar |
| Chave de API | Criada em **Integrations** na própria aplicação; é mostrada **uma vez**; **não tem escopos**: herda a função da conta que a criou. A chave de nuvem **não** funciona no endpoint local. Exige Network recente (a API oficial completa pede ~10.1.78+; chaves existem desde ~9.0.114). | Documentação oficial + comunidade |
| Leitura | Sites, dispositivos (estado, firmware, IP, modelo), **estatísticas do dispositivo** (uptime, CPU, memória, taxa de uplink), clientes conectados (com/sem fio, convidados), redes, Wi-Fi, firewall (zonas/políticas), listas de controle. Paginação e **404 = recurso não suportado nesta versão**. | Documentação oficial |
| Ações oficiais | `RESTART` de dispositivo; `POWER_CYCLE` de porta PoE; autorizar/desautorizar acesso de convidado. É pouco, e é de propósito. | Documentação oficial |
| Wake-on-LAN | **Não há ação oficial.** Projetos da comunidade usam endpoints não documentados ou SSH ao gateway: frágeis, não recomendados como base. | Comunidade |
| API antiga | Caminhos `/api/login`, `/proxy/network/api/s/<site>/…` (sessão por cookie) existem, mas são **não oficiais e mudam sem aviso**. Evitar. | Comunidade |
| TLS | Certificado autoassinado por padrão: **fixar a chave pública** (como já fazemos com o Core), nunca desligar a verificação. | Boa prática |

## 3. Arquitetura proposta

```text
Celular ──HTTPS+login NETRA──► Core ──► [Cofre de credenciais] ──► Adaptador pfSense ──► pfSense
                                  │                              └► Adaptador UniFi  ──► UniFi Network
                                  └► Catálogo de ações (allowlist, aprovação, auditoria, kill switch)
```

- **Perfil de conexão por integração**, no Core: tipo, URL, **fixação da chave pública do TLS** da integração, identificador da credencial, versão detectada, capacidades suportadas, estado (`conectado`, `credencial recusada`, `versão não suportada`, `inalcançável`) e horário da última verificação. O app exibe esse estado na tela *Conexões*; o cadastro e a troca de credenciais são feitos **no computador do Core** (comando de linha), não digitando chaves no celular.
- **Credenciais:** dois níveis separados por integração: uma chave **somente leitura** (monitoramento contínuo) e, mais tarde e só se necessário, uma chave **de ação** com privilégio mínimo, usada apenas pelo catálogo de ações. O cofre segue a [política de segredos](../security/SECRETS.md) (hoje só política; o cofre é uma tarefa nova).
- **Capacidades por versão:** o adaptador detecta a versão e declara o que consegue fazer; endpoint ausente (404) vira "não suportado nesta versão", nunca erro genérico. As respostas passam pelo **modelo canônico** (`ADP-07`) para que o app não dependa de fornecedor.
- **Falhas isoladas:** timeout, retry e erros por fonte já existem (`ADP-08`); uma integração fora do ar não derruba a visão geral, e o app mostra quando o dado é antigo.
- **Frequência e carga:** coleta periódica no Core (não pelo celular), com limites por integração (UniFi nuvem: 100 req/min).

## 4. Painéis no celular

Cada painel só aparece se a integração estiver `conectada` e mostra a hora do dado; o que a fonte não informa aparece como desconhecido.

**Link/WAN (combinado):** estado de cada gateway de saída, latência e perda (pfSense) e uplink do gateway UniFi. Alerta visível quando o gateway estiver fora do ar, degradado ou com perda acima de um limiar configurável.

**pfSense:**

| Cartão | Fonte | Observação |
|:--|:--|:--|
| Sistema | `status/system` (ou SNMP) | CPU, memória, uptime, versão |
| Gateways e interfaces | `status/gateways`, `status/interfaces` (ou SNMP) | Tráfego e erros por interface |
| Serviços | `status/services` | Parado/em execução; atalho para reiniciar (camada T1) |
| Clientes e DHCP | leases, ARP | Quem está na rede (com os limites de privacidade) |
| VPN | peers WireGuard/OpenVPN/IPsec | Estado e último handshake |
| Firewall | contagem de estados; logs recentes (limitados) | Nunca regras completas no celular |

**UniFi:**

| Cartão | Fonte | Observação |
|:--|:--|:--|
| Dispositivos | `devices` + `statistics/latest` | Online/offline, firmware, uptime, CPU, memória; atualização disponível |
| Clientes | `clients` | Totais por tipo (com/sem fio, convidado); busca por nome/MAC |
| Portas e PoE | detalhes do dispositivo | Estado por porta; atalho de ciclo PoE (T1) |
| Wi-Fi | `wifi/broadcasts` | SSIDs e estado |
| Alertas | derivados no Core | Dispositivo offline, firmware pendente |

Os painéis reaproveitam o visual atual (radar, rosca, gráficos de linha com histórico guardado pelo Core) e o módulo correspondente (`MOD-05` Firewall, `MOD-08` Wi-Fi, `MOD-04` Switches) deixa de aparecer como "Planejado" **somente quando houver leitura real testada**.

## 5. Atalhos e ações por camada de risco

| Camada | Natureza | Exemplos | Controles |
|:--|:--|:--|:--|
| **T0, leitura** | Sem efeito no equipamento | "Como está o link?", "Quem está offline?", "Serviços parados", "Firmware pendente", ping/traceroute para um destino **autorizado** | Login do NETRA; auditoria de leitura |
| **T1, reversível e local** | Efeito pequeno, desfeito sozinho ou trivialmente | Reiniciar um serviço do pfSense (DHCP, DNS, WireGuard), **ciclar a porta PoE** de um dispositivo, reiniciar **um** AP, desautorizar um convidado, enviar Wake-on-LAN (`WoL`: tópico da próxima etapa) | Reautenticação (biometria/PIN) + confirmação mostrando alvo e impacto + auditoria + limite de frequência + verificação após a ação |
| **T2, alto impacto** | Pode derrubar a rede ou o acesso remoto | Reiniciar o **gateway/firewall**, reiniciar switch de núcleo, bloquear/liberar um endereço por *alias* | Tudo de T1 + **digitar o nome do alvo** + janela de manutenção + *cooldown* + notificação + plano de reversão; **nunca** o único caminho do próprio acesso remoto (não reiniciar o equipamento que mantém o túnel do operador sem aviso explícito) |
| **T3, proibido** | Não será implementado | Executar comando arbitrário (`CommandPrompt`, shell/SSH livre), desligar (`halt`), restaurar configuração, gerenciar usuários e chaves, criar/editar regras livres, resetar de fábrica, adotar/remover dispositivos | Bloqueio no Core, com teste que falha se aparecer |

Regra de ouro: o app envia **o nome de uma ação do catálogo e o alvo**, nunca um endpoint, comando ou corpo livre. O Core valida contra a allowlist.

## 6. Controles obrigatórios para qualquer ação

Já exigidos por [AGENTS.md](../../AGENTS.md) e pelo [plano](../PLAN.md); aqui, a forma concreta:

1. **Autenticação forte e reautenticação** por ação (T1+), não só a sessão aberta.
2. **Autorização granular** por ação e por alvo (escopos novos, por exemplo `unifi:port.powercycle`), com papel específico.
3. **Aprovação explícita** com resumo do impacto; T2 com digitação do alvo.
4. **Limites:** timeout, concorrência de uma ação por alvo, *cooldown* e teto por hora.
5. **Idempotência** (chave por pedido) para que um toque duplo não repita a ação.
6. **Pré-condições** e **verificação posterior** (o dispositivo voltou? o serviço está ativo?), com resultado registrado.
7. **Auditoria** de quem, quando, o quê, alvo e resultado (sem segredos), e notificação.
8. **Kill switch** global do Core (modo somente leitura imposto, mesmo com credenciais de ação cadastradas).
9. **Reversão ou compensação** definida por ação antes de habilitá-la (por exemplo, remover o endereço do *alias*; o pfSense mantém histórico de configuração).
10. **Teste de falha** e revisão de segurança antes de qualquer uso (`AUTO-09`, `AUTO-10`).

## 7. Login persistente

- **Já existe:** sessão do NETRA cifrada no Keystore e perfil do Core com identidade confirmada.
- **A fazer no app:** bloqueio **biométrico/PIN do aparelho** para abrir o app e como *step-up* antes de ações T1+ (`BiometricPrompt` com credencial do dispositivo como alternativa), com expiração curta do desbloqueio.
- **A fazer no Core:** credenciais de integração persistentes no cofre, com verificação periódica de saúde, rotação documentada, alerta de expiração ou recusa (`401/403`) e botão/comando de revogação.
- **Não faremos:** guardar senha de pfSense/UniFi no celular, nem reutilizar a senha do administrador do equipamento no Core.

## 8. Plano para testar com os equipamentos reais

Todas as fases são **somente leitura** até decisão contrária, com **autorização explícita** sua, alvos limitados e janela combinada.

| Fase | Objetivo | Saída verificável |
|:--|:--|:--|
| 0. Inventário | Confirmar edição/versão do pfSense e do UniFi Network, tipo de instalação, onde roda o Core | [Matriz de compatibilidade](../TODO.md) (`ADP-11`) preenchida em local **privado** |
| 1. Credenciais mínimas | Criar, em cada equipamento, uma conta/chave **só de leitura** e dedicada (guia `ADP-10`) | Chave aceita; recusa de qualquer escrita comprovada |
| 2. Conexão manual | Do computador do Core, chamadas de leitura simples (`curl`) a `/v1/info` e sites (UniFi) e a SNMP/estado do gateway (pfSense), com o TLS fixado | Respostas e versões anotadas, **sem registrar segredos** |
| 3. Adaptador de leitura | Implementar `ADP-03`/`ADP-04` e normalizar (`ADP-07`); gravar **fixtures saneadas** das respostas reais (`ADP-09`) para testar sem equipamento | Testes verdes sem rede; dados reais fora do repositório público |
| 4. Painéis | Cartões do app alimentados pelo Core; Link/WAN primeiro | Validação em aparelho |
| 5. Observação | Rodar dias em paralelo e comparar com os painéis nativos | Divergências explicadas |
| 6. Ações (futuro) | T1 em laboratório e fora do horário; depois T2 | Uma ação completa, uma falha simulada e reversão comprovada (critério de M5) |

**O que preciso de você (sem enviar senhas ou chaves no chat):**
- Edição e versão do **pfSense** (CE/Plus, número) e se o pacote REST de terceiros está instalado.
- Versão e tipo do **UniFi Network** (servidor próprio em Linux/Windows? versão?).
- Se aceita **SNMP somente leitura** no pfSense como primeiro passo, ou prefere instalar o pacote de terceiros apesar do risco.
- Onde o Core roda (o computador atual) e em qual rede/VLAN ele fica em relação aos dois equipamentos.
- Janela e limites do primeiro teste. As chaves devem ser colocadas **direto no computador do Core**, por você, no cofre/arquivo protegido que o NETRA vier a usar.

## 9. Riscos

| Risco | Mitigação |
|:--|:--|
| API do pfSense em transição (pacote em manutenção; nativa não documentada) | SNMP agora; adaptador atrás de interface; decidir a API quando houver documentação |
| Código de terceiros como root no firewall | Não instalar para somente leitura; se instalar, restringir por interface/IP/usuário e privilégios mínimos |
| Chave UniFi sem escopo (herda a conta) | Conta dedicada de função mínima; chave por finalidade; revogar ao suspeitar |
| Resposta de fornecedor mudar entre versões | Detecção de capacidades, 404 → não suportado, fixtures por versão |
| Ação derrubar o próprio acesso remoto | T2 com aviso explícito e *cooldown*; nunca ações sobre o equipamento do túnel sem confirmação reforçada |
| Vazamento de credencial | Cofre, privilégio mínimo, rotação, nada no Git/chat; ver política de segredos |
| Dados de clientes (MAC, nomes) são pessoais | Minimização e retenção curta (`SEC-09`, LGPD) |

## 10. Tarefas propostas (ver [backlog](../TODO.md))

`ADP-12` (esta pesquisa), `ADP-13` conexão de teste somente leitura, `ADP-14` painéis móveis pfSense/UniFi, `ADP-15` catálogo de ações e atalhos (depende de `AUTO-01`), `SEC-15` cofre de credenciais de integração, `MOB-17` biometria e *step-up*, além de `ADP-03/04/07/09/10/11` e `AUTO-01..10` já existentes.

## 11. Fontes consultadas (21/12/2026)

- pfrest: [autenticação](https://pfrest.org/AUTHENTICATION_AND_AUTHORIZATION/), [instalação e versões](https://pfrest.org/INSTALL_AND_CONFIG), [segurança de acesso](https://pfrest.org/SECURING_API_ACCESS), [OpenAPI](https://pfrest.org/api-docs/), [modo de manutenção, discussão #962](https://github.com/pfrest/pfSense-pkg-RESTAPI/discussions/962), [release v2.11.1](https://github.com/pfrest/pfSense-pkg-RESTAPI/releases/tag/v2.11.1).
- Netgate: [pfSense at 20 (edição única e API nativa)](https://www.netgate.com/blog/pfsense-at-20), [versões](https://docs.netgate.com/pfsense/en/latest/releases/versions.html), [Netgate/pfsense-api](https://github.com/Netgate/pfsense-api).
- Ubiquiti: [Getting Started with the Official UniFi API](https://help.ui.com/hc/en-us/articles/30076656117655-Getting-Started-with-the-Official-UniFi-API), [OpenAPI Network 10.0.162](https://developer.ui.com/network/v10.0.162/openapi.json).
- Comunidade (menor confiança): [go-unifi, API oficial](https://filipowm.github.io/go-unifi/docs/reference/official-api/api), [notas de API do unifi-cli](https://github.com/baileywickham/unifi-cli/blob/main/docs/api-notes.md), [Wake-on-LAN no UniFi (Home Assistant)](https://community.home-assistant.io/t/unifi-wake-on-lan-wake-clients-on-any-vlan-through-your-unifi-gateway/1033912).

Nenhum equipamento foi acessado, escaneado ou alterado nesta pesquisa.

> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Arquitetura](../architecture/README.md) · [Dados](DATA-CLASSIFICATION.md) · [Segurança](../../SECURITY.md) · [Glossário](../GLOSSARY.md)

# 🛡️ NETRA · Threat model (STRIDE)

Modelo de ameaças do MVP e da evolução até o acesso remoto. O objetivo é decidir controles **antes** de expor qualquer serviço.

> [!IMPORTANT]
> Este documento descreve riscos e controles **planejados**. Nenhum controle é considerado implementado até existir teste ou evidência (`SEC-10`, `QA-06`).

## 1. Escopo

| Dentro | Fora |
|:--|:--|
| App Android, Core API, banco, adaptadores, logs, backup e CI. | Provedor de nuvem, dispositivo do usuário comprometido por completo, rede de terceiros. |
| Acesso local no MVP. | Acesso remoto até a decisão de gateway (`ARCH-05`, M4). |
| Dados sintéticos. | Dados reais de clientes no repositório público. |
| Leitura. | Escrita/automação até M5 (existe um motor experimental: [ações](../operations/ACOES.md)). |

## 2. Ativos

| ID | Ativo | Por que importa |
|:--|:--|:--|
| `A-01` | Credencial de equipamento | Dá acesso à infraestrutura real. |
| `A-02` | Token de sessão | Permite agir como operador. |
| `A-03` | Inventário (ativos, portas, VLANs) | Facilita reconhecimento e ataque. |
| `A-04` | Telemetria e histórico | Revela padrões e pontos fracos. |
| `A-05` | Incidentes e linha do tempo | Exposição de operação e resposta. |
| `A-06` | Logs e auditoria | Podem conter contexto sensível. |
| `A-07` | Banco SQLite | Fonte de verdade local. |
| `A-08` | Host do Core | Compromisso afeta tudo. |
| `A-09` | Pipeline CI/CD | Pode injetar código malicioso. |
| `A-10` | Backup | Cópia completa dos dados. |
| `A-11` | App Android | Token e cache local. |

## 3. Atores e fronteiras de confiança

| Ator | Confiança | Observação |
|:--|:--|:--|
| Operador autorizado | Alta, mas não absoluta | Pode errar ou ter dispositivo comprometido. |
| Administrador da instância | Alta | Controla host e configuração. |
| Atacante externo | Nenhuma | Busca acesso, dados ou negação. |
| Insiders maliciosos | Baixa | Ex-funcionário, credencial compartilhada. |
| Dependência comprometida | Baixa | Supply chain. |
| Scanner automatizado | Nenhuma | Ruído e força bruta. |

```mermaid
flowchart LR
    subgraph Untrusted["Não confiável"]
        Net["Internet / rede de terceiros"]
    end
    subgraph Edge["Borda"]
        GW["Gateway TLS<br/>M4"]
    end
    subgraph Trusted["Host confiável"]
        API["Core API"]
        DB[("SQLite")]
        ADP["Adaptadores"]
        LOG["Logs / auditoria"]
    end
    subgraph Device["Dispositivo"]
        APP["App Android"]
    end
    Net -.-> GW
    APP -->|"HTTPS + token"| GW
    GW --> API
    API --> DB
    API --> LOG
    API --> ADP
    ADP -.->|"leitura"| Net
```

**Fronteiras:** internet→gateway, app→API, API→adaptador, API→banco, CI→repositório, host→backup.

## 4. Análise STRIDE

### Spoofing (falsificação)

| ID | Ameaça | Cenário | Controle | Tarefa |
|:--|:--|:--|:--|:--|
| `S-01` | Reuso de token roubado | Atacante obtém access token e chama a API. | Token curto (15 min), TLS, revogação, rotação de refresh, detecção de reuso. | `SEC-05`, `CORE-11` |
| `S-02` | Adapter personificado | Fonte falsa entrega métricas inventadas. | URL e credencial fixadas por configuração; validação de TLS; origem registrada. | `ADP-03/04`, `SEC-03` |
| `S-03` | Login com credencial vazada | Senha reutilizada de outro serviço. | Argon2id, rate limit, política de senha, alerta de falhas. | `SEC-04`, `SEC-07` |
| `S-04` | Dispositivo clonado | Cópia do app com token embutido. | Sem segredo fixo no app; token por usuário; Keystore. | `MOB-05` |

### Tampering (adulteração)

| ID | Ameaça | Cenário | Controle | Tarefa |
|:--|:--|:--|:--|:--|
| `T-01` | Alteração do banco | Acesso ao arquivo SQLite modifica ativos. | Permissão de arquivo, host endurecido, backup íntegro. | `INFRA-11`, `GATE-06` |
| `T-02` | Telemetria adulterada | Adapter comprometido injeta valores. | Origem obrigatória, validação de schema, limites de sanidade. | `ADP-08`, `SENT-03` |
| `T-03` | Supply chain | Dependência maliciosa no build. | Versões fixadas, lockfile, SCA, revisão. | `SEC-12` |
| `T-04` | Migração destrutiva | Upgrade apaga dados sem backup. | Backup obrigatório, migração testada, rollback. | `OPS-02`, `INFRA-09` |
| `T-05` | Alteração de log | Evento sensível é apagado. | Permissão restrita, retenção e exportação. | `SEC-08` |

### Repudiation (repúdio)

| ID | Ameaça | Cenário | Controle | Tarefa |
|:--|:--|:--|:--|:--|
| `R-01` | Leitura negada | Operador nega ter consultado dado sensível. | Auditoria com ator, recurso, timestamp e resultado. | `CORE-13`, `SEC-08` |
| `R-02` | Ação sem rastro | Automação futura sem registro. | Trilha imutável e notificação. | `AUTO-06` |
| `R-03` | Relógio inconsistente | Timestamps impossíveis de correlacionar. | UTC, NTP no host, trace id. | `CORE-03` |

### Information disclosure (exposição)

| ID | Ameaça | Cenário | Controle | Tarefa |
|:--|:--|:--|:--|:--|
| `I-01` | Inventário exposto | API aberta revela topologia. | Auth obrigatória, autorização por recurso, TLS. | `CORE-11/12`, `GATE-03` |
| `I-02` | Segredo em log | Token ou senha aparece no stdout. | Redação, revisão de log, teste de vazamento. | `CORE-03`, `SEC-08` |
| `I-03` | Backup exposto | Arquivo `.db` em local público. | Permissão restrita, criptografia em repouso quando possível. | `INFRA-09` |
| `I-04` | Erro verboso | Stack trace revela caminho e schema. | Envelope de erro seguro. | `CORE-14`, `CON-05` |
| `I-05` | IDOR | Trocar ID na URL acessa ativo de outro escopo. | Authz por recurso, não só por rota. | `SEC-04`, `CORE-12` |
| `I-06` | Cache no celular | Dados ficam legíveis no aparelho. | Cache mínimo, Keystore, limpeza no logout. | `MOB-05`, `MOB-09` |

### Denial of service (negação)

| ID | Ameaça | Cenário | Controle | Tarefa |
|:--|:--|:--|:--|:--|
| `D-01` | Força bruta no login | Muitas tentativas derrubam ou descobrem senha. | Rate limit, atraso progressivo, bloqueio temporário. | `SEC-07` |
| `D-02` | Flood na API | Requisições em massa esgotam o processo. | Limite por IP/usuário, timeout, body limit. | `GATE-04`, `SEC-07` |
| `D-03` | Coleta sobrecarregada | Polling curto demais satura equipamento. | Intervalo mínimo, lock, backoff, orçamento. | `SENT-02`, `SENT-10` |
| `D-04` | Histórico sem limite | Banco cresce até encher o disco. | Retenção, limpeza e alerta de disco. | `SENT-04`, `OPS-05` |
| `D-05` | Alerta em cascata | Um incidente gera milhares de notificações. | Deduplicação e agrupamento. | `SENT-06` |

### Elevation of privilege (elevação)

| ID | Ameaça | Cenário | Controle | Tarefa |
|:--|:--|:--|:--|:--|
| `E-01` | Viewer vira admin | Rota confia no papel do cliente. | Authz no servidor, negar por padrão. | `CORE-12`, `SEC-04` |
| `E-02` | Compromisso do host | Atacante ganha shell no Core. | Container non-root, superfície mínima, hardening. | `INFRA-11`, `SEC-10` |
| `E-03` | Injeção em query | Entrada maliciosa altera consulta. | ORM parametrizado, validação de schema. | `CORE-06`, `CORE-14` |
| `E-04` | SSRF via adapter | URL de equipamento aponta para serviço interno. | Allowlist de destino na configuração. | `ADP-03/04`, `SEC-10` |
| `E-05` | Automação sem limite | Ação futura executa além do escopo. | Allowlist, aprovação, dry-run, kill switch. | `AUTO-01..08` |

## 5. Matriz de risco

| Probabilidade ↓ / Impacto → | Baixo | Médio | Alto |
|:--|:--|:--|:--|
| **Alta** | `D-04` | `D-01`, `I-02` | `I-01`, `E-01` |
| **Média** | `R-03` | `T-02`, `I-06` | `S-01`, `I-05`, `E-02` |
| **Baixa** | `S-04` | `T-03`, `I-04` | `T-01`, `I-03` |

Riscos altos precisam de controle **antes** de qualquer ambiente exposto. No MVP local, o risco residual é aceito com escopo restrito e dados sintéticos.

## 6. Controles por marco

| Marco | Controles obrigatórios |
|:--|:--|
| **M2** | Auth, authz, auditoria, validação, erro seguro, logs sem PII, seed sintético. |
| **M3** | Credencial mínima por adapter, timeout, allowlist de destino, fixtures sanitizadas. |
| **M4** | TLS, HSTS, rate limit, hardening, varredura de exposição, revisão de segurança. |
| **M5** | Allowlist, aprovação, dry-run, rollback, kill switch, auditoria completa. |
| **M6** | SCA/SAST/DAST, backup/restore, resposta a incidentes, disclosure. |

## 7. Verificação

| Controle | Como provar |
|:--|:--|
| Auth e authz | Testes negativos por rota e papel (`QA-06`). |
| Ausência de segredo em log | Teste com token e senha, inspeção de saída (`SEC-08`). |
| Erro seguro | Teste de 4xx/5xx sem stack trace (`CORE-14`). |
| Rate limit | Teste de rajada e bloqueio (`SEC-07`). |
| Exposição | Varredura interna e externa (`GATE-05`). |
| Backup | Restore em ambiente limpo (`OPS-03`). |

## 8. Premissas e riscos residuais

- O host é administrado por pessoa competente e mantido atualizado.
- O MVP não é exposto diretamente à internet.
- Dados são sintéticos; não há PII real.
- O dispositivo do operador não está completamente comprometido.
- Ainda não há MFA, HA ou resposta formal a incidentes.

## 9. Fora de escopo

- Ataque físico ao servidor.
- Compromisso total do sistema operacional do usuário.
- Engenharia social.
- Ataques de canal lateral.
- Garantia contra APT.

> Revisão obrigatória: antes de M3, M4 e M5, e após qualquer incidente. Mudou uma fronteira? Atualize o diagrama e as tarefas de controle.

## Atualização: motor de ações (modo de interação)

| Ameaça | Controle implementado | Risco residual |
|:--|:--|:--|
| Ação executada sem intenção do operador | Modo desligado por padrão, só ligável na Central local; ação habilitada uma a uma; pré-visualização de uso único; senha a cada execução; confirmação digitada (T2) | Operador autorizado cometendo erro; sessão e senha do administrador comprometidas |
| Atacante com sessão roubada | Senha a cada ação, limite de tentativas, cooldown e teto por hora | Quem tem a senha e o app logado ainda age dentro dos limites |
| Escrita fora do catálogo | Cliente de escrita separado com caminho e corpo exatos; leitura nunca escreve; chave de ação distinta da de leitura | Equipamento aceitar chamada legítima com efeito além do esperado |
| Servidor falso recebendo a chave | Identidade fixada (chave pública) antes de enviar qualquer credencial | Chave do equipamento comprometida |
| Repetição ou duplo toque | Idempotência, uma execução por vez por alvo | — |
| Perda de acesso remoto por ação T2 | Digitação do alvo, cooldown longo, aviso de impacto | Reiniciar o firewall derruba o túnel do operador |
| Negação de auditoria | Falha de auditoria impede o envio de dados nas leituras; execuções registradas antes e depois | Auditoria em SQLite local sem assinatura |
| Mudança do modo pela API | Arquivo local alterado só pela Central (loopback com token) | Quem controla a conta do sistema altera o arquivo |

## Atualização: canal de atualização automática

| Ameaça | Controle implementado | Risco residual |
|:--|:--|:--|
| Servidor falso entregando um pacote malicioso | Somente HTTPS para `api.github.com`, `github.com` e `*.githubusercontent.com`, também nos redirecionamentos; URLs dos pacotes devem estar sob `github.com/<repositório oficial>/releases/download/<tag>/` | Comprometimento do GitHub ou da conta do mantenedor |
| Arquivo adulterado ou corrompido | SHA-256 do `SHA256SUMS` da **mesma** release e tamanho exato informado pela API; pacote suspeito é apagado e nada é instalado | A soma vem do mesmo canal do pacote: **não há assinatura de código** (`SEC-16`) |
| Rebaixar para versão vulnerável | Só versões estritamente mais novas são oferecidas | — |
| Instalação sem o operador querer | Instalação só por pedido explícito (um clique/confirmação); no Android, o sistema sempre pede confirmação e exige a mesma assinatura | Operador induzido a aceitar |
| Pacote com caminhos maliciosos (Linux) | Extração só de arquivos e pastas sob `netra-central/`, sem `..`, absolutos, links ou dispositivos; troca atômica com reversão | — |
| Atualizar no meio de uma ação em equipamento | A Central recusa enquanto há ação em execução | Ação iniciada logo depois |
| Vazamento de metadados | A consulta revela só o endereço de rede ao GitHub; pode ser desligada | — |

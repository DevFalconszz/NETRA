> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Personas](PERSONAS.md) · [Requisitos](REQUIREMENTS.md) · [Métricas](METRICS.md) · [Glossário](../GLOSSARY.md)

# 🧩 NETRA · Fluxos de usuário do app

Fluxos do MVP Android, derivados dos [requisitos](REQUIREMENTS.md) e das [personas](PERSONAS.md). O app é **somente leitura**: nenhum fluxo termina em alteração de equipamento.

> [!IMPORTANT]
> Todos os fluxos usam dados sintéticos. A tela nunca deve afirmar que a rede está saudável quando não há dado suficiente: o estado padrão sem informação é `unknown`.

## Mapa de telas

```mermaid
flowchart LR
    A["Selecionar Core e verificar TLS"] --> L["Login"] --> B["Dashboard"]
    B --> C["Ativos"]
    B --> D["Incidentes"]
    C --> E["Detalhe do ativo"]
    D --> F["Detalhe do incidente"]
    E --> D
    F --> E
    B --> G["Configuração de conexão"]
```

## Fluxo 0 — Selecionar e verificar o Core (planejado)

Na primeira execução, cadastrar manualmente o endereço HTTPS do Core Master ou, quando implementados, selecionar descoberta local autorizada ou QR de configuração. Descoberta e QR não são prova de identidade. O app deve validar TLS e identidade do Core antes de enviar credenciais; certificados inválidos ou identidade divergente bloqueiam o login. O mecanismo de identidade inicial, troca de certificados e recuperação ainda será definido e testado (`MOB-13`, `MOB-14`).

Perfis de múltiplos Cores são planejados: cada instalação mantém suas próprias contas, dados e sessões; não compartilhar credenciais automaticamente. Após login, mostrar Core, instalação, usuário, conexão, módulos e última atualização. Sem conexão não se inventa sessão. Existe protótipo Android com endereço HTTPS manual e sessão volátil, ainda sem vínculo de identidade da instalação, perfis ou validação em dispositivo.

## Fluxo 1 — Login no Core selecionado (planejado)

```mermaid
flowchart TD
    A["Core selecionado e TLS validado"] --> B{"Sessão válida neste Core?"}
    B -- "Sim" --> C["Dashboard"]
    B -- "Não" --> D["Tela de login"]
    D --> E["Informar usuário e senha"]
    E --> F{"Credencial válida?"}
    F -- "Não" --> G["Erro genérico: credencial inválida"]
    G --> D
    F -- "Sim" --> H["Guardar token no Keystore"]
    H --> C
    C --> I["Logout"]
    I --> J["Revogar sessão no servidor"]
    J --> D
```

**Regras**

- Erro de login não revela se o usuário existe.
- O Core experimental aplica limites em janela fixa de cinco minutos; atraso progressivo e proteção completa de proxy permanecem pendentes (`SEC-07`).
- Sem rede, o login mostra erro e permite tentar novamente; não abre sessão falsa.
- Logout limpa token local e tenta revogar no servidor; se falhar, avisa e mantém o usuário fora.
- Access token opaco de 15 minutos e refresh rotativo de 30 dias conforme [ADR 0003](../adr/0003-autenticacao-sessao-opaca.md); renovação falha leva ao login. O protótipo Android guarda os tokens cifrados com chave do Keystore e os retoma ao abrir (testado na JVM; validação em aparelho, identidade do Core e provisionamento completo seguem pendentes).

## Fluxo 2 — Dashboard

```mermaid
flowchart TD
    A["Abrir dashboard"] --> B["Carregar resumo"]
    B --> C{"Resposta?"}
    C -- "Sucesso" --> D["Mostrar saúde, contadores e incidentes abertos"]
    C -- "Erro de rede" --> E["Mostrar último dado conhecido + aviso"]
    C -- "Sem dado" --> F["Mostrar estado unknown"]
    D --> G["Tocar em ativo"]
    D --> H["Tocar em incidente"]
    D --> I["Atualizar"]
    E --> I
    F --> I
    I --> B
```

**Conteúdo mínimo**

| Bloco | Dado | Estado vazio |
|:--|:--|:--|
| Saúde geral | `healthy`, `degraded`, `down`, `unknown` | `unknown` com explicação. |
| Ativos | Contagem por estado | “Nenhum ativo cadastrado”. |
| Incidentes | Abertos por severidade | “Nenhum incidente aberto”. |
| Atualização | Timestamp da última coleta | “Ainda não coletado”. |

## Fluxo 3 — Ativos e detalhe

```mermaid
flowchart TD
    A["Abrir ativos"] --> B["Listar ativos"]
    B --> C{"Lista vazia?"}
    C -- "Sim" --> D["Estado vazio + como popular seed"]
    C -- "Não" --> E["Buscar ou filtrar"]
    E --> F["Selecionar ativo"]
    F --> G["Carregar detalhe"]
    G --> H{"Encontrado?"}
    H -- "Não" --> I["404 amigável + voltar"]
    H -- "Sim" --> J["Mostrar interfaces, VLANs, serviços e métricas"]
    J --> K["Abrir incidentes relacionados"]
```

**Regras**

- Nome, tipo e status sempre com texto; cor é reforço.
- `unknown` não é tratado como saudável.
- Detalhe mostra origem `mock` e timestamp.
- Nenhum botão de editar, reiniciar ou executar comando.

## Fluxo 4 — Incidentes e detalhe

```mermaid
flowchart TD
    A["Abrir incidentes"] --> B["Listar por severidade e recência"]
    B --> C{"Existe incidente?"}
    C -- "Não" --> D["Estado vazio"]
    C -- "Sim" --> E["Selecionar incidente"]
    E --> F["Carregar detalhe e linha do tempo"]
    F --> G["Mostrar ativo relacionado"]
    G --> H["Abrir ativo"]
    G --> I["Voltar para lista"]
```

**Regras**

- Severidade tem rótulo e ícone: `critical`, `high`, `medium`, `low`.
- Estado tem rótulo: `open`, `acknowledged`, `resolved`.
- No MVP, o app **não altera** estado do incidente; a transição é proposta no contrato, ainda não implementada (`FR-07`).
- Incidente resolvido continua acessível para histórico.

## Fluxo 5 — Offline, erro e carregamento

```mermaid
stateDiagram-v2
    [*] --> Carregando
    Carregando --> Sucesso: resposta válida
    Carregando --> Vazio: resposta sem itens
    Carregando --> Erro: falha de rede ou servidor
    Sucesso --> Desatualizado: nova tentativa falha
    Desatualizado --> Carregando: tentar novamente
    Erro --> Carregando: tentar novamente
    Vazio --> Carregando: atualizar
```

**Regras**

- Nenhuma tela fica em branco.
- Conteúdo antigo pode permanecer, com aviso explícito de desatualização.
- “Tentar novamente” preserva filtros e posição.
- Timeout e erro do servidor têm mensagens diferentes.

## Matriz de estados por tela

| Tela | Carregando | Vazio | Erro | Offline | Sem permissão |
|:--|:--|:--|:--|:--|:--|
| Login | Botão com progresso | — | Credencial inválida | Aviso de rede | — |
| Dashboard | Skeleton | `unknown` | Aviso + retry | Último dado + aviso | — |
| Ativos | Lista com skeleton | Explicação | Aviso + retry | Cache + aviso | — |
| Detalhe do ativo | Skeleton | — | 404/erro | Cache + aviso | — |
| Incidentes | Lista com skeleton | Explicação | Aviso + retry | Cache + aviso | — |
| Detalhe do incidente | Skeleton | — | 404/erro | Cache + aviso | — |
| Configuração | Validação | — | URL inválida | Aviso | Somente `admin` |

## Regras de navegação e acesso

1. O app abre no dashboard se houver sessão válida; caso contrário, no login.
2. `viewer` vê leitura; `admin` vê leitura e configuração local.
3. A UI esconde ações proibidas, mas o servidor sempre valida (`FR-10`).
4. Deep link para ativo/incidente inexistente mostra erro amigável.
5. Voltar nunca reabre uma tela de login já concluída.

## Acessibilidade dos fluxos

- Ordem de foco previsível e rótulos em todos os controles.
- Status não depende só de cor.
- Alvos de toque ≥ 48 dp.
- TalkBack anuncia estado, valor e atualização.
- Respeitar redução de animação.

## Rastreabilidade

| Fluxo | Requisitos | Tarefas |
|:--|:--|:--|
| Login | `FR-09`, `FR-10` | `MOB-05`, `CORE-11`, `CORE-12` |
| Dashboard | `FR-01`, `FR-04`, `FR-08` | `MOB-06` |
| Ativos | `FR-02`, `FR-03`, `FR-15` | `MOB-07` |
| Incidentes | `FR-06`, `FR-07` | `MOB-08` |
| Offline/erro | `FR-14` | `MOB-09` |
| Configuração | `FR-13` | `MOB-04` |

> Qualquer fluxo novo precisa de requisito, critério de aceitação e estado de erro antes de virar tela.

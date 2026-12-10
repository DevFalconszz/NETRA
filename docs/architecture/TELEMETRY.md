> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Arquitetura](README.md) · [Modelo de dados](DATA-MODEL.md) · [Contratos](../../contracts/README.md) · [Backlog](../TODO.md) · [Glossário](../GLOSSARY.md)

# 📈 NETRA · Estratégia de eventos e telemetria

Como métricas, eventos e incidentes se relacionam no MVP. Este documento fecha o modelo que o contrato (`CON-03`, `CON-04`) e o Sentinel (`SENT-01..10`) devem seguir.

> [!IMPORTANT]
> Estado: política de polling `SENT-01` e scheduler sintético experimental `SENT-02` estão implementados e testados isoladamente. O scheduler não é iniciado pelo Core nem persiste resultados; não há coleta automática integrada. Leitura real de pfSense/UniFi permanece planejada para M3. Regras, retenção e estados derivados descritos abaixo são propostas, salvo indicação explícita.

## 1. Conceitos

| Conceito | Definição | Onde vive |
|:--|:--|:--|
| **Amostra** (`MetricSample`) | Um valor medido em um instante, para um ativo e uma métrica. | Tabela `METRIC_SAMPLE`. |
| **Série** (`MetricSeries`) | Conjunto ordenado de amostras de uma métrica, dentro de uma janela. | Resposta de `GET /assets/{id}/metrics`. |
| **Métrica atual** (`LatestMetrics`) | Última amostra conhecida por métrica. Ausente vira `null`. | Resposta de `.../metrics/latest`. |
| **Evento** | Fato com significado operacional, ligado a um ativo ou site. | `INCIDENT_EVENT` e log estruturado. |
| **Incidente** | Estado agregado que agrupa eventos e exige triagem. | Tabela `INCIDENT`. |

Regra central: **amostra não é evento**. Uma métrica alta só vira incidente quando uma regra decide isso (`SENT-05`). Isso evita transformar ruído de telemetria em alerta.

```mermaid
flowchart LR
    SRC["Fonte<br/>mock · pfSense · UniFi"] -->|leitura| ADP["Adaptador<br/>normaliza"]
    ADP -->|amostra canônica| SMP["METRIC_SAMPLE"]
    SMP -->|avaliação| RULE["Regra de alerta"]
    RULE -->|abre / atualiza| INC["INCIDENT"]
    INC -->|registra| EVT["INCIDENT_EVENT"]
    SMP -->|consulta| API["API read-only"]
    INC -->|consulta| API
```

## 2. Tempo e identidade

| Campo | Semântica | Regra |
|:--|:--|:--|
| `captured_at` | Instante da medição na fonte. | UTC, ISO 8601 na API. Define a posição na série. |
| `received_at` | Instante em que o Core recebeu o dado. | Interno, para diagnosticar atraso. Não aparece na API pública v0. |
| `id` | Identificador da amostra. | UUID v4. |
| Chave natural proposta | `(asset_id, metric, captured_at, source)` | Idempotência em reingestão é planejada; o schema atual não garante essa chave. |

Regras:

1. Ordenação de série é sempre por `captured_at`, nunca por ordem de chegada.
2. Dado atrasado é aceito e inserido na posição correta; não reescreve o passado com interpolação.
3. Relógio da fonte é confiável apenas dentro da tolerância configurada; fora disso a amostra é descartada com log, não “corrigida”.
4. Nenhuma janela usa horário local. Conversão para exibição é responsabilidade do app.

## 3. Coleta (polling)

O MVP usa **polling**, não streaming. É mais simples de operar, testar e limitar.

| Parâmetro | Valor inicial | Observação |
|:--|:--|:--|
| Intervalo padrão | 60 s | Ajustável por fonte. |
| Intervalo mínimo | 15 s | Evita sobrecarga em equipamentos pequenos. |
| Intervalo máximo | 300 s | Acima disso, o dado fica velho para o dashboard. |
| Timeout por leitura | 10 s | Política aceita 0,001 s até o intervalo; aplicação pelo executor/scheduler é separada. |
| Jitter | ±10% | Calculado com amostra fornecida pelo chamador; resultado limitado a 15–300 s. |
| Backoff em falha | 1×, 2×, 4× até o máximo | Primeira falha mantém 1×; após sucesso, contador volta a zero no futuro scheduler. |
| Sobreposição de ciclos | Proibida | Scheduler sintético reserva UUID da fonte dentro do processo; não há lock entre processos. |

**Implementado em `SENT-01`:** [`PollingPolicy`](../../server/app/sentinel/polling.py) valida parâmetros finitos e calcula, sem efeitos externos, o atraso após um ciclo. O chamador informa o número de falhas consecutivas e uma amostra de jitter entre 0 e 1; o fator é `0,9 + 0,2 × amostra`. A base é `intervalo × 2^(falhas − 1)` para falhas positivas, limitada a 300 s; sucesso usa o intervalo base. O resultado com jitter é limitado a 15–300 s, inclusive nos extremos. O primeiro agendamento, geração aleatória e persistência do contador não são implementados por essa política.

**Scheduler sintético (`SENT-02`):** `SyntheticScheduler` executa `list_assets` do `MockAdapter` periodicamente, com primeiro ciclo imediato, timeout da política, jitter e backoff após o término de cada ciclo. Ele reserva o UUID da fonte dentro de um único processo e não permite sobreposição da mesma fonte identificada por esse UUID, mesmo após timeout. IDs diferentes, inclusive quando apontam para a mesma origem, e processos diferentes não são coordenados: não executar múltiplos processos sobre a mesma fonte. Uma falha de autenticação encerra o worker; encerramento não reinicia a instância. Após uma leitura bloqueada expirar, a reserva permanece até a chamada realmente terminar. O executor limita a espera, mas não cancela a thread bloqueada e ela pode impedir a saída limpa do processo. A parada do worker **não** garante fim da chamada do adaptador.

O scheduler só lê fixtures em memória e descarta o resultado; não alimenta o banco, métricas ou incidentes e não inicia com a API. Registra sucesso, falha e pausa sem payload, credenciais ou identificador de fonte. `health_snapshot()` expõe apenas na instância contadores voláteis de ciclos concluídos, sucessos, falhas, falhas consecutivas, último erro categorizado, hora de conclusão e pausa por autenticação. Não é endpoint nem dado persistido; duração, atraso de amostras e saúde operacional do coletor continuam pendentes (`SENT-10`).

## 4. Métricas canônicas

| Métrica | Unidade | Tipo | Fonte esperada | Validade |
|:--|:--|:--|:--|:--|
| `cpu` | `percent` | gauge | equipamento | 0–100 |
| `memory` | `percent` | gauge | equipamento | 0–100 |
| `uptime` | `seconds` | contador crescente | equipamento | ≥ 0 |
| `latency` | `milliseconds` | gauge | sonda contra alvo documentado | ≥ 0 |
| `packet_loss` | `percent` | gauge | sonda contra alvo documentado | 0–100 |

Regras:

- O modelo `MetricSample` do adaptador valida os nomes e as unidades canônicas usando `app/core/metric_definitions.py`, rejeita valores não numéricos, booleanos, não finitos ou fora das faixas e normaliza timestamps com fuso para UTC. O `AdapterRunner` revalida cada amostra e rejeita a resposta inteira como `AdapterDataError` se alguma for inválida; não registra os dados recebidos. O mock usa o mesmo modelo ao carregar fixtures. Isso não revalida dados já armazenados no SQLite nem implementa ingestão periódica (`SENT-11`).
- Nome e unidade canônicos vêm do contrato; tradução de formato e unidade de fornecedor permanece em `ADP-07`, ainda não implementada. Não há conversão automática de unidades.
- Valor fora da faixa de validade é **rejeitado**, não aparado para o limite.
- `uptime` é contador: queda indica reinício. Não é somado nem promediado.
- Sondas futuras de `latency` e `packet_loss` devem exigir alvo documentado antes de coletar. Não há sonda nem validação de alvo implementada; fixtures sintéticas já contêm essas métricas.
- Ausência de amostra é `null`. **Nunca** preencher com `0` nem repetir o último valor.

### Estado do ativo derivado da telemetria

| Situação | `status` do ativo |
|:--|:--|
| Amostra recente dentro do limiar | `healthy` |
| Amostra recente acima do limiar de degradação | `degraded` |
| Falha de coleta persistente ou sonda indicando queda | `down` |
| Sem amostra dentro da janela de frescor | `unknown` |

A janela de frescor inicial é **3× o intervalo** da fonte. Sem dado, o estado é `unknown` — jamais `healthy` por omissão.

## 5. Agregação e retenção

| Camada | Dados | Retenção inicial |
|:--|:--|:--|
| Bruta | Amostras como coletadas | 7 dias |
| Rollup (futuro) | Média/mín/máx por 5 min | Fora do MVP |

Regras:

- Média de percentual só é exibida como média; **p95 não é média de p95**.
- `latest` usa `ORDER BY captured_at DESC LIMIT 1` por métrica, nunca `MAX(value)`.
- Retenção não executa em request: existe comando **manual** experimental, com simulação por padrão. Agendamento automático permanece pendente.
- Quando aplicada, a exclusão de amostras é física; histórico de incidentes é preservado.

**Implementado em `SENT-04`:** consulta por janela já existe na API. A partir de `server/`, `../.venv/bin/python -m app.sentinel.retention` simula retenção de sete dias no SQLite configurado; `--days N` aceita 7–3650. `--apply` confirma exclusão permanente das amostras com `captured_at` anterior ao corte e registra auditoria na mesma transação. Não há backup automático nem agendamento; confira o banco, a simulação e o backup antes de aplicar. Use apenas ambientes descartáveis durante avaliação.

### Dimensionamento do MVP

Estimativa para 10 ativos × 5 métricas a cada 60 s:

- 10 × 5 × 1.440 = **72.000 amostras/dia**.
- 7 dias ≈ **504.000 linhas**.
- SQLite atende com folga nessa faixa; o índice `(asset_id, metric, captured_at)` é obrigatório.

## 6. Eventos e incidentes

### Eventos

| Tipo | Origem | Exemplo |
|:--|:--|:--|
| `opened` | Regra de alerta | “Latência acima de 100 ms por 3 ciclos.” |
| `acknowledged` | Operador | Triagem iniciada. |
| `resolved` | Operador ou regra de recuperação | Métrica voltou ao normal. |
| `note` | Operador | Observação sem PII. |

Eventos são **append-only**. Correção de texto gera novo evento; não se edita o passado.

### Ciclo de vida do incidente

```text
open ──► acknowledged ──► resolved
  │                            ▲
  └──────────────► resolved ───┘
```

- `resolved` é final; reabertura cria **novo** incidente ligado ao anterior.
- Transição inválida retorna `409` (`CON-05`).
- `PATCH /incidents/{id}` é exclusivo de `admin`; o app do MVP só lê.

### Regras de alerta

| Elemento | Decisão |
|:--|:--|
| Limiar | Valor + operador (`>`, `<`, `>=`, `<=`). |
| Duração | Nº de ciclos consecutivos acima do limiar antes de abrir. |
| Histerese | Limiar de recuperação diferente do de abertura. |
| Deduplicação | Chave `(asset_id, metric, regra)` impede incidente duplicado enquanto aberto. |
| Severidade | Mapa fixo por regra: `critical`, `high`, `medium`, `low`. |
| Silenciamento | Janela com início/fim e autor; suprime notificação, não o registro. |

Regra inicial do MVP sintético:

| Métrica | Abre quando | Resolve quando | Severidade |
|:--|:--|:--|:--|
| `cpu` | ≥ 90% por 3 ciclos | < 80% por 3 ciclos | `high` |
| `memory` | ≥ 90% por 3 ciclos | < 85% por 3 ciclos | `medium` |
| `latency` | ≥ 100 ms por 3 ciclos | < 60 ms por 3 ciclos | `high` |
| `packet_loss` | ≥ 5% por 3 ciclos | < 1% por 3 ciclos | `critical` |

Os números são hipóteses configuráveis, não promessas de produção.

**Implementação parcial de `SENT-05`:** `app/sentinel/rules.py` avalia essas quatro regras como função pura, com três amostras consecutivas e histerese. Amostras ausentes quebram a sequência sem resolver o estado; dados repetidos ou fora de ordem são recusados. A função devolve transições em memória, mas não é integrada ao scheduler, não cria incidentes e não persiste estado. Limiares são constantes no código, não configuração de usuário. A integração e a operação contínua ainda estão pendentes.

**Implementação parcial de `SENT-06`:** `app/sentinel/silencing.py` calcula, em memória e por chave isolada pelo chamador, se uma abertura deve ser notificada. Repetições de abertura são suprimidas até resolução; um snooze ativo suprime notificação sem alterar a transição. Aberturas suprimidas não são reenviadas ao expirar o snooze. Não há gravação de snooze, autor, transações, API ou envio: o estado em memória não garante deduplicação entre processos ou reinicializações.

## 7. Falhas e observabilidade

| Falha | Comportamento |
|:--|:--|
| Fonte indisponível | Ciclo falha, próximo tenta com backoff; ativo pode ir a `down`/`unknown`. |
| Credencial inválida | Erro categorizado, sem vazar segredo; coleta pausa e alerta operacional. |
| Dado inválido | Amostra rejeitada com contador de erro; não derruba o ciclo inteiro. |
| Banco indisponível | Readiness vai a `503`; API de leitura responde erro padronizado. |
| Atraso de coleta | `received_at - captured_at` vira métrica do coletor (`SENT-10`). |

O Core expõe a saúde do coletor como telemetria interna, separada das métricas dos ativos monitorados.

## 8. Segurança e privacidade

- Amostras guardam número, unidade, tempo e IDs — **nunca** payload bruto do fornecedor.
- MACs e IPs no MVP são sintéticos (`192.0.2.0/24`, `2001:db8::/32`).
- Eventos não contêm senha, token, chave ou conteúdo de configuração.
- Logs usam `trace_id` e IDs, não PII.
- Telemetria de cliente real só entra com autorização documentada (`ADP-10`).

## 9. Fora de escopo deste documento

| Item | Motivo |
|:--|:--|
| Streaming/event bus (Kafka, NATS) | Complexidade não se paga no MVP mono-host. |
| Downsampling contínuo | Só faz sentido com volume real (`SENT-04`). |
| Alertas preditivos | Sem base histórica suficiente. |
| Escrita em equipamentos | Fora do MVP (`SCOPE.md`). |

## 10. Decisões e pendências

| Decisão | Estado |
|:--|:--|
| Polling em vez de streaming | Decidido para o MVP. |
| `captured_at` ordena a série | Decidido. |
| Sem interpolação de dado ausente | Decidido. |
| Retenção bruta de 7 dias | Comando manual experimental, configurável por execução; agendamento ainda não existe. |
| Rollup de 5 min | Adiado para M3. |

| Pendência | Tarefa |
|:--|:--|
| Integrar scheduler ao ciclo de vida do Core, persistir dados e coordenar processos antes de fontes reais | `SENT-11` |
| Normalizar métricas por fornecedor | `ADP-07` |
| Regras e deduplicação | `SENT-05`, `SENT-06` |
| Fixtures normal/degradado/falha | `SENT-08` |
| Testes de regra | `SENT-09` |

## Documentos relacionados

- [Modelo de dados](DATA-MODEL.md)
- [Contratos da API](../../contracts/README.md)
- [Arquitetura C4](README.md)
- [Requisitos não funcionais](../product/NON-FUNCTIONAL.md)
- [Backlog](../TODO.md)

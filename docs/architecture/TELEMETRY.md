> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Arquitetura](README.md) · [Modelo de dados](DATA-MODEL.md) · [Contratos](../../contracts/README.md) · [Backlog](../TODO.md) · [Glossário](../GLOSSARY.md)

# 📈 NETRA · Estratégia de eventos e telemetria

Como métricas, eventos e incidentes se relacionam no MVP. Este documento fecha o modelo que o contrato (`CON-03`, `CON-04`) e o Sentinel (`SENT-01..10`) devem seguir.

> [!IMPORTANT]
> Estado: **planejado**. Nenhum coletor existe ainda. O MVP trabalha com dados sintéticos (`source = mock`); leitura real de pfSense/UniFi entra em M3.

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
| Chave natural | `(asset_id, metric, captured_at, source)` | Garante idempotência em reingestão. |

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
| Timeout por leitura | 10 s | Falha isolada não trava o ciclo. |
| Jitter | ±10% | Evita rajadas sincronizadas. |
| Backoff em falha | 1×, 2×, 4× até o máximo | Volta ao normal após sucesso. |
| Sobreposição de ciclos | Proibida | Um lock por fonte (`SENT-02`). |

Cada ciclo registra: início, fim, fonte, resultado, quantidade de amostras e erro categorizado. Isso alimenta a saúde do coletor (`SENT-10`).

## 4. Métricas canônicas

| Métrica | Unidade | Tipo | Fonte esperada | Validade |
|:--|:--|:--|:--|:--|
| `cpu` | `percent` | gauge | equipamento | 0–100 |
| `memory` | `percent` | gauge | equipamento | 0–100 |
| `uptime` | `seconds` | contador crescente | equipamento | ≥ 0 |
| `latency` | `milliseconds` | gauge | sonda contra alvo documentado | ≥ 0 |
| `packet_loss` | `percent` | gauge | sonda contra alvo documentado | 0–100 |

Regras:

- Nome e unidade canônicos vêm do contrato; o adaptador traduz o formato do fornecedor (`ADP-07`).
- Valor fora da faixa de validade é **rejeitado**, não aparado para o limite.
- `uptime` é contador: queda indica reinício. Não é somado nem promediado.
- `latency` e `packet_loss` exigem alvo documentado (`SENT-01`); sem alvo, a métrica não é coletada.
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
- Retenção é uma tarefa agendada (`SENT-04`), não um `DELETE` em request.
- Exclusão é física para telemetria; histórico de incidentes é preservado.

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
| Retenção bruta de 7 dias | Inicial, ajustável em `SENT-04`. |
| Rollup de 5 min | Adiado para M3. |

| Pendência | Tarefa |
|:--|:--|
| Implementar coleta e scheduler | `SENT-01`, `SENT-02` |
| Normalizar métricas por fornecedor | `SENT-03`, `ADP-07` |
| Regras e deduplicação | `SENT-05`, `SENT-06` |
| Fixtures normal/degradado/falha | `SENT-08` |
| Testes de regra | `SENT-09` |

## Documentos relacionados

- [Modelo de dados](DATA-MODEL.md)
- [Contratos da API](../../contracts/README.md)
- [Arquitetura C4](README.md)
- [Requisitos não funcionais](../product/NON-FUNCTIONAL.md)
- [Backlog](../TODO.md)

> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/README.md) · [Modelo de dados](https://github.com/DevFalconszz/netra/blob/main/docs/architecture/DATA-MODEL.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md)

# ADR 0005 — Adaptadores somente leitura com modelo canônico

- **Status:** Aceito
- **Data:** 2026-12-07
- **Decisão relacionada:** `ARCH-06`, `ADP-01`, `ADP-02`, `ADP-07`

## Contexto

O NETRA precisa suportar pfSense, UniFi e, futuramente, outros fornecedores. Cada API tem formato, autenticação e semântica próprios. Se o Core ou o app consumirem o formato bruto, qualquer mudança de fornecedor vira uma mudança em todo o sistema.

O MVP começa com dados sintéticos e precisa provar que o contrato de adaptador funciona antes de tocar em equipamento real.

## Decisão

Definir uma **interface única de adaptador somente leitura** e um **modelo canônico** de saída. O Core conversa apenas com a interface; o fornecedor fica isolado na implementação.

### Interface mínima

Implementada em [`server/app/adapters/contracts.py`](../../server/app/adapters/contracts.py) (`ADP-01`). Cada chamada exige `timeout_seconds` nomeado. O executor de `ADP-08` limita a espera e retries, mas não interrompe uma thread bloqueada; adaptadores reais devem aplicar timeout na própria E/S. Os modelos tipados são fronteiras internas e não implementam comunicação com equipamentos.

```text
health() -> AdapterHealth
list_assets() -> list[Asset]
get_asset(asset_id) -> Asset | None
read_metrics(asset_id, since, until) -> list[MetricSample]
list_incidents() -> list[Incident]
capabilities() -> AdapterCapabilities
```

### Regras

| Regra | Decisão |
|:--|:--|
| Operações | Somente leitura; nenhum método de escrita no MVP. |
| Tipos | Modelos canônicos (`ASSET`, `INTERFACE`, `SERVICE`, `METRIC_SAMPLE`, `INCIDENT`). |
| Tipos do fornecedor | Não atravessam a fronteira do adaptador. |
| Erros | Taxonomia fechada: `unavailable`, `auth`, `timeout`, `data`, `unsupported`. |
| Timeout | Obrigatório por chamada; sem espera indefinida. |
| Retry | Limitado e com backoff; nunca mascarar falha permanente. |
| Credenciais | Injetadas em runtime; nunca persistidas em claro no repositório. |
| Capacidades | O adaptador declara o que suporta; o Core não presume. |
| Fixtures | Respostas sanitizadas e versionadas por fornecedor. |
| Escrita | Fora do contrato. Ações futuras terão interface separada e aprovação. |

### Taxonomia de erro

| Erro | Significado | Efeito no Core |
|:--|:--|:--|
| `AdapterUnavailable` | Equipamento inacessível. | Ativo fica `unknown`; incidente de conectividade. |
| `AdapterAuthError` | Credencial inválida ou expirada. | Alerta operacional; sem retry infinito. |
| `AdapterTimeout` | Tempo esgotado. | Retry limitado e registro. |
| `AdapterDataError` | Resposta inesperada ou inválida. | Descarta amostra; registra erro. |
| `AdapterUnsupported` | Operação não suportada. | Capability marcada como indisponível. |

## Consequências

**Positivas**

- App e Core não dependem de fornecedor.
- Mock e real são intercambiáveis nos testes.
- Adicionar fornecedor não reescreve o núcleo.
- Falha de um adapter não derruba os demais.

**Negativas**

- Normalização exige manutenção por fornecedor.
- Alguns dados específicos podem ser perdidos no modelo canônico.
- Fixtures precisam ser atualizadas quando a API muda.
- Abstração prematura é um risco; mitigada por começar com mock + um fornecedor real.

## Alternativas consideradas

| Alternativa | Por que não |
|:--|:--|
| **Consumir API do fornecedor direto no Core** | Acoplamento e explosão de mudanças. |
| **Um microserviço por fornecedor** | Operação pesada para o MVP. |
| **Plugin dinâmico em runtime** | Complexidade e superfície de segurança desnecessárias. |
| **Modelo por fornecedor no app** | App precisaria conhecer cada API; inviável. |

## Contrato de qualidade

- Todo adapter tem fixtures e testes sem equipamento (`ADP-09`).
- Todo adapter declara versão mínima suportada (`ADP-11`).
- Nenhum adapter loga credencial ou payload sensível.
- Um adapter quebrado não impede leitura dos demais.

## Critérios de revisão

Reavaliar se:

- um fornecedor exigir operação de escrita para leitura;
- o modelo canônico não representar dados essenciais;
- o número de fornecedores justificar plugins;
- o tempo de coleta exigir paralelismo dedicado.

> Implementação: `ADP-01` (interface), `ADP-02` (mock), `ADP-03/04` (reais), `ADP-07` (normalização), `ADP-08` (erros).

> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Contratos](../README.md) · [Modelo de dados](../../docs/architecture/DATA-MODEL.md) · [Telemetria](../../docs/architecture/TELEMETRY.md) · [Backlog](../../docs/TODO.md)

# 🧪 NETRA · Fixtures sintéticas do MVP

Dataset determinístico para Core, app e testes. **Nenhum dado real**: nomes, MACs, IPs e incidentes são fictícios.

> [!IMPORTANT]
> Estado: **consumidas pelo seed do Core** (`CORE-07`) e pelo adaptador mock (`ADP-02`); ainda não alimentam uma API de inventário ou scheduler. Elas seguem o contrato v0 e o modelo de dados.

## Arquivos

| Arquivo | Conteúdo |
|:--|:--|
| `manifest.json` | Versão, cenários e mapa dos arquivos. |
| `sites.json` | Um site sintético. |
| `assets.json` | Quatro ativos, um por cenário. |
| `interfaces.json` | Interfaces e VLANs fictícias. |
| `services.json` | Serviços e estados. |
| `metric-samples.json` | Amostras curtas, em UTC. |
| `incidents.json` | Incidentes com linha do tempo aninhada. |
| `users.json` | Operadores fictícios; hashes **não** são credenciais válidas. |

## Cenários

| Cenário | Ativo | O que demonstra |
|:--|:--|:--|
| `healthy` | `FW-EDGE-01` | Métricas dentro do normal. |
| `degraded` | `SW-CORE-01` | CPU e latência altas, incidente reconhecido. |
| `down` | `AP-LOBBY-01` | Perda de pacotes, interface down, incidente crítico. |
| `unknown` | `SRV-NAS-01` | Sem telemetria; estado nunca inferido como saudável. |

## Convenções

- IDs são UUID v4 fixos; reexecutar a validação não muda o dataset.
- Timestamps são UTC em ISO 8601, terminando em `Z`.
- IPs usam apenas `192.0.2.0/24` (RFC 5737) — nenhum IP real.
- MACs usam prefixo local `02:00:5e:...` — sintéticos.
- `value` de CPU, memória e perda de pacotes fica em 0–100.
- Incidente `resolved` existe para exercitar histórico e filtros.

## Validar

```bash
python3 contracts/fixtures/validate.py
```

O validador checa IDs, referências, enums, unidades, faixas e cobertura dos cenários, sem dependências externas.

## Como consumir

| Consumidor | Tarefa |
|:--|:--|
| Seed do banco | `CORE-07` |
| Repositórios read-only | `CORE-06` |
| Testes de API | `CORE-08..10`, `CON-09` |
| Fixtures de telemetria | `SENT-08` |

Regra: se o contrato mudar, as fixtures e o validador mudam na **mesma** entrega.

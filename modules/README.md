> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA Modules

Adaptadores versionados para equipamentos autorizados, inicialmente com mocks; futuras integrações pfSense e UniFi sujeitas a validação.

## Interface de leitura (`ADP-01`)

A interface Python está em [`server/app/adapters/contracts.py`](../server/app/adapters/contracts.py), conforme [ADR 0005](../docs/adr/0005-adaptadores-read-only.md). Ela define `health`, `capabilities`, `list_assets`, `get_asset`, `read_metrics` e `list_incidents`, com modelos canônicos tipados e sem operações de escrita. IDs usam UUID, timestamps exigem fuso explícito e campos desconhecidos são rejeitados. `get_asset` retorna `None` quando ausente; capacidade não suportada deve gerar `AdapterUnsupported`, não uma lista vazia inventada.

Erros têm mensagens fixas e códigos `unavailable`, `auth`, `timeout`, `data` e `unsupported`; implementações não devem registrar exceções ou payloads brutos que possam conter segredos. `timeout_seconds` é obrigatório em cada método; cada implementação deve validá-lo e aplicá-lo à E/S. O contrato, por si só, **não aplica timeout, retry ou isolamento**: esses controles pertencem a `ADP-08`. Janelas de métricas devem ser UTC, inclusivas e ordenadas (`since <= until`), verificadas por cada implementação.

Validação: `cd server && ../.venv/bin/pytest tests/test_adapter_contracts.py`. O adaptador de teste é apenas um dublê em memória. O mock reproduzível `ADP-02`, normalização por fornecedor `ADP-07` e integrações reais ainda não foram implementados; nenhum equipamento é acessado por esta interface.

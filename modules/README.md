> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA Modules

Adaptadores versionados para equipamentos autorizados. O mock sintético descrito abaixo vive em `server/app/adapters/`; a leitura de pfSense e UniFi vive em `server/app/integrations/` ([guia](../docs/operations/INTEGRACOES.md)), com validação real parcial.

A política de polling (`SENT-01`) e o scheduler sintético experimental (`SENT-02`) ficam em [`server/app/sentinel/`](../server/app/sentinel/). Para executar a demonstração opt-in, a partir de `server/`, use `../.venv/bin/python -m app.sentinel.demo` e interrompa com Ctrl+C. Ela lê apenas `list_assets` do mock, não persiste resultados nem inicia com a API. O lock é por UUID e apenas no processo; processos ou IDs diferentes não são coordenados. O timeout não cancela uma thread bloqueada. Veja a [estratégia de telemetria](../docs/architecture/TELEMETRY.md).

## Interface de leitura (`ADP-01`)

A interface Python está em [`server/app/adapters/contracts.py`](../server/app/adapters/contracts.py), conforme [ADR 0005](../docs/adr/0005-adaptadores-read-only.md). Ela define `health`, `capabilities`, `list_assets`, `get_asset`, `read_metrics` e `list_incidents`, com modelos canônicos tipados e sem operações de escrita. IDs usam UUID, timestamps exigem fuso explícito e campos desconhecidos são rejeitados. `get_asset` retorna `None` quando ausente; capacidade não suportada deve gerar `AdapterUnsupported`, não uma lista vazia inventada.

As amostras de métricas validam nome, unidade e faixa canônicos e normalizam o horário para UTC (`SENT-03`). O executor revalida a resposta inteira e retorna `AdapterDataError` se uma amostra for inválida. A tradução de unidades ou nomes específicos de fornecedores ainda não existe (`ADP-07`).

Erros têm mensagens fixas e códigos `unavailable`, `auth`, `timeout`, `data` e `unsupported`; implementações não devem registrar exceções ou payloads brutos que possam conter segredos. `timeout_seconds` é obrigatório em cada método; cada implementação deve validá-lo e aplicá-lo à E/S. O contrato, por si só, não aplica timeout ou retry: use o executor abaixo. Janelas de métricas devem ser UTC, inclusivas e ordenadas (`since <= until`), verificadas por cada implementação.

## Executor de leituras (`ADP-08`)

[`AdapterRunner`](../server/app/adapters/runner.py) aceita somente os métodos de leitura da interface, valida o tipo canônico das respostas e limita a espera total do chamador. Por padrão, faz até duas tentativas; é possível configurar de uma a três. Apenas `AdapterUnavailable` concluído é repetido, com backoff exponencial limitado pelo orçamento total. Erros de autenticação, dados e capacidade não são repetidos; exceções inesperadas são convertidas em `AdapterDataError` sem expor mensagem ou payload. Eventos de sucesso, retry, falha e timeout são emitidos no logger estruturado sem credenciais nem respostas do fornecedor.

Cada instância do executor deve pertencer a **uma fonte** e ser reutilizada para serializar suas chamadas. Após timeout, o chamador recebe `AdapterTimeout`, mas uma thread bloqueada não pode ser interrompida pelo Python: o executor mantém aquela fonte ocupada até a thread terminar e não repete a chamada expirada. Uma fonte diferente, com outro executor, continua atendendo. `close()` não termina uma chamada já em andamento e uma thread que nunca retorna pode impedir o encerramento limpo do processo. Não há registro global que impeça criar dois executores para a mesma fonte: essa coordenação pertence ao futuro scheduler. Futuros adaptadores reais devem aplicar timeout de conexão e leitura na própria biblioteca de rede; isolamento forte de processo e validação em laboratório continuam pendentes (`QA-10`).

## Adaptador mock (`ADP-02`)

[`MockAdapter`](../server/app/adapters/mock.py) carrega uma vez as [fixtures sintéticas v1](../contracts/fixtures/README.md), sem conexão de rede ou banco. Expõe ativos com interfaces e serviços, amostras por janela UTC inclusiva e incidentes. Respostas são ordenadas de forma determinística; ativo ausente retorna `None` e janela sem amostras retorna lista vazia. A interface atual de `Incident` não inclui a linha do tempo; os eventos aninhados das fixtures não são retornados pelo mock.

`health=ok` indica somente que o snapshot local foi carregado; não afirma disponibilidade de equipamentos. A construção rejeita arquivos inválidos com `AdapterDataError` sem expor seu conteúdo ou caminho; o carregamento de arquivos na construção não passa pelo executor. Os dados têm timestamps fixos e não representam telemetria atual. O comando local `app.mock_inventory` usa o executor para importar ativos para o banco do Core, consultáveis pela API após autenticação (`QA-03`); não há coleta automática nem scheduler.

Validação: `cd server && ../.venv/bin/pytest tests/test_adapter_contracts.py tests/test_mock_adapter.py tests/test_adapter_runner.py tests/test_mock_integration.py`. Normalização por fornecedor (`ADP-07`) ainda não foi implementada.

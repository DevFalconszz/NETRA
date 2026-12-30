> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [ADRs](README.md) · [Guia de integrações](../development/ADAPTERS.md) · [Backlog](../TODO.md)

# ADR 0012 — Registro de integrações: sistemas novos sem mudar o núcleo

- **Status:** Aceito (pedido do mantenedor em 2026-12-30: deixar o projeto aberto a implementações por sistema, com o Core no controle)
- **Data:** 2026-12-30
- **Decisão relacionada:** `ADP-17`, [ADR 0007](0007-master-client.md), [ADR 0009](0009-identidade-core-fixacao-chave.md)

## Contexto

pfSense e UniFi estavam "embutidos" em vários pontos (cofre, conexão, serviço, rotas da Central, terminal). Cada sistema novo exigiria editar o núcleo em 6 lugares, o que torna a revisão arriscada e afasta contribuidores. Ao mesmo tempo, a segurança (credenciais, identidade, somente leitura, ações controladas) não pode depender de cada autor acertar.

## Decisão

1. Cada sistema é uma `IntegrationSpec` (`server/app/integrations/registry.py`): cliente somente leitura, adaptador (`detect`/`overview`), resumo e relatório de compatibilidade, mais capacidades (`clients`, `local_account`, `actions`, `core_api`).
2. pfSense e UniFi são registrados em `builtin.py` pelo **mesmo mecanismo** que um terceiro usaria; o Core (cofre, serviço, Central, terminal, CLI) só conhece o registro.
3. Contribuições entram em `server/app/integrations/contrib/` e são carregadas na partida; um módulo defeituoso é isolado e registrado no log. **Só módulos versionados no repositório** são carregados (nada de código de pastas ou pacotes externos em tempo de execução).
4. O `kind` é estável e validado (minúsculas, `_`, ≤ 30, não termina em `-actions`); não se sobrescreve integração existente.
5. **Escrita fica fora do adaptador.** Ações pertencem ao motor de ações, com catálogo, camadas de risco, chave separada, senha, limites e auditoria. Uma integração só declara `actions=True` quando o catálogo tiver entradas para ela.
6. O contrato de qualidade é **executável**: `tests/adapter_contract.py` verifica identidade fixada, credencial recusada, cliente sem escrita, ausência de segredo/MAC na saída, cache e isolamento de falhas, e é obrigatório no PR.
7. As rotas tipadas do contrato OpenAPI continuam restritas aos sistemas embutidos (`core_api=True`) até existir o modelo canônico (`ADP-07`).

## Consequências

**Positivas:** adicionar um sistema é um módulo + um teste; o Core aplica as mesmas garantias a todos; revisão focada; o exemplo é testado e não apodrece.

**Negativas / riscos:** o app Android ainda não exibe sistemas além de pfSense e UniFi; contribuidores executam código no Core (por isso só entra por PR revisado); o contrato ainda não cobre integrações de escrita de terceiros.

**Pendências:** modelo canônico de dados (`ADP-07`), exibição genérica no app, catálogo de ações por integração e a **licença** do projeto (decisão do mantenedor) antes de aceitar contribuições externas.

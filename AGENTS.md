> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA — Instruções para agentes de IA

Antes de alterar o projeto, leia README.md, docs/PROJECT.md, ROADMAP.md e SECURITY.md.

- Diferencie **planejado**, **implementado** e **validado**.
- Priorize Android leve e backend modular; documente decisões.
- Defina contratos versionados, testes e critérios de aceitação.
- Nunca publique tokens, senhas, IPs públicos reais, MACs reais ou diagramas internos sensíveis.
- Teste com mocks e dados sintéticos; só opere equipamentos com autorização explícita.
- O MVP é **somente leitura**.
- Futuras ações remotas exigem autenticação forte, autorização granular, auditoria, aprovação explícita, limites, timeout e procedimentos de reversão.
- Não implemente comandos arbitrários, bypass de autenticação nem operações destrutivas.
- Preserve docs/network-site-template como modelo genérico com valores DEFAULT. Para redes reais, trabalhe em armazenamento privado.
- Em cada mudança, relate testes executados e riscos remanescentes.

## Backlog e execução

- Toda tarefa executada deve referenciar um ID do [backlog](docs/TODO.md) (ex.: `CORE-01`, `SEC-04`).
- Ao concluir, atualize o status no backlog **e** registre a evidência que sustenta a conclusão.
- Uma tarefa só vira ✅ quando cumpre a [definição de pronto](docs/PLAN.md#6-definição-de-pronto-global).
- Mudou o escopo? Atualize [PLAN.md](docs/PLAN.md), [TODO.md](docs/TODO.md) e, se visível, o `CHANGELOG`.
- Decisão relevante? Registre um ADR em [docs/adr](docs/adr/README.md).
- Não marque tarefas como concluídas por documentação parcial: documentação e implementação são entregas distintas.
- Termo novo? Adicione ao [glossário](docs/GLOSSARY.md) na mesma mudança.
- Novo sistema? Use o registro de integrações ([guia](docs/development/ADAPTERS.md)): somente leitura, kit de contrato (`server/tests/adapter_contract.py`) e dados sintéticos; ações só pelo motor de ações.

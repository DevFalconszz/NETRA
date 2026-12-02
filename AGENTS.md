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

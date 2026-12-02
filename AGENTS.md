<!-- NETRA:NAV:START -->
> [!TIP]
> **🧭 NETRA · Central de navegação**
>
> | Explorar | Documentar | Planejar | Padrões |
> |:---|:---|:---|:---|
> | [🏠 Início](https://github.com/DevFalconszz/netra/blob/main/README.md) | [🌐 Pitch](https://devfalconszz.github.io/netra/) | [📚 Docs](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) | [🏗️ Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) |
> | [🧭 Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) | [🗺️ Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) | [🧠 Agentes](https://github.com/DevFalconszz/netra/blob/main/AGENTS.md) | [🛡️ Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md) |
> | [🎨 Marca](https://github.com/DevFalconszz/netra/blob/main/docs/branding/IDENTITY.md) | [🤝 Contribuir](https://github.com/DevFalconszz/netra/blob/main/CONTRIBUTING.md) | [📄 Histórico](https://github.com/DevFalconszz/netra/blob/main/CHANGELOG.md) | [🚀 Publicar Pages](https://github.com/DevFalconszz/netra/blob/main/docs/PAGES.md) |
<!-- NETRA:NAV:END -->

<!-- NETRA:NAV:START -->
> [!TIP]
> **🧭 NETRA · Central de navegação** — [Retornar ao índice](https://github.com/DevFalconszz/netra/blob/main/docs/README.md)
>
> | Explorar | Documentar | Planejar | Padrões |
> |:---|:---|:---|:---|
> | [🏠 Início](https://github.com/DevFalconszz/netra/blob/main/README.md) | [🌐 Pitch](https://devfalconszz.github.io/netra/) | [📚 Docs](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) | [🏗️ Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) |
> | [🧭 Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) | [🗺️ Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) | [🧠 Agentes](https://github.com/DevFalconszz/netra/blob/main/AGENTS.md) | [🛡️ Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md) |
> | [🎨 Marca](https://github.com/DevFalconszz/netra/blob/main/docs/branding/IDENTITY.md) | [🤝 Contribuir](https://github.com/DevFalconszz/netra/blob/main/CONTRIBUTING.md) | [📄 Histórico](https://github.com/DevFalconszz/netra/blob/main/CHANGELOG.md) | [🚀 Publicar Pages](https://github.com/DevFalconszz/netra/blob/main/docs/PAGES.md) |
<!-- NETRA:NAV:END -->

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

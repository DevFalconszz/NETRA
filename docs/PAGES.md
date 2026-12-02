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

# Publicação do site NETRA no GitHub Pages

O site está em `docs/index.html`, com `docs/styles.css`, `docs/app.js` e recursos de `docs/assets/`.

## Habilitar
1. No repositório, vá em **Settings → Pages**.
2. Em **Build and deployment**, escolha **Deploy from a branch**.
3. Escolha a branch **main** e a pasta **/docs**.
4. Clique em **Save**.
5. Acompanhe o deployment em Actions/Pages e verifique a URL exibida na própria configuração.

URL esperada **após ativação**: https://devfalconszz.github.io/netra/

## Desenvolvimento e testes locais
Abra `docs/index.html` em navegador moderno. Para servir localmente, use um servidor HTTP estático apontando para `docs/`. Não há dependências de pacotes nem scripts externos.

## Checklist de qualidade
- Página responsiva; navegação mobile; foco acessível; respeito a movimento reduzido.
- Sem formulários que coletam dados e sem métricas inventadas.
- Links do GitHub devem apontar para documentos existentes.
- `docs/.nojekyll` evita transformação Jekyll de arquivos estáticos.

**Atenção:** adicionar o arquivo HTML ao repositório não configura automaticamente a publicação do GitHub Pages. O status do deployment precisa ser confirmado nas configurações.

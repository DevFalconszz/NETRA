> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Pitch](PITCH.md) · [Arquitetura](PROJECT.md) · [Segurança](../SECURITY.md)

# Publicação do NETRA no GitHub Pages

## O que já existe
- Site estático em `docs/index.html` com `styles.css`, `app.js` e `docs/assets`.
- Workflow de deploy em [`.github/workflows/deploy-pages.yml`](../.github/workflows/deploy-pages.yml).
- Layout responsivo, arte de marca e página 404.

## Habilitação inicial — uma única vez

1. Abra [**Settings → Pages**](https://github.com/DevFalconszz/netra/settings/pages).
2. Em **Build and deployment → Source**, selecione **GitHub Actions** (não `Deploy from a branch`).
3. Salve, se aparecer o botão.
4. Vá até [**Actions → NETRA — Publish GitHub Pages**](https://github.com/DevFalconszz/netra/actions/workflows/deploy-pages.yml).
5. Clique em **Run workflow**, escolha `main` e confirme.
6. Veja o status do job `deploy` e o URL exibido após conclusão.

**URL esperada (não confundir com deploy confirmado):** https://devfalconszz.github.io/netra/

> [!IMPORTANT]
> A integração de arquivos do GitHub não oferece acesso ao ajuste **Settings → Pages**. Portanto, a publicação efetiva não pode ser afirmada antes de conferir o sucesso do workflow e abrir o endereço.

## Por que GitHub Actions?
O site não tem etapa de build; o workflow testa os arquivos básicos, envia `docs/` como artefato e publica a versão a cada atualização do diretório na branch `main`.

## Se a URL continuar indisponível
- Verifique se **Source = GitHub Actions** em Settings → Pages.
- Verifique se Actions está habilitado e permitido no repositório.
- Consulte logs do workflow para encontrar falhas de Pages ou permissão.
- Confirme que o job `deploy` terminou com sucesso.
- Verifique o endereço mostrado no painel Pages, em vez de assumir o URL.

Não adicione senhas nem dados reais de redes ao site público.

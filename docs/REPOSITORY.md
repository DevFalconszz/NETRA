> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Pitch](PITCH.md) · [Marca](branding/IDENTITY.md) · [Roadmap](../ROADMAP.md)

# Identidade e organização do repositório

## GitHub About — configuração sugerida

**Descrição:**

```text
NETRA — Mobile-first network observability, infrastructure mapping and secure operations platform (concept).
```

**Website:** `https://devfalconszz.github.io/netra/` — adicionar somente após confirmar que o Pages está publicado.

**Topics reais do GitHub** (separados por espaços; máximo de 20):

```text
netra network-monitoring network-observability network-documentation infrastructure-monitoring network-management self-hosted android fastapi telemetry network-topology
```

**Onde aplicar:** repositório → caixa **About** → ícone de engrenagem → Description, Website e Topics → Save changes. Os *topics* são metadados do GitHub; escrever hashtags ou badges no README **não configura** os tópicos de verdade.

## Social preview

- Logo: [assets/netra-logo.svg](../assets/netra-logo.svg)
- Banner: [assets/netra-banner.svg](../assets/netra-banner.svg)
- Imagem social em SVG: [docs/assets/cover.svg](assets/cover.svg)

Para configurar imagem de preview, exporte `cover.svg` em PNG/JPG e selecione em **Settings → General → Social preview**, quando disponível.

## Padronização

- Documentos Markdown usam **um** bloco de navegação curto no início.
- O README concentra a visão geral; [docs/README.md](README.md) faz o índice detalhado.
- A pasta `docs/network-site-template` contém modelos genéricos com `DEFAULT`.
- CSS e animações são exclusivos da landing page; GitHub não executa CSS/JS customizados no README.
- Não trate recursos planejados como funcionais.

## GitHub Pages

Existe automação em [deploy-pages.yml](../.github/workflows/deploy-pages.yml). Para ativar, selecione **Settings → Pages → Source: GitHub Actions**, e depois acione o workflow. Ver [PAGES.md](PAGES.md).

## Limitações da integração

A conexão atual permite editar arquivos e criar issues, mas **não possui operação para editar diretamente About/Topics ou habilitar Pages em Settings**. Essas duas configurações administrativas precisam de uma ação no painel GitHub.

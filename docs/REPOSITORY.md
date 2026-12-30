> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Pitch](PITCH.md) · [Marca](branding/IDENTITY.md) · [Roadmap](../ROADMAP.md)

# Identidade e organização do repositório

Este documento registra a **personalização aplicada** ao repositório no GitHub e como mantê-la.

## About — configuração atual

| Campo | Valor aplicado |
|:--|:--|
| **Description** | `NETRA — Mobile-first, self-hosted network observability, documentation and secure operations platform. Concept in progress.` |
| **Website** | https://devfalconszz.github.io/NETRA/ |
| **Topics** | 16 tópicos (lista abaixo) |
| **Social preview** | Ainda manual (só pela interface web) — envie `assets/netra-social.png` (1280×640) |

### Topics reais

```text
netra network-monitoring network-observability network-documentation
infrastructure-monitoring network-management self-hosted android kotlin
fastapi python telemetry network-topology homelab devops observability
```

> [!IMPORTANT]
> Topics são metadados do GitHub. Escrever hashtags ou badges no README **não configura** os tópicos de verdade. A lista acima foi aplicada via API em 2 de dezembro de 2026.

### Como alterar

No painel: **repositório → About (engrenagem) → Description / Website / Topics → Save changes**.

Via GitHub CLI:

```bash
gh repo edit DevFalconszz/netra \
  --description "NETRA — Mobile-first, self-hosted network observability, documentation and secure operations platform. Concept in progress." \
  --homepage "https://devfalconszz.github.io/NETRA/" \
  --add-topic netra,network-monitoring,network-observability
```

Via API:

```bash
curl -X PATCH \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/DevFalconszz/netra \
  -d '{"description":"...","homepage":"https://devfalconszz.github.io/NETRA/"}'

curl -X PUT \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/DevFalconszz/netra/topics \
  -d '{"names":["netra","network-monitoring","network-observability"]}'
```

## Social preview

- Arte pronta para upload: [docs/assets/cover.png](assets/cover.png) — 1200 × 630 px.
- Vetor original: [docs/assets/cover.svg](assets/cover.svg).
- Logo horizontal: [assets/netra-logo.svg](../assets/netra-logo.svg).
- Banner: [assets/netra-banner.png](../assets/netra-banner.png).

**Passo manual:** exporte ou use o PNG acima em **Settings → General → Social preview → Edit → Upload an image**. A API do GitHub não expõe esse ajuste; ele precisa ser feito pelo painel.

## Padronização

- Documentos Markdown usam **um** bloco de navegação curto no início.
- O README concentra a visão geral; [docs/README.md](README.md) faz o índice detalhado.
- A pasta `docs/network-site-template` contém modelos genéricos com `DEFAULT`.
- CSS e animações são exclusivos da landing page; GitHub não executa CSS/JS customizados no README.
- Não trate recursos planejados como funcionais.

## GitHub Pages

O Pages está **habilitado** com origem em **GitHub Actions** (`build_type: workflow`). O deploy é automático a cada push em `main` que altere `docs/**`.

- Workflow: [deploy-pages.yml](../.github/workflows/deploy-pages.yml)
- URL: https://devfalconszz.github.io/NETRA/
- Diagnóstico: [PAGES.md](PAGES.md)

## Limitações da API

| Recurso | API | Observação |
|:--|:--|:--|
| Description, homepage, topics | ✅ | `PATCH /repos/{owner}/{repo}` e `PUT /repos/{owner}/{repo}/topics` |
| Habilitar Pages | ✅ | `POST /repos/{owner}/{repo}/pages` com `build_type: workflow` |
| Social preview | ❌ | Apenas pelo painel em Settings → General |
| Upload de imagem de preview | ❌ | Manual, pelo painel |

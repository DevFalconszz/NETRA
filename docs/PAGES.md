> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Pitch](PITCH.md) · [Arquitetura](PROJECT.md) · [Segurança](../SECURITY.md)

# Publicação do NETRA no GitHub Pages

## Estado atual

| Item | Valor |
|:--|:--|
| Site publicado | https://devfalconszz.github.io/NETRA/ |
| Origem do build | **GitHub Actions** (`build_type: workflow`) |
| Workflow | [deploy-pages.yml](../.github/workflows/deploy-pages.yml) |
| Diretório publicado | `docs/` |
| Build necessário | Node 22 e `npm ci && npm run build` em `web-motion/` para regenerar o bundle 3D |
| Gatilho | push em `main` que altere `docs/**`, `web-motion/**` ou o workflow, além de execução manual |

O Pages foi habilitado via API com `build_type: workflow`. A primeira execução do workflow antigo falhava em **Configure Pages** com `Get Pages site failed ... Not Found`, porque o site ainda não existia nas configurações do repositório. O workflow agora usa `enablement: true`, então ele consegue habilitar o Pages sozinho na primeira execução.

## Como o deploy funciona

```text
push em docs/** (main)
        │
        ▼
┌─────────────────────┐
│ job: build          │
│ checkout            │
│ valida arquivos     │
│ configure-pages     │  ← enablement: true
│ upload-pages-artifact│
└─────────┬───────────┘
          ▼
┌─────────────────────┐
│ job: deploy         │
│ environment:        │
│   github-pages      │
│ deploy-pages        │
└─────────────────────┘
```

O artefato publicado é o conteúdo de `docs/`, incluindo `.nojekyll`. O código-fonte em `web-motion/` usa React Three Fiber, Three.js e GSAP; o workflow instala as versões do lockfile, regenera o bundle e verifica se ele coincide com o arquivo versionado. Para desenvolvimento local:

```bash
cd web-motion
npm ci
npm run build
cd ..
python3 -m http.server 8080 --directory docs
```

A cena é decorativa e não mostra dados reais. Sem JavaScript, WebGL, com economia de dados ou movimento reduzido, a ilustração estática e o conteúdo permanecem disponíveis. Testes em aparelho físico e auditoria de desempenho ainda são necessários.

## Verificar a publicação

1. Abra [Actions → NETRA — Publish GitHub Pages](https://github.com/DevFalconszz/netra/actions/workflows/deploy-pages.yml).
2. Confirme que os jobs **Build static site** e **Deploy to GitHub Pages** terminaram em verde.
3. Abra o URL exibido no job `deploy` — ele é a fonte da verdade, não um endereço presumido.
4. Teste a página inicial, o CSS, o JavaScript, o favicon e uma rota inexistente (deve cair no `404.html`).
5. Em [Settings → Pages](https://github.com/DevFalconszz/netra/settings/pages), confirme **Source: GitHub Actions**.

### Checklist rápido

- [ ] `https://devfalconszz.github.io/NETRA/` responde 200.
- [ ] `styles.css`, `app.js` e `assets/netra-logo.webp` carregam sem 404.
- [ ] O menu mobile abre e fecha.
- [ ] `https://devfalconszz.github.io/NETRA/rota-inexistente` mostra a página 404.
- [ ] O workflow não tem execuções vermelhas recentes.

O redesenho de dezembro de 2026 foi verificado localmente no Chromium em 320, 390, 768 e 1440 pixels: sem transbordamento horizontal, âncoras internas existentes, FAQ, menu mobile e fechamento por Escape. O conteúdo e a navegação também foram verificados sem JavaScript e com preferência por movimento reduzido. Isso não substitui auditoria WCAG completa ou testes em dispositivos físicos. A publicação do novo commit deve ser confirmada no workflow e no site.

A cena 3D posterior foi verificada localmente no Chromium com renderização por software nos mesmos tamanhos: canvas inicializado, indicador de scroll atualizado e fallback estático disponível com WebGL bloqueado, movimento reduzido e JavaScript desativado. Isso não mede desempenho, autonomia de bateria ou compatibilidade em aparelhos físicos.

## Diagnóstico de falhas

| Sintoma | Causa provável | Correção |
|:--|:--|:--|
| `Get Pages site failed ... Not Found` em **Configure Pages** | Pages não habilitado no repositório | Manter `enablement: true` no `configure-pages@v5` ou habilitar em Settings → Pages → Source: GitHub Actions. |
| `Deploy to Pages` falha com `environment` | Ambiente `github-pages` sem permissão ou proteção | Conferir Settings → Environments → `github-pages`; remover regras que bloqueiem a branch `main`. |
| Site abre, mas sem estilo | Caminho relativo errado ou arquivo não enviado | Confirmar que `docs/styles.css` existe e que o artefato aponta para `docs`. |
| 404 em todas as rotas | Publicação a partir da branch errada ou artefato vazio | Conferir o log de `upload-pages-artifact` e o diretório `path: docs`. |
| Alteração não aparece | Push não tocou `docs/**` ou cache do navegador | Rodar `workflow_dispatch` manualmente e recarregar sem cache. |
| Página mostra conteúdo antigo | Deploy anterior ainda em propagação | Aguardar alguns minutos e conferir o commit no rodapé do job. |
| Workflow não dispara | Actions desabilitado ou paths não correspondem | Verificar Settings → Actions → General e o filtro `paths` do workflow. |

## Execução manual

No painel: **Actions → NETRA — Publish GitHub Pages → Run workflow → branch `main`**.

Via CLI, com [GitHub CLI](https://cli.github.com/):

```bash
gh workflow run deploy-pages.yml --ref main
gh run list --workflow=deploy-pages.yml
gh run watch
```

Via API:

```bash
curl -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/DevFalconszz/netra/actions/workflows/deploy-pages.yml/dispatches \
  -d '{"ref":"main"}'
```

## Por que GitHub Actions (e não “Deploy from a branch”)?

- O histórico de deploy fica registrado em Actions.
- É possível validar os arquivos antes de publicar.
- O ambiente `github-pages` concentra URL e regras de proteção.
- O mesmo fluxo funciona para futuras páginas geradas (documentação, relatórios).

## Segurança

- O site é público: não inclua senhas, tokens, IPs públicos reais, MACs, números de série ou topologias de clientes.
- O workflow usa permissões mínimas: `contents: read`, `pages: write`, `id-token: write`.
- Nenhum segredo é necessário para publicar este site estático.
- Conteúdo real de instalações deve ficar em repositório privado, nunca em `docs/`.


## Site imersivo (reconstrução de dezembro de 2026)

O site foi reconstruído do zero: HTML semântico em `docs/index.html`, CSS em `docs/styles.css` e experiência em `web-motion/src` — palco fixo de partículas em **React Three Fiber** com shaders **GLSL** (`shaders.js`), formações por capítulo (`shapes.js`), rolagem suave com **Lenis**, textos e capítulos animados com **GSAP** (ScrollTrigger e SplitText) e módulos em rolagem horizontal fixada. As fontes (Space Grotesk, JetBrains Mono, Instrument Serif) são servidas localmente de `docs/assets/fonts` (`npm run fonts`). As partículas são arte conceitual, não dados reais.

Fallbacks verificados no Chromium: movimento reduzido (sem canvas, Lenis ou animações), JavaScript desativado e WebGL indisponível mantêm todo o conteúdo legível. A verificação foi feita com renderização por software em 320, 390, 768 e 1440 px; desempenho em GPU e aparelhos físicos, bateria e auditoria WCAG completa continuam pendentes. Se `netra-motion.js` não carregar em 4,5 s, os estados iniciais de animação são removidos.

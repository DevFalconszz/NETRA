> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# ADR 0002 — GitHub Pages via GitHub Actions

- **Status:** Aceito
- **Data:** 2026-12-02

## Contexto

O site do NETRA é estático e vive em `docs/`. A publicação inicial não estava habilitada, e o workflow falhava no passo **Configure Pages** com `Get Pages site failed ... Not Found` porque o repositório ainda não tinha um site configurado.

## Decisão

Publicar o site com **GitHub Actions** (`build_type: workflow`), usando:

- `actions/configure-pages@v5` com `enablement: true`;
- `actions/upload-pages-artifact@v3` apontando para `docs/`;
- `actions/deploy-pages@v4` no ambiente `github-pages`;
- jobs separados de **build** e **deploy**;
- validação de arquivos essenciais antes do upload.

## Consequências

**Positivas**

- Deploy reproduzível e auditável em Actions.
- O Pages é habilitado automaticamente na primeira execução.
- Validação evita publicar um site incompleto.
- Permissões mínimas (`contents: read`, `pages: write`, `id-token: write`).

**Negativas**

- Depende de Actions habilitado no repositório.
- Mudanças em `docs/` disparam deploy; mudanças fora dele não.

## Alternativas consideradas

- **Deploy from a branch (`/docs`):** simples, porém sem validação, sem histórico de execução e mais sujeito a configuração manual divergente.
- **Hospedagem externa:** adiciona custo e operação sem benefício para um site estático.

> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# ADRs — Architecture Decision Records

Registro curto das decisões que moldam o projeto. Cada ADR descreve contexto, decisão, consequências e alternativas descartadas.

## Índice

| ADR | Título | Estado |
|:--|:--|:--|
| [0001](0001-documentacao-antes-do-codigo.md) | Documentação antes do código | Aceito |
| [0002](0002-github-pages-via-actions.md) | GitHub Pages via GitHub Actions | Aceito |
| [0003](0003-autenticacao-sessao-opaca.md) | Autenticação com sessão opaca e refresh rotativo | Aceito |
| [0004](0004-persistencia-sqlite.md) | SQLite com SQLAlchemy e Alembic no MVP | Aceito |
| [0005](0005-adaptadores-read-only.md) | Adaptadores somente leitura com modelo canônico | Aceito |
| [0006](0006-gateway-acesso-remoto.md) | Gateway reverso com TLS e auth da aplicação | Aceito |
| [0007](0007-master-client.md) | Arquitetura Master–Client e implantação | Aceito como direção; implementação pendente |
| [0008](0008-versionamento-api.md) | Versionamento e compatibilidade da API | Aceito; gate básico em pull requests |
| [0009](0009-identidade-core-fixacao-chave.md) | Identidade do Core por fixação da chave pública | Aceito; implementação parcial |
| [0010](0010-wireguard-acesso-remoto-operador-unico.md) | WireGuard como acesso remoto inicial de operador único | Proposto |
| [0011](0011-terminal-primeiro.md) | NETRA terminal-primeiro (menu ASCII e comandos), painel web opcional | Aceito |
| [0012](0012-registro-de-integracoes.md) | Registro de integrações: sistemas novos sem mudar o núcleo | Aceito |

## Quando criar um ADR

- A decisão afeta mais de um módulo.
- Há alternativas razoáveis e a escolha precisa ser justificada.
- A decisão é difícil de reverter ou tem custo operacional.
- Futuras pessoas precisarão entender **por que** algo foi feito.

## Modelo

```markdown
# ADR NNNN — Título

- **Status:** Proposto | Aceito | Substituído | Rejeitado
- **Data:** AAAA-MM-DD
- **Contexto:** qual problema ou força está em jogo
- **Decisão:** o que foi decidido
- **Consequências:** positivas, negativas e riscos
- **Alternativas:** o que foi considerado e por que não
```

## Convenção

- Arquivo: `NNNN-titulo-em-kebab-case.md`.
- Numeração sequencial, sem reutilizar números.
- Uma decisão substituída mantém o arquivo original e recebe link para a nova.

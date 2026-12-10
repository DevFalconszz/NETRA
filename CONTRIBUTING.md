> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# Contribuindo com o NETRA

Obrigado pelo interesse. O projeto está em fase de fundação: documentação, arquitetura e site são as áreas mais úteis para contribuir agora.

## Antes de começar

1. Leia [README.md](README.md), [AGENTS.md](AGENTS.md), [docs/PROJECT.md](docs/PROJECT.md) e [SECURITY.md](SECURITY.md).
2. Verifique se já existe uma [issue](https://github.com/DevFalconszz/netra/issues) sobre o assunto.
3. Para mudanças grandes, abra uma issue de proposta antes do pull request.
4. Nunca inclua dados reais de redes, credenciais ou informações de clientes.

Consulte o [mapa do monorepo](docs/MONOREPO.md) para localizar o código, identificar áreas afetadas e entender as responsabilidades de revisão. Não há `CODEOWNERS` nem revisores por área formalmente atribuídos atualmente.

## Mudanças em documentação

1. Consulte o [guia de estilo](docs/STYLE.md) e o estado da tarefa no [backlog](docs/TODO.md).
2. Atualize os documentos afetados no mesmo PR e marque o que é planejado, implementado ou validado, sem dados reais ou segredos.
3. Na raiz, execute `make docs-check` após `make install`; também é possível usar `python3 scripts/check_docs.py` sem instalar dependências do Core.
4. Revise manualmente ortografia, links externos e âncoras Markdown. A verificação automatizada é limitada a links locais comuns e estrutura básica HTML.
5. Registre no PR os comandos executados e as limitações; atualize backlog e changelog quando aplicável.

## O que ajuda neste momento

| Área | Exemplos |
|:--|:--|
| **Documentação** | Corrigir links, clarear arquitetura, ampliar o modelo de rede. |
| **Site** | Acessibilidade, responsividade, metadados, performance. |
| **Contratos** | Schemas, exemplos e critérios de aceitação. |
| **Testes** | Fixtures sintéticas e cenários de falha. |
| **Segurança** | Threat model, revisão de exposição e boas práticas. |

## Fluxo de contribuição

```bash
# 1. Fork e clone
git clone https://github.com/<seu-usuario>/netra.git
cd netra

# 2. Branch descritiva
git checkout -b docs/melhorar-topologia

# 3. Faça mudanças pequenas e focadas

# 4. Valide o site localmente
python3 -m http.server 8080 --directory docs

# 5. Commit e push
git add .
git commit -m "docs: esclarece VLANs no modelo de rede"
git push origin docs/melhorar-topologia
```

Abra o pull request usando o template do repositório.

## Convenção de commits

Formato sugerido: `tipo(escopo): descrição curta`.

| Tipo | Uso |
|:--|:--|
| `docs` | Documentação e conteúdo. |
| `feat` | Nova funcionalidade. |
| `fix` | Correção de defeito. |
| `chore` | Manutenção, CI, configuração. |
| `refactor` | Reorganização sem mudança de comportamento. |
| `test` | Testes. |

## Checklist do pull request

- [ ] A mudança é pequena e tem um objetivo claro.
- [ ] Links relativos e absolutos funcionam.
- [ ] O site abre localmente sem erros no console.
- [ ] Estados “planejado / implementado / validado” estão corretos.
- [ ] Nenhum segredo, IP real, MAC real ou topologia de cliente foi incluído.
- [ ] A documentação afetada foi atualizada.
- [ ] Testes executados foram descritos no PR.

## Dados e privacidade

- Use apenas valores `DEFAULT`, faixas reservadas e nomes fictícios.
- Documentação preenchida de um local real deve ficar em repositório **privado**.
- Não publique capturas de tela com IPs, hostnames internos ou credenciais.

## Licença

O repositório é público e há **proposta de distribuição open source**, mas a licença e a política de contribuições externas ainda não foram definidas pelo mantenedor. A publicação do código não concede automaticamente uma licença open source. Antes de contribuir ou reutilizar código, consulte o mantenedor sobre permissões; não se presume autorização de redistribuição futura. Avaliação de MIT, Apache 2.0, GPLv3 e AGPLv3 e decisão registrada estão pendentes (`REL-01`).

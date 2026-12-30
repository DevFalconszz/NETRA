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
| **Novos sistemas (integrações)** | Ensinar o Core a **ler** um sistema (switch, Wi-Fi, hipervisor, no-break…) com o [guia de integrações](docs/development/ADAPTERS.md). O Core aplica cofre, identidade fixada, somente leitura e testes de contrato; você escreve um módulo e o teste. |
| **Terminal e Central** | Novos comandos do `netra`, acessibilidade do menu ASCII, compatibilidade com outras distribuições e terminais. |
| **Documentação** | Corrigir links, clarear arquitetura, ampliar o modelo de rede. |
| **Site** | Acessibilidade, responsividade, metadados, performance. |
| **Contratos** | Schemas, exemplos e critérios de aceitação. |
| **Testes** | Fixtures sintéticas e cenários de falha. |
| **Segurança** | Threat model, revisão de exposição e boas práticas. |

## Ambiente de desenvolvimento

```bash
git clone https://github.com/DevFalconszz/NETRA.git && cd NETRA
python3 -m venv .venv && .venv/bin/pip install -e './server[dev]'
.venv/bin/ruff check server scripts                         # lint
.venv/bin/python -m pytest server/tests -q                  # testes do Core, da Central e do terminal (cobertura mínima de 85%)
.venv/bin/python scripts/check_contracts.py                 # contrato OpenAPI × implementação
.venv/bin/python scripts/check_docs.py                      # links e estrutura da documentação
python -m app.launcher cli --help                           # o terminal (`netra`), a partir do código-fonte (dentro de server/)
```

Android: `cd apps/mobile && ./gradlew :app:assembleDebug :app:testDebugUnitTest` (JDK 21 e Android SDK; veja o [README do app](apps/mobile/README.md)).

## Contribuir com um sistema novo (integração)

1. Abra uma issue **"Nova integração"** com o sistema, a versão e a API que pretende usar.
2. Siga o [guia de integrações](docs/development/ADAPTERS.md): copie o [exemplo testado](docs/development/examples/demo_adapter.py) para `server/app/integrations/contrib/`, implemente cliente, adaptador, resumo e relatório e registre.
3. O PR precisa passar no **kit de contrato** (`server/tests/adapter_contract.py`) com um servidor HTTPS falso e **dados sintéticos**.
4. Regras que não se negociam: **somente leitura**, credencial mínima documentada, nenhum segredo/MAC/endereço real na saída ou nos testes, e escrita (ações) só pelo [motor de ações](docs/operations/ACOES.md) em PR separado.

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
- [ ] Testes executados foram descritos no PR (`ruff`, `pytest`, `check_contracts`, `check_docs`).
- [ ] Integração nova: passou no kit de contrato e a tarefa `ADP-xx` está no backlog.

## Dados e privacidade

- Use apenas valores `DEFAULT`, faixas reservadas e nomes fictícios.
- Documentação preenchida de um local real deve ficar em repositório **privado**.
- Não publique capturas de tela com IPs, hostnames internos ou credenciais.

## Licença

O repositório é público e há **proposta de distribuição open source**, mas a licença e a política de contribuições externas ainda não foram definidas pelo mantenedor. A publicação do código não concede automaticamente uma licença open source. Antes de contribuir ou reutilizar código, consulte o mantenedor sobre permissões; não se presume autorização de redistribuição futura. Avaliação de MIT, Apache 2.0, GPLv3 e AGPLv3 e decisão registrada estão pendentes (`REL-01`).

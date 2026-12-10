> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../README.md) · [Documentação](README.md) · [Plano](PLAN.md) · [Backlog](TODO.md) · [Contribuição](../CONTRIBUTING.md) · [Segurança](../SECURITY.md)

# NETRA · Guia de estilo da documentação

## Idioma e clareza

- Escreva em português claro, com frases diretas e termos técnicos usados consistentemente com o [glossário](GLOSSARY.md). Preserve nomes de ferramentas, endpoints e comandos como aparecem no código.
- Explique siglas na primeira ocorrência quando o público não puder inferi-las. Use exemplos pequenos e verificáveis, não promessas de desempenho ou segurança.
- Use títulos descritivos, listas para passos e tabelas quando facilitarem comparação. Evite repetir menus: mantenha apenas o cabeçalho de navegação padronizado do arquivo.

## Estado e evidência

- Identifique claramente **planejado**, **implementado** e **validado**, incluindo ambiente e limitações. Um mock ou teste local não comprova integração real nem prontidão para produção.
- O NETRA é experimental; o MVP é somente leitura de equipamentos, single-tenant e sintético. O Core Master permanece o servidor; Android é cliente. Não atribua operações administrativas diretamente a modelos de IA.
- Mantenha [backlog](TODO.md), documentação afetada e changelog alinhados com a evidência. Entrevistas, validações e suporte a sistemas não realizados permanecem pendentes.
- Descreva o repositório como público com intenção open source; não afirme uma licença até que exista `LICENSE` aprovado.

## Links e exemplos

- Prefira links relativos para arquivos versionados e confira destino e capitalização. Não crie links para arquivos planejados que ainda não existem: descreva-os como pendentes.
- Use cercas de código com linguagem e indique o diretório de execução. Exemplos devem ser reproduzíveis, explicitar pré-requisitos e evitar comandos destrutivos como padrão.
- Use somente dados sintéticos e faixas reservadas; nunca publique senhas, tokens, IPs reais, MACs reais, topologias ou dados de clientes. Consulte [SECURITY.md](../SECURITY.md).
- A partir da raiz, execute `make docs-check` para os links locais Markdown/HTML e verificações básicas de HTML. A ferramenta não verifica links externos, ortografia, âncoras Markdown, toda a gramática Markdown ou conformidade HTML completa; revise esses itens manualmente.

## Checklist de revisão

1. Os comandos e exemplos correspondem ao comportamento atual e informam suas limitações?
2. Os estados, links e nomes das tarefas estão alinhados com o backlog?
3. O texto e os exemplos evitam segredos e dados reais?
4. Os arquivos alterados foram revisados quanto a ortografia, acessibilidade e links não cobertos pela automação?
5. Foram registradas as verificações executadas no PR, sem afirmar validações não realizadas?

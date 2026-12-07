> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Personas](PERSONAS.md) · [Requisitos](REQUIREMENTS.md) · [RNF](NON-FUNCTIONAL.md) · [Glossário](../GLOSSARY.md)

# 📊 NETRA · Métricas de sucesso

Métricas para saber se o MVP **resolve o problema**, não apenas se o código compila. A linha de base ainda não existe: será medida no primeiro protótipo e registrada aqui.

> [!IMPORTANT]
> Sem dado, a métrica fica **sem linha de base** — nunca é inventada. Metas abaixo são hipóteses para a primeira rodada de validação.

## Painel do MVP

| ID | Métrica | O que mede | Meta inicial | Como medir | Frequência |
|:--|:--|:--|:--|:--|:--|
| `MET-01` | Tempo até o primeiro diagnóstico | Tempo entre abrir o app e identificar o componente suspeito. | < 2 min em cenário sintético. | Teste moderado com 3–5 pessoas; cronômetro e observação. | Por rodada de teste |
| `MET-02` | Sucesso na tarefa | Percentual de participantes que completam o fluxo sem ajuda. | ≥ 80%. | Roteiro de 4 tarefas (dashboard, ativo, incidente, offline). | Por rodada de teste |
| `MET-03` | Instalação reproduzível | Conseguir subir backend + app seguindo só a documentação. | ≥ 4 de 5 tentativas em máquina limpa. | Ensaio cronometrado em ambiente limpo. | Por release |
| `MET-04` | Confiança no estado | Usuário entende quando o dado está atualizado, ausente ou offline. | ≥ 90% de respostas corretas. | Perguntas após o teste de uso. | Por rodada de teste |
| `MET-05` | Qualidade de segurança | Falhas críticas ou altas abertas no release. | 0 crítica e 0 alta. | SAST/DAST, SCA e revisão. | Por release |

## Definições operacionais

### MET-01 — Tempo até o primeiro diagnóstico

**Início:** participante recebe o cenário “o Wi-Fi está instável; descubra onde olhar primeiro”.
**Fim:** participante aponta um ativo ou incidente coerente com o cenário.
**Não conta:** tempo gasto por falha da ferramenta ou ambiente quebrado; isso vira defeito, não métrica de usuário.

### MET-02 — Sucesso na tarefa

Roteiro mínimo:

1. Entrar e reconhecer o estado geral.
2. Encontrar um ativo específico.
3. Abrir um incidente e explicar a severidade.
4. Reconhecer uma tela em estado offline/erro.

Sucesso = conclui sem dica do moderador. Ajuda parcial é registrada separadamente.

### MET-03 — Instalação reproduzível

Ambiente limpo = máquina sem Python, Android SDK ou banco pré-instalado, seguindo apenas `OPS-01`/`CORE-18`.
Falha de documentação conta como falha da métrica, mesmo que o desenvolvedor consiga corrigir no improviso.

### MET-04 — Confiança no estado

Após o teste, perguntar:

- “Este número está atualizado?”
- “O que significa ‘sem dado’?”
- “O que você faria sem conexão?”

A resposta correta é comparada com o comportamento definido em `FR-14` e `FR-04`.

### MET-05 — Qualidade de segurança

Conta qualquer achado classificável como crítico ou alto ainda aberto no momento do release.
Achados aceitos conscientemente exigem justificativa registrada e prazo.

## Metas por marco

| Marco | Métrica foco | Critério |
|:--|:--|:--|
| **M2** | `MET-03` | Instalação local reproduzível em máquina limpa. |
| **M2** | `MET-02` | Fluxo crítico demonstrável de ponta a ponta. |
| **M3** | `MET-01` | Cenário sintético de diagnóstico coerente. |
| **M4** | `MET-05` | Nenhuma falha crítica/alta no acesso remoto. |
| **M6** | `MET-03`, `MET-05` | Instalação e segurança verificadas no release. |

## O que não vamos medir agora

- Receita, conversão e churn: modelo de negócio indefinido.
- NPS: base de usuários ainda inexistente.
- Uptime de produção: não há produção no MVP.
- Número de equipamentos monitorados: métrica de vaidade sem contexto.

## Como registrar

| Campo | Obrigatório |
|:--|:--|
| Data e ambiente | Sim |
| Perfil do participante | Sim |
| Tarefa e resultado | Sim |
| Tempo e ajuda recebida | Sim |
| Defeitos encontrados | Sim |
| Link para evidência | Quando existir |

Evidências ficam em issue ou documento privado; nenhum dado pessoal real vai para o repositório público.

## Relação com o backlog

| Tarefa | Papel |
|:--|:--|
| `PROD-08` | Entrevistas que geram linha de base qualitativa. |
| `QA-05` | Teste E2E que sustenta `MET-02`. |
| `OPS-01` | Runbook que sustenta `MET-03`. |
| `QA-06` | Segurança que sustenta `MET-05`. |
| `REL-12` | Retrospectiva que revisa as metas. |

> Revisão cadence: a cada marco. Métrica sem medição por dois marcos deve ser removida ou substituída.

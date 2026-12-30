> [!NOTE]
> **NETRA · Navegação**
> [Visão](../README.md) · [Documentação](README.md) · [Plano](PLAN.md) · [Backlog](TODO.md) · [Qualidade](QUALITY.md) · [Segurança](../SECURITY.md)

# NETRA · Status do projeto

**Atualização manual: 30 de dezembro de 2026 (versão 0.3.0-experimental).** Este quadro resume o repositório; não é monitoramento em tempo real nem garantia de prontidão. O [backlog](TODO.md) contém as tarefas e dependências; os testes e workflows são a evidência executável.

> [!WARNING]
> NETRA é experimental e não está pronto para produção. O MVP previsto é single-tenant e somente leitura de equipamentos; as integrações reais e as ações são experimentais. O Core Master é o servidor da instalação; o Android é um cliente experimental.

| Área | Implementado e verificado | Pendente ou não validado |
|:--|:--|:--|
| Core | API HTTPS local com sessões opacas e escopos, SQLite com migrações e cópia de segurança, cofre cifrado de credenciais, identidade TLS fixada, auditoria; ~85% de cobertura no CI. | Revisão de segurança externa, recuperação de desastres, vários usuários. |
| Integrações | Registro de integrações ([ADR 0012](adr/0012-registro-de-integracoes.md)); pfSense (pfrest 2.4) e UniFi Network 10.1 (conta local somente leitura) **lidos em equipamentos reais**. | Outras versões e modelos; nenhuma integração de terceiros ainda. |
| Ações e modo de interação | Motor com catálogo por camada de risco, senha, confirmação, limites, auditoria e kill switch, testado ponta a ponta contra pfSense/UniFi **falsos**. | Execução em equipamento real; formatos de reiniciar serviço/pfSense. |
| Central e terminal | Central web local; `netra` (menu ASCII, comandos, `--json`); instalação Linux, atualização automática e autoteste do executável em Debian, Ubuntu, Fedora e Arch. | Windows interativo (só no CI), Alpine/musl, assinatura de código. |
| Android | Dados ao vivo, atualização automática, ações com senha; funciona no aparelho do mantenedor; testes JVM. | Medição de recursos, auditoria de acessibilidade (TalkBack), vários aparelhos. |
| Acesso remoto | Guia WireGuard e ADRs. | Nada executado em rede real; gateway com TLS público e rate limit. |
| Contratos | OpenAPI e fixtures verificados em CI. | SDK gerado; modelo canônico de dados (`ADP-07`). |
| Governança | Documentação, backlog, ADRs, guias de contribuição e de integração, CI (testes, CodeQL, Dependabot). | **Licença e política de contribuições externas** (decisão do mantenedor); código de conduta. |

## Evidências e limites

- Em 30/12/2026 a suíte do Core (Python 3.10) passa no CI com cobertura de linhas e ramos acima do limite de 85%. O resultado é de testes automatizados e de uso real pelo mantenedor, não uma auditoria independente. Isso não representa validação de hardware, clientes reais ou produção.
- A verificação de links não cobre links externos, âncoras Markdown, ortografia ou conformidade HTML completa; ela roda em todo push (workflow *Documentation checks*).
- Os workflows de Core, Android, Desktop (Linux e Windows), CodeQL e documentação passam em `main`. O APK é construído no CI e **funciona no aparelho do mantenedor** (relato do mantenedor); não há teste instrumentado, medição de recursos nem auditoria de acessibilidade em aparelhos.
- As metas de produto e formas de medição estão em [métricas de sucesso](product/METRICS.md); não atribua resultados sem dados observados.

Atualize este quadro quando uma entrega mudar o estado de uma área e registre a data e a evidência verificável. Não substitua o backlog por esta página.

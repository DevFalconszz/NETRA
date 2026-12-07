> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Escopo](SCOPE.md) · [Requisitos](REQUIREMENTS.md) · [Glossário](../GLOSSARY.md)

# 📐 NETRA · Requisitos não funcionais

Metas de qualidade do MVP. Os números são **metas iniciais**, não garantias: devem ser medidos e ajustados nas tarefas `QA-07`, `MOB-11`, `QA-09` e `QA-08`.

> [!IMPORTANT]
> Uma meta sem forma de medição não é requisito. Cada linha abaixo define **alvo**, **como medir** e **quando validar**.

## Resumo

| ID | Área | Meta inicial | Validação |
|:--|:--|:--|:--|
| `NFR-01` | Latência da API | p95 < 300 ms em dados sintéticos locais | `QA-07` |
| `NFR-02` | Tempo de abertura do app | < 3 s em aparelho de referência | `QA-09` |
| `NFR-03` | Memória do app | < 200 MB em uso típico | `MOB-11` |
| `NFR-04` | Bateria | < 3% em 8 h de uso passivo | `MOB-11` |
| `NFR-05` | Tamanho do APK | < 25 MB (debug/release) | `MOB-13` |
| `NFR-06` | Segurança | Auth em toda rota de dados; TLS em trânsito | `QA-06` |
| `NFR-07` | Privacidade | Nenhum dado real no repo; logs sem PII | `SEC-08`, `SEC-09` |
| `NFR-08` | Acessibilidade | WCAG 2.1 AA nas telas críticas | `QA-08` |
| `NFR-09` | Portabilidade | Core em Linux x86_64; SQLite no MVP | `INFRA-12` |
| `NFR-10` | Observabilidade | Logs JSON, health e métricas do serviço | `CORE-15` |
| `NFR-11` | Reprodutibilidade | Subir do zero seguindo apenas a doc | `OPS-01` |
| `NFR-12` | Disponibilidade | Single-node; sem HA no MVP | `OPS-08` |
| `NFR-13` | Compatibilidade | Android API 26+ | `MOB-01` |
| `NFR-14` | Manutenibilidade | Cobertura mínima acordada + lint no CI | `QA-02`, `INFRA-04` |
| `NFR-15` | Recuperação | Backup e restore testados antes do 1.0 | `OPS-03` |

## Desempenho

| ID | Requisito | Alvo | Como medir |
|:--|:--|:--|:--|
| `NFR-01` | Latência da API | p95 < 300 ms para listas de até 200 ativos | Teste de carga local com seed fixo. |
| `NFR-01a` | Latência do app | Ação perceptível < 500 ms após resposta | Medição manual e logs de rede. |
| `NFR-02` | Abertura do app | < 3 s até o dashboard utilizável | Macrobenchmark ou medição repetida. |
| `NFR-02a` | Navegação | Troca de tela < 300 ms | Perfil de renderização. |
| `NFR-03` | Memória | < 200 MB em uso típico | Android Studio Profiler. |
| `NFR-04` | Bateria | < 3% em 8 h passivas | Battery Historian. |
| `NFR-05` | APK | < 25 MB | Tamanho do artefato de release. |

**Aparelho de referência:** Android intermediário com 4 GB de RAM e API 29, ou equivalente documentado em `QA-09`.

## Segurança

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-06` | Autenticação | Toda rota de dados exige sessão/token válido. |
| `NFR-06a` | Transporte | TLS obrigatório fora de `localhost`; HSTS no gateway. |
| `NFR-06b` | Autorização | Negar por padrão; `403` consistente. |
| `NFR-06c` | Segredos | Nenhum segredo no repositório; rotação documentada. |
| `NFR-06d` | Dependências | SCA ativo e sem vulnerabilidade crítica conhecida no release. |
| `NFR-06e` | Sessão | Expiração curta, refresh controlado e logout revogável. |

**Fora do MVP:** mTLS, SSO, MFA obrigatório. Entram na avaliação de M4.

## Privacidade e dados

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-07` | Dados reais | Proibidos no repositório público; usar fixtures sintéticas. |
| `NFR-07a` | Logs | Sem senha, token, IP público real, MAC real ou payload pessoal. |
| `NFR-07b` | Retenção | Padrão documentado; histórico sintético limitado no MVP. |
| `NFR-07c` | Exclusão | Operador consegue apagar dados locais da instância. |
| `NFR-07d` | Telemetria de uso | Nenhuma no MVP; se existir, opt-in explícito. |

Base legal e detalhes de LGPD ficam em `SEC-09`, antes de qualquer dado pessoal real.

## Acessibilidade

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-08` | Contraste | WCAG 2.1 AA para texto e componentes. |
| `NFR-08a` | Leitor de tela | Fluxos críticos navegáveis com TalkBack. |
| `NFR-08b` | Toque | Alvos mínimos de 48 dp. |
| `NFR-08c` | Cor | Status nunca depende apenas de cor. |
| `NFR-08d` | Movimento | Respeitar preferência por redução de animação. |

## Portabilidade e implantação

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-09` | Sistema | Core em Linux x86_64; documentar ARM quando validado. |
| `NFR-09a` | Banco | SQLite no MVP; PostgreSQL é decisão de produção (`ARCH-04`). |
| `NFR-09b` | Container | Imagem reproduzível, non-root e com limites. |
| `NFR-09c` | Configuração | Variáveis de ambiente com defaults seguros. |
| `NFR-11` | Instalação | Passo a passo do zero, sem conhecimento prévio do repo. |

## Observabilidade

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-10` | Logs | JSON estruturado com nível, timestamp e trace id. |
| `NFR-10a` | Health | `liveness` e `readiness` separados. |
| `NFR-10b` | Métricas | Latência, erro, fila de coleta e atraso do Sentinel. |
| `NFR-10c` | Erros | Resposta padronizada com código e detalhe seguro. |

## Disponibilidade e recuperação

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-12` | Topologia | Single-node no MVP; sem promessa de HA. |
| `NFR-12a` | Reinício | Serviço volta sozinho após restart do host. |
| `NFR-15` | Backup | Rotina documentada e restore ensaiado antes do 1.0. |
| `NFR-15a` | RPO/RTO | Definidos em `OPS-03`; não prometidos no MVP. |

## Manutenibilidade

| ID | Requisito | Alvo |
|:--|:--|:--|
| `NFR-14` | Testes | Cobertura mínima acordada em `QA-01`; caminho crítico sempre coberto. |
| `NFR-14a` | Lint | Backend e Android bloqueiam PR com erro. |
| `NFR-14b` | Contratos | Contract tests no CI. |
| `NFR-14c` | Dependências | Atualizações revisadas; Dependabot ativo. |
| `NFR-14d` | Documentação | Mudança visível atualiza doc e `CHANGELOG`. |

## Critérios de aceitação dos NFRs

- [ ] Cada meta tem uma medição registrada antes do release.
- [ ] Metas não atingidas são declaradas como risco, não escondidas.
- [ ] O aparelho e o ambiente de medição são documentados.
- [ ] Nenhuma meta de segurança é relaxada para ganhar performance.
- [ ] O `CHANGELOG` registra mudanças relevantes de qualidade.

> Ajustes de meta exigem justificativa e atualização deste documento. Segurança e privacidade não são negociáveis por conveniência de prazo.

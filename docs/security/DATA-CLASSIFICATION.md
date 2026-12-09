> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Documentação](../README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [Ameaças](THREAT-MODEL.md) · [Segurança](../../SECURITY.md) · [Glossário](../GLOSSARY.md)

# 🏷️ NETRA · Classificação de dados

Define o que pode ser armazenado, registrado, compartilhado e por quanto tempo. A classificação vale para banco, logs, backup, issues, documentação e testes.

> [!IMPORTANT]
> Na dúvida, classifique como **Confidencial** e não versione. Dado real de rede nunca entra no repositório público.

## Classes

| Classe | Definição | Exemplo no NETRA | Pode ir para o repo público? |
|:--|:--|:--|:--|
| **Público** | Informação pensada para qualquer pessoa. | README, site, identidade visual, roadmap. | Sim. |
| **Interno** | Informação de operação sem segredo, mas sem valor público. | Nome de uma instalação fictícia, versão do Core, configuração de exemplo. | Só se sintético e necessário. |
| **Confidencial** | Metadados que revelam estrutura ou operação. | Inventário real, VLANs, IPs privados reais, incidentes reais, logs de acesso. | **Não.** |
| **Secreto** | Credencial ou material que concede acesso. | Senha, token, chave privada, certificado com chave, API key de equipamento. | **Nunca.** |

## Mapa por dado

| Dado | Classe | Onde pode ficar | Retenção |
|:--|:--|:--|:--|
| Texto do site e documentos | Público | Repositório e GitHub Pages | Enquanto o projeto existir. |
| Código-fonte | Público | Repositório | Histórico do Git. |
| Seed sintético | Público | Repositório | Versionado. |
| Nome de ativo sintético | Público | Repositório e banco de teste | Versionado. |
| Endereço de exemplo (`192.0.2.0/24`) | Público | Documentação e fixtures | Versionado. |
| Inventário real | Confidencial | Instância privada | Enquanto autorizado. |
| Métricas reais | Confidencial | Instância privada | Conforme retenção (`SENT-04`). |
| Incidentes reais | Confidencial | Instância privada | Conforme retenção. |
| Logs de auditoria | Confidencial | Banco/host privado | 90 dias por padrão; remoção manual via `app.audit_retention` (`CORE-13`). |
| `password_hash` | Confidencial | Banco privado | Enquanto ativo. |
| Token de sessão em claro | Secreto | Somente cliente (Keystore) | Até expirar/revogar. |
| Hash de token | Confidencial | Banco privado | Até expirar/revogar. |
| Credencial de equipamento | Secreto | Cofre/ambiente | Até rotação. |
| Chave de assinatura TLS | Secreto | Host/cofre | Até rotação. |
| Backup do banco | Confidencial | Armazenamento privado | Conforme política. |
| Dados pessoais de usuário | Confidencial (PII) | Banco privado | Mínimo necessário. |

## Regras por classe

### Público

- Pode ser versionado e publicado.
- Ainda exige revisão: “público” não significa “qualquer coisa”.
- Exemplos usam faixas reservadas (`192.0.2.0/24`, `2001:db8::/32`) e nomes fictícios.

### Interno

- Só entra no repositório se for **sintético** e útil para documentação.
- Não inclui hostname real, nome de cliente ou topologia verdadeira.
- Pode aparecer em issue pública apenas como exemplo genérico.

### Confidencial

- Fica em instância privada, com acesso autenticado.
- Não vai para log sem necessidade; quando necessário, redigir.
- Backup herda a classificação.
- Compartilhamento exige necessidade operacional e autorização.

### Secreto

- Nunca em código, issue, print, log ou documentação.
- Armazenado em cofre ou variável de ambiente protegida.
- Rotação documentada e revogação imediata em caso de suspeita.
- Token em claro existe apenas no cliente, pelo menor tempo possível.

## Regras de manuseio

| Canal | Público | Interno | Confidencial | Secreto |
|:--|:--|:--|:--|:--|
| Repositório público | Sim | Só sintético | Não | Nunca |
| Issue pública | Sim | Genérico | Não | Nunca |
| Log | Sim | Com cuidado | Redigido | Nunca |
| Banco | Sim | Sim | Sim | Fora do banco do MVP |
| Backup | Sim | Sim | Criptografado | Fora do backup comum |
| Chat/print | Sim | Com cuidado | Evitar | Nunca |

## Minimização e retenção

1. Coletar apenas o necessário para a finalidade.
2. Preferir metadado agregado a payload completo.
3. Definir retenção antes de ligar a coleta real.
4. Apagar dados sintéticos antigos não é problema; dados reais exigem processo.
5. Exportação deve respeitar a classificação do conteúdo.

## LGPD e privacidade

- O MVP não usa PII real.
- Quando houver usuário real, a base legal, finalidade e retenção precisam ser documentadas (`SEC-09`).
- Direitos de acesso, correção e exclusão precisam de procedimento.
- Nenhuma telemetria de uso sem opt-in explícito.

## Sinais de vazamento

- IP público real, MAC real ou hostname interno em commit.
- Token, senha ou chave em arquivo, log ou print.
- Print de console administrativo em issue.
- Backup em pasta pública ou anexo de issue.

**Ação:** revogar o segredo, remover o dado, registrar o incidente e revisar o processo. Não apenas apagar o commit: o histórico pode permanecer.

## Checklist antes de commitar

- [ ] O dado é sintético ou público?
- [ ] Não há IP público real, MAC, hostname ou nome de cliente?
- [ ] Não há token, senha ou chave?
- [ ] Logs e prints foram revisados?
- [ ] A classificação permite este canal?
- [ ] A retenção está definida quando há coleta real?

## Relação com o backlog

| Tarefa | Entrega |
|:--|:--|
| `SEC-03` | Política de segredos e cofre. |
| `SEC-08` | Auditoria e logs sem PII. |
| `SEC-09` | Privacidade e LGPD. |
| `SEC-12` | SCA e dependências. |
| `SEC-14` | Disclosure. |

> Classificação errada é falha de segurança. Em dúvida, pare e pergunte antes de publicar.

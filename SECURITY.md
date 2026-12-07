> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md)

# Segurança NETRA

> [!WARNING]
> Projeto experimental, **não pronto para produção**. Existe um esqueleto de backend, mas autenticação e gateway não estão implementados. Não use este repositório para operar redes reais.

## Escopo

O NETRA lida com metadados de infraestrutura: ativos, portas, VLANs, serviços, métricas e eventos. Mesmo sem acesso de escrita, esses dados podem revelar a estrutura de uma rede e facilitar ataques.

## Princípios

1. **Autorização explícita.** Administre apenas equipamentos próprios ou com permissão formal.
2. **Privilégio mínimo.** Credenciais de leitura sempre que possível; nada de contas administrativas amplas por conveniência.
3. **Sem exposição direta.** Consoles de pfSense, UniFi ou similares não devem ficar acessíveis pela internet.
4. **Somente leitura primeiro.** O MVP não altera configuração de equipamentos.
5. **Aprovação humana.** Ações sensíveis exigem confirmação, limites, timeout, auditoria e rollback.
6. **Dados sintéticos.** Testes e demonstrações usam mocks, nunca redes de terceiros.

## Nunca versione

- Senhas, chaves, tokens ou cookies de sessão.
- IPs públicos reais, MACs, números de série ou hostnames internos.
- Topologias, diagramas ou inventários de clientes.
- Capturas de tela com dados de produção.
- Configurações completas de firewall ou controladores.

Documentação preenchida de um local deve ficar em **repositório privado e restrito**.

## Modelo de ameaças (resumo)

O detalhamento STRIDE, ativos, fronteiras e riscos residuais está em [docs/security/THREAT-MODEL.md](docs/security/THREAT-MODEL.md). A classificação de dados está em [docs/security/DATA-CLASSIFICATION.md](docs/security/DATA-CLASSIFICATION.md) e o design de autenticação/autorização em [docs/security/AUTHZ.md](docs/security/AUTHZ.md).

| Ativo | Ameaça | Controle pretendido |
|:--|:--|:--|
| Credenciais de equipamentos | Vazamento e reutilização | Cofre de segredos, rotação, escopo mínimo. |
| API do Core | Acesso não autorizado | TLS, autenticação forte, autorização granular. |
| Gateway | Exposição à internet | Superfície mínima, rate limit, auditoria. |
| Dados de inventário | Reconhecimento por terceiros | Criptografia, acesso restrito, retenção definida. |
| Automação | Ação destrutiva | Aprovação, pré-condições, cooldown, rollback. |
| Logs | Vazamento de contexto | Redação de segredos e retenção limitada. |

## Reportar uma vulnerabilidade

- Prefira o canal privado do GitHub: **Security → Advisories → Report a vulnerability**, quando disponível.
- Se o canal privado não estiver habilitado, abra uma issue **sem detalhes exploráveis** pedindo contato.
- Inclua versão/commit, impacto, passos de reprodução e sugestão de correção.
- Não publique exploits, credenciais ou dados de terceiros em issues públicas.
- Um SLA formal de resposta ainda não existe; o projeto é mantido de forma independente.

## Checklist antes de publicar qualquer ambiente

- [ ] TLS válido e HSTS considerado.
- [ ] Autenticação forte e sessões com expiração.
- [ ] Autorização por recurso, não apenas por login.
- [ ] Rate limit e proteção contra força bruta.
- [ ] Logs sem segredos e com retenção definida.
- [ ] Backup e procedimento de recuperação testados.
- [ ] Revisão de dependências e atualizações.
- [ ] Nenhum console administrativo exposto publicamente.

## Estado atual

| Controle | Estado |
|:--|:--|
| Site estático público | ✅ Publicado, sem dados sensíveis. |
| Backend / autenticação | 🟡 Esqueleto local implementado; autenticação pendente. |
| Gateway / túnel | ⏳ Não implementado. |
| Auditoria / automação | ⛔ Fora do MVP. |
| Política formal de disclosure | ⏳ Em definição. |

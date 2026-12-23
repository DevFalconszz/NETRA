> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md)

# Segurança NETRA

> [!WARNING]
> Projeto experimental, **não pronto para produção**. Há autenticação, escopos por papel, auditoria e provisionamento local experimentais; faltam autorização por recurso, revisão de segurança independente e gateway. Não use este repositório para operar redes reais.

## Escopo

O Core Master é a fronteira responsável por autenticação, autorização, auditoria e comunicação com dispositivos; o Android é cliente e não recebe credenciais administrativas de equipamentos. Cada Core mantém contas e sessões isoladas. Antes de enviar credenciais, o cliente deverá validar TLS e identidade do Core; descoberta local e QR não provam identidade. A escolha do mecanismo de confiança e recuperação é pendente ([ADR 0007](docs/adr/0007-master-client.md)).

O provisionamento do primeiro administrador deverá ser local, sem senha padrão, atômico e indisponível após a conclusão. Existe um comando interativo experimental, não um assistente completo; TTY pode ser remoto e exige proteção de acesso ao host e banco. O gateway é uma camada lógica HTTPS local ou proxy; acesso remoto exige os controles do [ADR 0006](docs/adr/0006-gateway-acesso-remoto.md), sem expor consoles. Não usar o servidor de desenvolvimento sem TLS/autenticação fora de localhost.

O NETRA lida com metadados de infraestrutura: ativos, portas, VLANs, serviços, métricas e eventos. Mesmo sem acesso de escrita, esses dados podem revelar a estrutura de uma rede e facilitar ataques.

## Princípios

1. **Autorização explícita.** Administre apenas equipamentos próprios ou com permissão formal.
2. **Privilégio mínimo.** Credenciais de leitura sempre que possível; nada de contas administrativas amplas por conveniência.
3. **Sem exposição direta.** Consoles de pfSense, UniFi ou similares não devem ficar acessíveis pela internet.
4. **Somente leitura primeiro.** O MVP não altera configuração de equipamentos. As [ações](docs/operations/ACOES.md) são experimentais, ficam fora do MVP e vêm desligadas.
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

O detalhamento STRIDE, ativos, fronteiras e riscos residuais está em [docs/security/THREAT-MODEL.md](docs/security/THREAT-MODEL.md). Veja também a [classificação de dados](docs/security/DATA-CLASSIFICATION.md), o [design de autenticação/autorização](docs/security/AUTHZ.md) e a [política de segredos](docs/security/SECRETS.md).

| Ativo | Ameaça | Controle pretendido |
|:--|:--|:--|
| Credenciais de equipamentos | Vazamento e reutilização | Cofre de segredos, rotação, escopo mínimo. |
| API do Core | Acesso não autorizado | TLS, autenticação forte, autorização granular. |
| Gateway | Exposição à internet | Superfície mínima, rate limit, auditoria. |
| Dados de inventário | Reconhecimento por terceiros | Criptografia, acesso restrito, retenção definida. |
| Automação | Ação destrutiva | Aprovação, pré-condições, cooldown, rollback. |
| Logs | Vazamento de contexto | Redação de segredos e retenção limitada. |

## Reportar uma vulnerabilidade

**Canal privado (preferido):** na aba **Security** do repositório, use **Report a vulnerability** (relato privado de vulnerabilidades do GitHub, habilitado). Não abra issue pública com detalhes exploráveis.

Inclua: versão ou commit, impacto, passos para reproduzir e, se possível, uma sugestão de correção. **Não envie** senhas, chaves, tokens, topologias ou dados de redes reais: use dados sintéticos.

**O que esperar (meta de melhor esforço, não é um SLA contratual):** o projeto é mantido de forma independente. A meta é confirmar o recebimento em até 7 dias e informar a avaliação inicial em até 30 dias; a correção depende da gravidade e da complexidade. A divulgação pública deve esperar a correção ou um acordo com o mantenedor. Relatos feitos de boa-fé, sem acesso a dados de terceiros e sem degradar serviços, não serão tratados como hostis.

**Versões cobertas:** apenas a **pré-release mais recente**; não há versões estáveis nem suporte a versões antigas (ver [política de versões](docs/RELEASE.md)).

**Fora de escopo:** ataques que exijam controle prévio do computador do Core ou do aparelho, engenharia social, negação de serviço volumétrica e achados em dependências sem caminho de exploração no NETRA (reporte-os ao projeto de origem).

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
| Backend / autenticação | 🟡 Endpoints experimentais, escopos por papel e provisionamento local; autorização por recurso e revisão independente pendentes. |
| Gateway / túnel | ⏳ Não implementado. |
| Auditoria | 🟡 Experimental: sessões, leituras e ações registradas; consulta administrativa e retenção manual. |
| Integrações pfSense / UniFi | 🟡 Somente leitura por padrão; credenciais cifradas no Core; validação real parcial. |
| Ações em equipamentos | 🟡 Experimentais, desligadas por padrão, testadas só com equipamentos falsos. |
| Política de disclosure | ✅ Relato privado habilitado, com metas de melhor esforço (acima). |

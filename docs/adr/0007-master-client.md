> [!NOTE]
> **NETRA · Navegação**  
> [Visão](../../README.md) · [Arquitetura](../architecture/README.md) · [Plano](../PLAN.md) · [Backlog](../TODO.md) · [ADRs](README.md)

# ADR 0007 — Arquitetura Master–Client

- **Status:** Aceito como direção arquitetural; implementação e validação pendentes.
- **Decisão relacionada:** `ARCH-13`, `SETUP-01..04`, `MOB-13..16`, `OPS-11..12`.

## Contexto e decisão

Cada instalação terá inicialmente um único **Core Master** auto-hospedado em computador Linux ou Windows e um ou mais clientes Android. O Master centraliza persistência, identidade, autorização, módulos, coleta, auditoria e adaptadores e deverá funcionar independentemente do estado do app. O operador autorizado mantém controle das decisões; o cliente nunca acessa consoles de equipamentos nem recebe suas credenciais.

O Gateway é uma camada lógica de acesso protegido: localmente poderá ser implementado pelo Core com HTTPS ou por proxy; o acesso remoto segue o [ADR 0006](0006-gateway-acesso-remoto.md), com proxy TLS e controles adicionais. Nenhuma porta pública ou console administrativo é exigido para uso local. Conectividade depende das rotas, VLANs e políticas autorizadas; não se exige uma interface física por equipamento.

O MVP permanece single-node, somente leitura e com dados sintéticos. Linux e Windows são alvos planejados, não suporte validado; processos, serviço automático, caminhos, permissões, rede, migração, atualização e recuperação precisam de testes por sistema. Não há dependência obrigatória de nuvem no funcionamento local pretendido.

## Identidade e primeira instalação

Seleção de Core, validação TLS e autenticação são etapas distintas. Cada Core mantém suas contas, permissões, sessões e dados. Perfis de múltiplos Cores no app não compartilham credenciais automaticamente. Descoberta e QR são opcionais e não estabelecem confiança por si só. O mecanismo de identidade da instalação, certificados locais, mudança de certificado e recuperação de confiança devem ser especificados e testados antes da implementação; não aceitar silenciosamente certificado inválido.

O primeiro administrador será criado por assistente local protegido, sem senha padrão, com operação atômica e irrepetível; desabilitar após conclusão. Existe comando interativo experimental para SQLite, sem endpoint remoto; o TTY não comprova presença física e exige proteção de acesso ao host e ao banco. Assistente completo, recuperação e revisão de segurança dependem de design e testes. [ADR 0003](0003-autenticacao-sessao-opaca.md) continua vigente para sessões opacas e refresh rotativo; endpoints HTTP são experimentais.

## Consequências e alternativas

- Uma falha do Master afeta a instalação; backup, restore e monitoramento devem ser validados. HA é futuro.
- Separar cliente e servidor permite que a coleta continue com o Android desconectado; scheduler e módulos ainda são planejados.
- Instalar o Core em cada equipamento ou conectar o app diretamente a consoles foi rejeitado por duplicar lógica e ampliar exposição.
- Serviço de nuvem obrigatório foi rejeitado para o uso local básico; acesso remoto exige solução segura validada.

Consulte [arquitetura](../architecture/README.md), [fluxos](../product/FLOWS.md) e [segurança](../security/AUTHZ.md).

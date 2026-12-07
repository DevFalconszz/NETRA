# NETRA · Política de segredos (`SEC-03`)

**Estado:** política definida; cofre, rotação automática de segredos de equipamentos e controles de produção ainda não estão implementados. A autenticação HTTP é experimental. O Core não deve ser exposto a redes reais.

## Classificação e proibições

Senhas, tokens de sessão, chaves privadas, credenciais de equipamentos e provedores são secretos. Nunca incluí-los em código, Git, issues, fixtures, imagens de container, respostas de erro, URLs, logs ou prompts de IA. Dados de inventário e configurações também podem ser sensíveis, mesmo quando não contêm senhas; aplica-se a [classificação de dados](DATA-CLASSIFICATION.md).

As fixtures devem conter apenas valores fictícios que não funcionem como credenciais. Um `.env` local pode ser usado somente para desenvolvimento, fora do Git, com permissões restritas e sem dados de produção; `.env.example` contém apenas exemplos não secretos. Variáveis de ambiente não constituem um cofre e podem ser expostas por processos ou ferramentas.

## Armazenamento e acesso planejados

Em implantação real, um operador deve escolher e configurar um gerenciador de segredos apropriado ao ambiente, com controle de acesso, criptografia, backup e auditoria. Nenhum produto específico está integrado ou validado. O servidor obtém apenas as credenciais necessárias ao adaptador autorizado; o Android não guarda credenciais de equipamentos. Acesso por processo ou pessoa deve seguir privilégio mínimo e ser revogado quando não necessário.

Tokens de sessão seguem o [ADR 0003](../adr/0003-autenticacao-sessao-opaca.md): somente hashes no banco, expiração e revogação; a implementação ainda está pendente. Não registrar tokens nem hashes de senha em logs.

## Rotação e resposta a vazamento

1. Revogar ou desativar imediatamente o segredo suspeito no sistema emissor; gerar outro com escopo mínimo e atualizar o armazenamento seguro.
2. Verificar acessos e impacto, preservar evidências sem reproduzir o segredo e comunicar pelos canais apropriados.
3. Revisar integrações dependentes e confirmar que a credencial antiga deixa de funcionar. Definir periodicidade e responsáveis por instalação antes de produção.
4. Se um segredo entrou no Git, não presumir que removê-lo do último commit ou reescrever histórico o tornou seguro: primeiro revogar. A limpeza de histórico e de cópias exige procedimento e autorização específicos.

## Verificação e limitações

Revisar mudanças e fixtures antes de publicar; implementar detecção automatizada de segredos e dependências como tarefas de segurança/infraestrutura separadas. Nunca enviar segredos encontrados para ferramentas externas ou logs de CI. Os testes e a revisão de segurança devem verificar erros, logs, configuração, backups e limites de acesso antes de qualquer implantação real.

Relacionados: [Segurança](../../SECURITY.md), [AuthN/AuthZ](AUTHZ.md), [Threat model](THREAT-MODEL.md) e [backlog](../TODO.md).

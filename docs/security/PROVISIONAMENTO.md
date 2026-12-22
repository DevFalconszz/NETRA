> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Segurança](../../SECURITY.md) · [Ameaças](THREAT-MODEL.md) · [ADR 0007](../adr/0007-master-client.md) · [ADR 0009](../adr/0009-identidade-core-fixacao-chave.md)

# Primeiro provisionamento do Core (`SETUP-01`)

Especificação do que o assistente `python -m app.setup` faz e do que ele **não** garante. É design e evidência de testes; não é revisão de segurança independente.

## Escopo e acesso

> **Atualização (Central de Comando).** Além do terminal, o primeiro provisionamento também pode ser feito pela [Central de Comando](../operations/CENTRAL.md): uma página **local** (`127.0.0.1`, token por execução, `Host`/`Origin` verificados) que chama o mesmo assistente. A garantia continua: **não existe rota de provisionamento na API do Core** (teste automatizado). O que muda é o canal local: a senha trafega em HTTP **no loopback** do próprio computador e quem controla a conta do sistema já controla o banco (mesmo limite do terminal).

- Executa **apenas no terminal do computador do Core**, por quem já tem acesso ao sistema e ao arquivo do banco. Não existe endpoint HTTP, porta ou token de provisionamento (há teste que falha se uma rota de instalação aparecer).
- Criar o administrador exige terminal interativo (TTY). Um TTY pode ser remoto (SSH); por isso a proteção real é o acesso ao host: quem consegue executar o assistente já controla o banco.
- Não há senha padrão. A senha tem 12–256 caracteres e é digitada duas vezes sem eco.

## Sequência e interrupções

1. Verifica que o par chave/certificado está completo ou ausente (par incompleto aborta, sem alterar nada).
2. Exige diretório privado para o banco e protege o arquivo em `0600` (POSIX); não altera permissões de diretórios existentes.
3. Aplica migrações (idempotente).
4. Gera o certificado **somente se ausente e a instalação ainda não estiver inicializada**; caso exista, preserva-o e verifica sua correspondência com a chave. Se a identidade de uma instalação inicializada estiver ausente, interrompe e pede restauração do backup.
5. Se a instalação já foi inicializada, encerra sem pedir administrador.
6. Cria o administrador e grava o marcador de conclusão **na mesma transação**, por último.

Qualquer falha antes do passo 6 deixa a instalação não inicializada e a reexecução é segura. Falha no passo 6 não grava nada (rollback). Cancelar na pergunta do administrador mantém o certificado já criado, para que a retomada preserve a impressão digital.

## Concorrência

O passo 6 usa `BEGIN IMMEDIATE` do SQLite: duas execuções simultâneas não criam dois administradores; a segunda recebe "indisponível". Testado em `test_setup_admin.py`.

## Ameaças consideradas

| Ameaça | Tratamento | Risco residual |
|:--|:--|:--|
| Outro usuário local lê o banco ou a chave | Permissões 0700/0600 e recusa de chave legível por outros no `app.serve` | No Windows, depende de ACL configurada pelo operador |
| Provisionar remotamente por HTTP | Não existe superfície HTTP | Quem tem shell no host pode executar |
| Reprovisionar para virar administrador | Marcador na mesma transação; exclusão de usuário não reabre | Quem edita o SQLite diretamente já controla o banco |
| Trocar a identidade do Core sem perceber | Certificado preservado; troca de chave exige novo cadastro no app | Backup da chave é responsabilidade do operador |
| Senha fraca | Mínimo de 12 caracteres | Sem verificação de vazamento ou entropia |

## Fora de escopo

Recuperação de administrador perdido, nome da instalação, banco não-SQLite, assistente gráfico, e revisão de segurança independente.

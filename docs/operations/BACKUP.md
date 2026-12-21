> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Serviço](SERVICO.md) · [Runbook](../RUNBOOK.md) · [Backlog](../TODO.md) · [Segurança](../../SECURITY.md)

# Backup e restauração do Core (`INFRA-09`, `OPS-03`)

> [!WARNING]
> **Ensaiado só localmente, com dados sintéticos** (banco migrado, backup cifrado, restauração em outro diretório, conferência de dados e `health/ready`). Ainda não foi ensaiado em um host de produção, nem com agendamento, retenção ou cópia externa.

`python -m app.backup` cria e restaura um arquivo único com o banco SQLite (cópia consistente pela API de backup do SQLite, validada com `integrity_check`) e, opcionalmente, a **identidade TLS** do Core (chave e certificado). Sem a chave, é preciso refazer o cadastro de identidade em todos os celulares ([ADR 0009](../adr/0009-identidade-core-fixacao-chave.md)).

## Comandos

Execute a partir de `server/`, com as mesmas variáveis `NETRA_*` do Core (o banco vem de `NETRA_DATABASE_URL`).

```bash
export NETRA_BACKUP_PASS='...senha forte, guardada fora do backup...'
# Criar (banco + identidade TLS), cifrado:
../.venv/bin/python -m app.backup create ~/netra-backup-$(date +%F).nbk --tls-dir ~/netra-tls --passphrase-env NETRA_BACKUP_PASS
# Verificar sem restaurar (soma de verificação, integridade do banco):
../.venv/bin/python -m app.backup verify ~/netra-backup-AAAA-MM-DD.nbk --passphrase-env NETRA_BACKUP_PASS
# Restaurar em um destino novo:
../.venv/bin/python -m app.backup restore ~/netra-backup-AAAA-MM-DD.nbk --db-path /var/lib/netra/netra.db --tls-dir /etc/netra/tls --passphrase-env NETRA_BACKUP_PASS
```

`--ask-passphrase` pede a senha no terminal. Pare o Core antes de restaurar.

## Garantias e limites

- **Cifra:** AES-256-GCM com chave derivada por scrypt. Como o backup pode conter a chave privada do Core, a cifra é **exigida** quando `--tls-dir` é usado; texto claro só com `--allow-plaintext`. **A senha não é recuperável:** sem ela o backup é inútil.
- **Integridade:** o manifesto traz o SHA-256 de cada parte; adulteração, senha incorreta, arquivo truncado e conteúdo inesperado (por exemplo, caminhos fora do esperado) são recusados antes de qualquer escrita.
- **Sem sobrescrita silenciosa:** `create` recusa arquivo existente; `restore` recusa destino existente. Com `--force`, o conteúdo anterior é **movido** para `*.bak-<data>`, não apagado.
- **Permissões:** banco e chave restaurados com `0600`; diretórios novos com `0700` (POSIX). No Windows, proteja a pasta com ACL.
- **O arquivo de backup contém dados da rede.** Guarde-o em local protegido e, de preferência, fora do computador do Core.

## O que falta

Agendamento, retenção e rotação, cópia para outro local, ensaio em host real (Linux e Windows), restauração entre versões com migração, e backup de outros bancos além de SQLite.

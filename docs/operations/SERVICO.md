> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Runbook](../RUNBOOK.md) · [Backlog](../TODO.md) · [Segurança](../../SECURITY.md)

# Core como serviço do sistema

> [!WARNING]
> **Experimental e não validado em instalação real.** A unit systemd passou em `systemd-analyze verify`, mas nenhum serviço foi instalado, reiniciado ou atualizado de ponta a ponta. O Windows tem apenas orientação. Não exponha o Core à internet; veja [ADR 0006](../adr/0006-gateway-acesso-remoto.md).

O serviço executa `python -m app.serve` (HTTPS obrigatório, [ADR 0009](../adr/0009-identidade-core-fixacao-chave.md)) com o certificado gerado por `app.tls_setup`. As migrações rodam antes de cada início; se falharem, o serviço não sobe.

## Linux (systemd) — OPS-11

Arquivos: [`netra-core.service`](../../infrastructure/linux/netra-core.service) e [`core.env.example`](../../infrastructure/linux/core.env.example). Passos, como administrador:

```bash
# 1. Usuário sem login e código em /opt/netra
sudo useradd --system --home /var/lib/netra --shell /usr/sbin/nologin netra
sudo git clone https://github.com/DevFalconszz/NETRA.git /opt/netra
cd /opt/netra && sudo make install            # cria .venv e instala o Core

# 2. Configuração (0640 root:netra) e diretório de estado
sudo install -d -m 0750 -o root -g netra /etc/netra
sudo install -m 0640 -o root -g netra infrastructure/linux/core.env.example /etc/netra/core.env
sudo install -d -m 0750 -o netra -g netra /var/lib/netra

# 3. Certificado e impressão digital (guarde-a para conferir no app)
sudo install -d -m 0700 -o netra -g netra /etc/netra/tls
sudo -u netra /opt/netra/.venv/bin/python -m app.tls_setup --dir /etc/netra/tls --name <nome-ou-IP-do-core>

# 4. Migrar e criar o primeiro administrador (interativo; sem senha padrão)
cd /opt/netra/server
sudo -u netra env $(grep -v '^#' /etc/netra/core.env | xargs) /opt/netra/.venv/bin/alembic upgrade head
sudo -u netra env $(grep -v '^#' /etc/netra/core.env | xargs) /opt/netra/.venv/bin/python -m app.setup_admin

# 5. Instalar e iniciar
sudo install -m 0644 /opt/netra/infrastructure/linux/netra-core.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now netra-core
sudo systemctl status netra-core --no-pager && journalctl -u netra-core -n 50 --no-pager
```

Rede: a unit escuta em `0.0.0.0:8443`. Libere a porta apenas para a rede local no firewall do host (por exemplo, `ufw allow from <sub-rede> to any port 8443 proto tcp`). Para restringir a uma interface, troque `--host`.

**Upgrade e retorno:** pare o serviço, faça backup de `/var/lib/netra` e `/etc/netra`, atualize o código (`git pull && make install`) e inicie; as migrações rodam no início. Para voltar, restaure o backup e o commit anterior. Migrações não têm rebaixamento automático garantido.

**Backup:** `/var/lib/netra/netra.db` (SQLite) e `/etc/netra/tls/netra-core.key`. Sem a chave, é preciso refazer o cadastro de identidade em todos os celulares. O backup contém dados da rede e deve ser protegido.

## Windows — OPS-12 (orientação, não validada)

Não há instalador nem serviço testado. Caminhos possíveis, a validar:

- **Tarefa agendada** na inicialização do sistema, executando `python -m app.serve --tls-dir <pasta> --host 0.0.0.0 --port 8443` com conta de serviço sem privilégios.
- **Wrapper de serviço** de terceiros (por exemplo, NSSM) apontando para o mesmo comando.

Requisitos: Python 3.10+, `pip install -e "./server[tls]"` em um ambiente virtual, pasta de dados e de TLS com ACL restrita à conta do serviço (o `chmod 600` não tem efeito no Windows), regra de firewall do Windows só para a rede local e migrações executadas antes do primeiro início (`alembic upgrade head` em `server\`). Instalação, reinício, atualização e recuperação ainda precisam ser testados.

## O que falta

Assistente de primeiro provisionamento (`SETUP-01..04`), integração com `systemd` para notificação de prontidão, rotação de logs, monitoramento do serviço (`OPS-05`), backup/restore ensaiado (`OPS-03`) e teste em Linux e Windows reais.

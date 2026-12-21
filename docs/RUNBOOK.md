> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Core](../server/README.md) · [Exemplos da API](API.md)

# 🚀 NETRA · Execução local e em container

Roteiro linear para colocar o Core no ar em ambiente **descartável** e verificar o que responde. Ele cobre o que existe hoje: saúde, autenticação experimental e leitura de inventário, métricas, incidentes e auditoria.

> [!WARNING]
> Nada aqui é instrução de produção. Não há TLS configurado por padrão, proxy confiável, backup, recuperação nem serviço de inicialização. O protótipo Android ainda não foi validado em dispositivo. Os usuários e dados do seed são sintéticos. Use um banco local que possa ser apagado.

## Pré-requisitos

| Item | Necessário para | Observação |
|:--|:--|:--|
| Python 3.10+ | Caminho local e testes | `python3 --version` |
| Git | Clonar o repositório | — |
| Docker + Compose | Caminhos de container | Opcional; a imagem foi validada localmente |
| `curl` | Verificação manual | Opcional |

## Caminho A — local em cinco passos

### 1. Clonar e instalar

```bash
git clone https://github.com/DevFalconszz/netra.git
cd netra
python3 -m venv .venv
.venv/bin/pip install -e './server[dev]'
```

### 2. Aplicar as migrações

```bash
cd server
../.venv/bin/alembic upgrade head
```

O banco padrão é `server/data/netra.db` e é ignorado pelo Git. Sem migração, `GET /health/ready` responde `503` de propósito.

### 3. Escolher a origem dos dados

Os dois caminhos abaixo são **mutuamente exclusivos** no mesmo banco.

**Opção A1 — dados sintéticos (recomendado para explorar as rotas):**

```bash
../.venv/bin/python -m app.seed
```

Carrega as [fixtures](../contracts/fixtures/README.md) em um banco vazio e recusa rodar de novo se houver dados. Os usuários sintéticos têm hashes inválidos de propósito: **não permitem login**. Use este banco para testes automatizados e verificações de saúde; para experimentar a API autenticada, escolha a opção A2 em outro banco vazio. Não crie sessões contornando o login.

**Opção A2 — primeiro admin experimental (banco vazio):**

```bash
../.venv/bin/python -m app.setup_admin
```

O comando exige terminal interativo, banco migrado e nenhum usuário. Ele pede o usuário e solicita a senha sem eco, cria um `admin` e bloqueia novas execuções na mesma instalação. Depois disso, use `POST /auth/login` normalmente. Não há endpoint HTTP de setup. Não execute o seed completo depois do provisionamento.

Para testar dados sintéticos com login, após o setup e apenas em banco de desenvolvimento descartável e com inventário vazio, execute:

```bash
../.venv/bin/python -m app.demo_dataset
```

A carga insere ativos, métricas e incidentes sintéticos sem criar usuários ou sessões; atores dos eventos fictícios ficam sem identificação. Ela recusa outras condições de ambiente, inventário existente e repetição; não apaga dados. Registra a importação e faz rollback se houver falha. As datas são fixas, não indicam coleta recente.

### 4. Subir o Core

```bash
../.venv/bin/uvicorn app.main:app --reload --port 8000 --no-access-log
```

O access log do Uvicorn é omitido porque registraria a query string; o Core emite sua própria linha JSON com `trace_id`.

### 5. Verificar

Em outro terminal:

```bash
curl -s http://127.0.0.1:8000/api/v1/health
curl -s http://127.0.0.1:8000/api/v1/health/ready
```

`health` deve retornar `200`; `ready` só retorna `200` com banco e migrações aplicadas.

Na opção A2, use `POST /auth/login` pela interface interativa em `http://127.0.0.1:8000/api/v1/docs` com o administrador criado. Nas rotas protegidas, informe o cabeçalho `Authorization` com `Bearer` seguido do access token recebido. Não compartilhe nem registre senha ou tokens. A lista de ativos estará vazia se a carga de demonstração não tiver sido executada. O [guia da API](API.md) descreve os pedidos e respostas.

Swagger UI fica em `http://127.0.0.1:8000/api/v1/docs`. Exemplos completos de request/response estão em [API.md](API.md).

Para recomeçar, prefira configurar outro arquivo SQLite vazio. Apague o banco anterior somente se for descartável e você tiver certeza de que não precisa dos dados. Não use seed e `setup_admin` no mesmo banco.

## Caminho B — Docker

```bash
docker build -t netra-core:local server
docker volume create netra-runbook-data
docker run --rm --name netra-runbook -p 127.0.0.1:8080:8080 -v netra-runbook-data:/app/data netra-core:local
```

Em outro terminal:

```bash
curl -s http://127.0.0.1:8080/api/v1/health/ready
```

A imagem aplica as migrações no start e roda como UID 10001 (`netra`); o volume precisa ser gravável por esse UID. Ela **não** provisiona usuário inicial nem inclui TLS, proxy ou backup. Para criar o primeiro admin, em outro terminal execute `docker exec -it netra-runbook python -m app.setup_admin`; o comando exige TTY. O volume persiste após a parada do container.

## Caminho C — Docker Compose

```bash
NETRA_PORT=18081 docker compose up --build -d
curl -s http://127.0.0.1:18081/api/v1/health/ready
docker compose logs -f core
```

Interrompa os logs com Ctrl+C. `docker compose down` para os serviços e mantém o volume nomeado; `docker compose down -v` também apaga os dados do volume e só deve ser usado se forem descartáveis. O Compose publica apenas em `127.0.0.1`; `NETRA_PORT` permite escolher outra porta. Ele não executa seed nem provisiona admin.

## Verificações automáticas

Da raiz, com GNU Make e Python 3.10+, `make install` cria ou reutiliza `.venv` e instala as ferramentas. `make help` lista os atalhos; `make check` executa lint, verificações locais de documentação, fixtures, contrato e testes. Para verificar também a compatibilidade, instale o `oasdiff` 1.42.0 e execute `OASDIFF_BIN=/caminho/oasdiff make compatibility`. A variável `VENV` permite selecionar outro ambiente virtual. Esses atalhos usam shell Unix; Windows ainda não foi validado. Eles não apagam bancos ou volumes.

Sem Make, da raiz e com o virtualenv criado:

```bash
.venv/bin/ruff check server scripts contracts/fixtures/validate.py
.venv/bin/python scripts/check_contracts.py
OASDIFF_BIN=/caminho/oasdiff .venv/bin/python scripts/test_api_compatibility.py

cd server
../.venv/bin/pytest
```

O workflow [Contracts & Core tests](../.github/workflows/contracts.yml) roda lint, contrato, fixtures, compatibilidade e a suíte. Estratégia e lacunas estão em [QUALITY.md](QUALITY.md).

## Primeiro uso e HTTPS com identidade do Core

Para configurar banco, certificado e administrador de uma vez, instale as dependências conforme o passo 1 acima e execute a partir de `server/` (use um banco novo, sem seed de usuários):

```bash
../.venv/bin/python -m app.setup --tls-dir "$HOME/netra-tls" --name <IP-privado-do-PC>
../.venv/bin/python -m app.demo_dataset
../.venv/bin/python -m app.serve --tls-dir "$HOME/netra-tls" --host 0.0.0.0 --port 8443
```

Substitua `<IP-privado-do-PC>` pelo endereço da interface local, sem os sinais `< >`. A carga é apenas sintética e exige ambiente de desenvolvimento e inventário vazio. O endereço acessado pelo app deve constar no certificado. Use a mesma pasta `server/` para manter o mesmo banco SQLite relativo. Veja a [especificação](security/PROVISIONAMENTO.md). Os comandos abaixo fazem as etapas isoladamente.

Para o app confiar no seu Core sem instalar CA no celular ([ADR 0009](adr/0009-identidade-core-fixacao-chave.md)). Requer o extra `tls` (já incluso em `make install`; fora dele: `pip install -e './server[tls]'`).

```bash
# Gera chave (0600) e certificado; use o nome DNS e/ou IP pelo qual o celular acessará o Core.
.venv/bin/python -m app.tls_setup --dir ~/netra-tls --name core.local --name 192.168.0.10
# Exibe de novo a impressão digital a qualquer momento:
.venv/bin/python -m app.tls_setup --dir ~/netra-tls --show
# Sobe o Core com HTTPS (a partir da raiz; recusa chave legível por outros usuários):
.venv/bin/python -m app.serve --tls-dir ~/netra-tls --host 0.0.0.0 --port 8443
```

Compare a impressão digital exibida com a mostrada pelo app antes de confirmar. Renovar com `--renew` mantém a chave e a identidade; apagar a chave exige novo cadastro nos celulares. Guarde `netra-core.key` com acesso restrito (no Windows, ajuste a ACL do diretório) e não a versione. `--check` valida sem iniciar. Ligar `--host 0.0.0.0` expõe o Core na rede local: só faça em rede confiável e nunca na internet. Fluxo de cadastro no aparelho ainda não validado.

Para executar o Core como serviço no boot, veja [Core como serviço](operations/SERVICO.md) (experimental).

## Problemas comuns

| Sintoma | Causa provável | Ação |
|:--|:--|:--|
| `503 not_ready` em `/health/ready` | Migração pendente ou banco ausente | `../.venv/bin/alembic upgrade head` |
| `429` no login | Limite de tentativas por origem/usuário | Aguarde a janela de cinco minutos |
| Seed recusa a execução | Banco já contém dados | Use outro banco vazio |
| `setup_admin` recusa | Já existe usuário ou setup concluído | Use outro banco; não reverta a migração como atalho |
| Container não escreve no volume | UID 10001 sem permissão | Ajuste o dono/permissão do diretório do volume |
| Porta ocupada | Outro processo em 8080/8000 | Troque `--port` ou use `NETRA_PORT` no Compose |

## O que este roteiro não cobre

- Instalação validada como serviço, inicialização automática, atualização e recuperação.
- Proxy reverso, WireGuard ou acesso remoto validado.
- Coleta real de UniFi, pfSense ou switches.
- Validação em aparelho do aplicativo Android, notificações e uso offline.
- Qualquer operação de escrita em equipamento.

Esses itens estão no [backlog](TODO.md), com estado explícito. Se um comando deste roteiro divergir da realidade, o roteiro está errado: corrija-o junto com o código.

## Veja também

- [Core: referência técnica](../server/README.md)
- [Exemplos da API](API.md)
- [Contratos](../contracts/README.md)
- [Estratégia de testes](QUALITY.md)
- [ADR 0007 — Master–Client](adr/0007-master-client.md)

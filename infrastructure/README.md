> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# Infrastructure

Infraestrutura de desenvolvimento e deploy futuros. Não presumir que uso de contêineres torna acesso remoto seguro.

## Compose local (`INFRA-03`)

O [`compose.yaml`](../compose.yaml) sobe o Core em `127.0.0.1:8080` com volume nomeado para o SQLite; `NETRA_PORT` troca a porta do host. A porta fica restrita à máquina local; não há TLS, proxy, usuário inicial, scheduler nem backup.

```bash
docker compose up --build -d
curl http://127.0.0.1:8080/api/v1/health/ready
docker compose logs -f core
docker compose down          # mantém o volume
docker compose down -v       # remove também o banco local
```

O container aplica as migrações na inicialização e roda com UID 10001. `down -v` apaga o banco de desenvolvimento; não use em dados que precisem ser preservados.

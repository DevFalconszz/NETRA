> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Documentação](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Pitch](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# NETRA — Visão e arquitetura

## Objetivo
Centralizar o monitoramento de infraestrutura de rede autorizada e, em fases futuras, operações de recuperação supervisionadas.

## Arquitetura proposta
```text
Android (Kotlin) -> Gateway HTTPS autenticado -> NETRA Core (FastAPI)
                                                |-> Sentinel
                                                |-> Adapters (pfSense/UniFi)
                                                |-> Inventário / eventos / auditoria
                                                |-> Automação supervisionada (futura)
```

## Subsistemas
- **Mobile:** dashboard, incidentes e status de conexão.
- **Core:** identidade, autorização, inventário e contratos de API.
- **Sentinel:** monitoramento, telemetria, alertas.
- **Modules:** adaptadores por fornecedor testáveis com mocks.
- **Gateway:** acesso remoto seguro, sem exposição direta de consoles.
- **Automation:** ações limitadas e previamente aprovadas.
- **Hardware / Console:** extensões opcionais futuras.

## Tecnologias candidatas
Android Kotlin + XML Views, Python + FastAPI, SQLite para protótipo local, REST JSON e WebSocket somente se necessário. API 23 como alvo inicial **a validar**.

## MVP
API local, endpoints de saúde, dados sintéticos, dashboard móvel, alertas fictícios, testes. **Somente leitura.**

## Fora do MVP
Execução remota arbitrária, controle físico e automação destrutiva, acesso WAN direto a pfSense ou UniFi.

## Decisões em aberto
Autenticação, persistência de produção, método de gateway/túnel, compatibilidade dos equipamentos, licença, nome de pacote Android.

Para documentar como a internet funciona em cada local, parta de [docs/network-site-template](network-site-template/README.md). Preencha a cópia real em repositório privado.

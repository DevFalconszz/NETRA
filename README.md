<div align="center">

![NETRA — Identidade](assets/netra-banner.svg)

# NETRA
**Network Engineering, Telemetry, Recovery & Automation**

*Your infrastructure. One control point.*

[![Projeto: conceito](https://img.shields.io/badge/estado-conceito-8b5cf6?style=flat-square)](ROADMAP.md)
[![Versão](https://img.shields.io/badge/vers%C3%A3o-0.1.0--dev-2563eb?style=flat-square)](CHANGELOG.md)
[![Arquitetura](https://img.shields.io/badge/arquitetura-mobile--first-06b6d4?style=flat-square)](docs/PROJECT.md)
[![MVP](https://img.shields.io/badge/MVP-somente%20leitura-16a34a?style=flat-square)](ROADMAP.md)

</div>

> [!NOTE]
> **NETRA · Navegação principal**  
> [🏠 Visão geral](README.md) · [📚 Documentação](docs/README.md) · [🏗️ Arquitetura](docs/PROJECT.md) · [🧭 Redes locais](docs/network-site-template/README.md) · [🗺️ Roadmap](ROADMAP.md) · [🎯 Pitch](docs/PITCH.md) · [🛡️ Segurança](SECURITY.md) · [🌐 Website (código)](docs/index.html)

## Uma plataforma para entender redes de ponta a ponta

NETRA é uma proposta de plataforma **mobile-first, modular e auto-hospedada** para observabilidade, inventário e documentação de infraestruturas sob administração autorizada. O objetivo é transformar informações dispersas em uma visão técnica consistente — sem depender de abrir vários consoles para entender o estado da rede.

> **Estado real:** a identidade, a documentação e a landing page estática estão no GitHub. O backend, o aplicativo Android e as integrações operacionais ainda **não foram implementados**.

### Visão do produto

| Pilar | O que se pretende entregar |
|:--|:--|
| **Observabilidade** | Saúde dos equipamentos, métricas, histórico e alertas. |
| **Contexto da rede** | Topologia física/lógica, VLANs, portas, serviços e dependências. |
| **Acesso móvel** | Dashboard Android leve conectado a um backend seguro. |
| **Integrações** | Adaptadores independentes para fornecedores autorizados. |
| **Automação responsável** | Operações futuras com aprovação, limites e auditoria. |

## Como a arquitetura se conecta

![Diagrama conceitual NETRA](assets/netra-architecture.svg)

```text
    Android / Kotlin
           │
    Gateway HTTPS autenticado
           │
   NETRA Core / FastAPI
       ├── Sentinel: telemetria e alertas
       ├── Inventário e documentação
       ├── Adaptadores: pfSense / UniFi / outros
       └── Automação supervisionada (futura)
```

**A primeira entrega será somente leitura e usará dados sintéticos.** A administração remota real depende de autenticação, autorização, auditoria e revisão de segurança.

## Acesse por objetivo

| Quero... | Começar aqui |
|:--|:--|
| **Apresentar o NETRA em um pitch** | [Roteiro de pitch](docs/PITCH.md) · [Página estática no código](docs/index.html) |
| **Entender o projeto e a arquitetura** | [Projeto técnico](docs/PROJECT.md) · [Roadmap](ROADMAP.md) |
| **Mapear uma instalação de rede** | [Modelo de documentação com DEFAULT](docs/network-site-template/README.md) |
| **Ver o caminho da internet na instalação** | [Topologia e explicação](docs/network-site-template/TOPOLOGY.md) · [WAN/LAN](docs/network-site-template/WAN-LAN.md) |
| **Contribuir ou usar IA no desenvolvimento** | [AGENTS.md](AGENTS.md) · [CONTRIBUTING.md](CONTRIBUTING.md) |
| **Conhecer identidade, segurança e decisões** | [Identidade](docs/branding/IDENTITY.md) · [Segurança](SECURITY.md) · [Changelog](CHANGELOG.md) |

### Componentes planejados

| Área | Papel | Diretório |
|:--|:--|:--|
| **Mobile** | Interface Android | [apps/mobile](apps/mobile/README.md) |
| **Core** | API, autenticação, inventário | [server](server/README.md) |
| **Sentinel / Modules** | Métricas, alertas e adaptadores | [modules](modules/README.md) |
| **Contracts** | Schemas e contratos tipados | [contracts](contracts/README.md) |
| **Console / Hardware** | Extensões opcionais | [apps/console](apps/console/README.md) · [hardware](hardware/README.md) |
| **Infraestrutura e testes** | Deploy, validação e ferramentas | [infrastructure](infrastructure/README.md) · [tests](tests/README.md) |

## Roadmap

- **Fase 0 — Fundação documental:** ✅ especificações, marca, modelos e website em código.
- **Fase 1 — Protótipo:** ⏳ FastAPI, contratos e Android com dados simulados.
- **Fase 2 — Observabilidade:** planejada, com integrações autorizadas.
- **Fase 3 — Gateway seguro:** planejada, após validação de segurança.
- **Fase 4 — Operações supervisionadas:** etapa futura.

Acompanhe as tarefas em [Issues](https://github.com/DevFalconszz/netra/issues).

## Website e apresentação

A landing page responsiva está em **[docs/index.html](docs/index.html)**. O projeto inclui um workflow de deploy em [GitHub Actions](.github/workflows/deploy-pages.yml), mas a **publicação efetiva do endereço precisa ser verificada nas configurações do GitHub Pages**.

- **Endereço previsto:** https://devfalconszz.github.io/netra/
- **[Orientações de publicação e verificação](docs/PAGES.md)**

## Privacidade e participação

Este repositório é **público**. O modelo `docs/network-site-template/` contém apenas valores `DEFAULT` e exemplos reservados para documentação. Inventários, topologias e configurações reais devem ficar em armazenamento **privado com acesso restrito**. Não publique credenciais, IPs de produção ou dados pessoais.

A licença ainda não foi definida; repositório público não significa automaticamente licença open source.

<div align="center">

---

**NETRA** · Visibilidade. Contexto. Operação responsável.  
[Documentação](docs/README.md) · [Pitch](docs/PITCH.md) · [Roadmap](ROADMAP.md) · [Segurança](SECURITY.md)

</div>

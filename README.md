> [!IMPORTANT]
> **🧭 Central de navegação — NETRA**
>
> | Visão do projeto | Produto | Planejamento | Padrões |
> |:--|:--|:--|:--|
> | [🏠 Início](README.md) | [🏗️ Arquitetura](docs/PROJECT.md) | [🗺️ Roadmap](ROADMAP.md) | [🛡️ Segurança](SECURITY.md) |
> | [🌐 Pitch / Pages](https://devfalconszz.github.io/netra/) | [📡 Modelo da rede](docs/network-site-template/README.md) | [🧠 Agentes IA](AGENTS.md) | [🎨 Identidade](docs/branding/IDENTITY.md) |
> | [📚 Índice docs](docs/README.md) | [⚙️ Core](server/README.md) | [📝 Changelog](CHANGELOG.md) | [🤝 Contribuir](CONTRIBUTING.md) |

<div align="center">

[![NETRA — Banner](assets/netra-banner.svg)](https://devfalconszz.github.io/netra/)

# NETRA
### Network Engineering, Telemetry, Recovery & Automation
**Your infrastructure. One control point.**

[![Status: Foundation](https://img.shields.io/badge/status-foundation-7c3aed?style=for-the-badge)](ROADMAP.md)
[![Version: 0.1.0-dev](https://img.shields.io/badge/version-0.1.0--dev-2563eb?style=for-the-badge)](CHANGELOG.md)
[![Android: Planned](https://img.shields.io/badge/Android-planned-06b6d4?style=for-the-badge)](apps/mobile/README.md)
[![Core: Planned](https://img.shields.io/badge/FastAPI-planned-0d9488?style=for-the-badge)](server/README.md)

**[🌐 Landing page (GitHub Pages)](https://devfalconszz.github.io/netra/)** · **[📖 Documentação](docs/README.md)** · **[🗺️ Roadmap](ROADMAP.md)** · **[🧠 AI Agents](AGENTS.md)**

</div>

<p align="center"><img src="assets/netra-logo.svg" alt="NETRA, símbolo e logotipo" width="420"></p>

## ✨ O que é o NETRA?

O **NETRA** é uma visão de plataforma **mobile-first, modular e auto-hospedada** para centralizar a observabilidade de infraestrutura de redes sob administração autorizada. A proposta reúne contexto técnico, telemetria, inventário, alertas e documentação em um único ponto de controle.

A primeira entrega de software será **somente leitura**, com backend e Android alimentados por dados simulados. Controle remoto e automação sensível são objetivos posteriores e dependem de projeto de segurança, permissões específicas e testes.

## 🧩 Pilares do projeto

| 📊 Observabilidade | 🗂️ Inventário e redes | 📱 Mobile-first |
|:--|:--|:--|
| Indicadores de saúde, telemetria, alertas e incidentes **planejados**. | Ativos, conexões, serviços, VLANs e topologia em documentos versionáveis. | App Android leve, com backend centralizando processamento e integração. |

| 🔌 Integrações | 🔒 Segurança | 🤖 Automação |
|:--|:--|:--|
| Adaptadores independentes para pfSense, UniFi e fornecedores autorizados. | Gateway autenticado, privilégios mínimos, TLS, revisão e auditoria. | Operações supervisionadas **futuras**, nunca execução arbitrária. |

## 🏗️ Arquitetura proposta

```mermaid
flowchart LR
    M["📱 NETRA Mobile<br/>Android · Kotlin"] -->|"HTTPS + identidade"| G["🛡️ Gateway"]
    G --> C["⬡ NETRA Core<br/>FastAPI"]
    C --> S["📊 Sentinel"]
    C --> D["🗂️ Inventário / Auditoria"]
    C --> A["🔌 Adaptadores"]
    A -.-> F["pfSense / UniFi<br/>autorizados"]
    C -.-> R["🤖 Recuperação<br/>supervisionada futura"]
    classDef primary fill:#1e3a8a,stroke:#06b6d4,color:#fff;
    classDef secondary fill:#172036,stroke:#64748b,color:#f8fafc;
    class M,G,C primary;
    class S,D,A,F,R secondary;
```

## 🧭 Documentação conectada

| Documento | Finalidade | Acesso |
|---|---|---|
| **Visão técnica** | Escopo, módulos, decisões em aberto e arquitetura | [Abrir →](docs/PROJECT.md) |
| **Mapa de rede** | Template reutilizável com valores `DEFAULT` | [Abrir →](docs/network-site-template/README.md) |
| **Topo física/lógica** | Diagramas Mermaid e fluxo da internet | [Abrir →](docs/network-site-template/TOPOLOGY.md) |
| **Pitch interativo** | Landing page responsiva para apresentação do conceito | [Abrir →](docs/index.html) |
| **Roteiro do pitch** | Apresentação de 2 minutos e critérios de validação | [Abrir →](docs/PITCH.md) |
| **Tarefas e etapas** | Issues abertas do projeto | [Abrir →](https://github.com/DevFalconszz/netra/issues) |
| **Agentes de IA** | Normas para colaboradores e agentes de programação | [Abrir →](AGENTS.md) |
| **Segurança** | Princípios e restrições de operação | [Abrir →](SECURITY.md) |

## 📍 Onde estamos

```text
[●] Fundação e documentação
[ ] Protótipo Core + API (somente leitura)
[ ] Aplicativo Android com dados sintéticos
[ ] Telemetria e adaptadores verificados
[ ] Gateway seguro / autorização robusta
[ ] Operações supervisionadas
```

> [!NOTE]
> **Transparência:** ainda não há produto executável, métricas comprovadas ou integrações ativas. O repositório contém documentação e site de apresentação do conceito. O GitHub Pages precisa estar habilitado em `Settings → Pages → Deploy from a branch → main → /docs` para o domínio começar a funcionar. [Instruções de publicação](docs/PAGES.md).

<details>
<summary><strong>📂 Explorar os componentes e diretórios</strong></summary>

| Área | Descrição |
|---|---|
| [apps/mobile](apps/mobile/README.md) | Aplicativo Android |
| [apps/console](apps/console/README.md) | Console web opcional |
| [server](server/README.md) | NETRA Core |
| [modules](modules/README.md) | Adaptadores por fornecedor |
| [contracts](contracts/README.md) | Contratos da API |
| [hardware](hardware/README.md) | Hardware opcional |
| [infrastructure](infrastructure/README.md) | Infraestrutura e deploy |
| [tests](tests/README.md) | Estratégia de testes |
| [scripts](scripts/README.md) | Scripts de desenvolvimento |
| [assets](assets/README.md) | Marca e artes vetoriais |

</details>

## 🔐 Segurança e documentação de redes

O template `docs/network-site-template` é **fictício** e deve permanecer assim neste repositório público. Para criar o dossiê de um local real, faça uma cópia em ambiente privado, com acesso restrito. Não publique credenciais, IPs WAN de produção, dados pessoais, MACs, números de série ou topologias internas sensíveis.

## 🤝 Participação

O NETRA está em planejamento. Leia [CONTRIBUTING.md](CONTRIBUTING.md) e [AGENTS.md](AGENTS.md) antes de propor alterações. A licença ainda não foi definida; repositório público **não significa** licença open source automaticamente.

---

<div align="center"><sub>NETRA · Observe. Understand. Control responsibly. · Fundação documental — 2026</sub></div>

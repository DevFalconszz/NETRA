<div align="center">

![NETRA — Identidade](assets/netra-banner.png)

# NETRA

**Network Engineering, Telemetry, Recovery & Automation**

*Your infrastructure. One control point.*

[![Website](https://img.shields.io/badge/website-online-00C896?style=flat-square&logo=githubpages&logoColor=white)](https://devfalconszz.github.io/NETRA/)
[![Pages](https://img.shields.io/github/actions/workflow/status/DevFalconszz/netra/deploy-pages.yml?label=deploy&style=flat-square)](https://github.com/DevFalconszz/netra/actions/workflows/deploy-pages.yml)
[![Testes](https://img.shields.io/github/actions/workflow/status/DevFalconszz/netra/contracts.yml?label=testes&style=flat-square)](https://github.com/DevFalconszz/netra/actions/workflows/contracts.yml)
[![Estado](https://img.shields.io/badge/estado-experimental-F6A623?style=flat-square)](ROADMAP.md)
[![Pré-release](https://img.shields.io/github/v/release/DevFalconszz/netra?include_prereleases&label=pr%C3%A9-release&style=flat-square&color=00A87E)](https://github.com/DevFalconszz/netra/releases)
[![Arquitetura](https://img.shields.io/badge/arquitetura-mobile--first-45E0A1?style=flat-square)](docs/PROJECT.md)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-a%20definir-263B35?style=flat-square)](#licença)

</div>

> [!NOTE]
> **NETRA · Navegação principal**  
> [🏠 Visão geral](README.md) · [📚 Documentação](docs/README.md) · [🗺️ Plano](docs/PLAN.md) · [✅ Backlog](docs/TODO.md) · [🏗️ Arquitetura](docs/PROJECT.md) · [🧭 Redes locais](docs/network-site-template/README.md) · [🎯 Pitch](docs/PITCH.md) · [🛡️ Segurança](SECURITY.md) · [🌐 Website](https://devfalconszz.github.io/NETRA/)

## O que é o NETRA?

NETRA é uma proposta de plataforma **modular e auto-hospedada**, com proposta de licenciamento open source, para observabilidade, documentação, diagnóstico e administração supervisionada de redes autorizadas. O repositório é público, mas **a licença ainda não foi escolhida**; não é software já licenciado como open source.

Na arquitetura **NETRA Master–Client**, cada instalação terá um **Core Master** em um computador Linux ou Windows e o **NETRA Mobile** como cliente Android. O Master deverá processar e armazenar dados, autenticar usuários e comunicar-se com equipamentos autorizados, mesmo com o app desconectado. O Android oferece a interface; o operador mantém as decisões. O app não acessará consoles diretamente nem receberá credenciais dos equipamentos. Suporte aos dois sistemas operacionais e funcionamento como serviço são planejados, ainda não validados.

> [!IMPORTANT]
> **Estado real, sem marketing:** a identidade visual, a documentação, o modelo de rede e a landing page estão publicados. Há um **Core experimental** (saúde, autenticação, inventário, métricas, incidentes, auditoria e integrações **somente leitura** com pfSense e UniFi), uma **Central de Comando** e um **app Android**, distribuídos como [pré-releases](https://github.com/DevFalconszz/netra/releases). A leitura foi exercitada em um pfSense real e em um UniFi Network real com conta local; o adaptador da API oficial do UniFi e todas as ações de escrita só foram testados contra equipamentos falsos. O app **não foi validado em aparelho**, autorização por recurso, revisão de segurança independente e acesso remoto seguem pendentes. Não é um produto pronto.

### O problema

Redes pequenas e médias costumam acumular equipamentos de fornecedores diferentes, VLANs criadas ao longo do tempo, serviços que ninguém sabe exatamente de quem dependem e uma documentação que envelhece mais rápido do que a infraestrutura. Quando algo falha, o diagnóstico vira arqueologia.

### A proposta

| Pilar | O que se pretende entregar |
|:--|:--|
| **Observabilidade** | Saúde dos equipamentos, métricas, histórico e alertas. |
| **Contexto da rede** | Topologia física/lógica, VLANs, portas, serviços e dependências. |
| **Acesso móvel** | Dashboard Android leve conectado a um backend seguro. |
| **Integrações** | Adaptadores independentes para fornecedores autorizados. |
| **Automação responsável** | Operações futuras com aprovação, limites e auditoria. |

## Planejamento executável

O caminho do conceito até uma versão operável está documentado em dois níveis: o **plano mestre** explica a estratégia, e o **backlog** lista o que fazer, em que ordem e com qual critério de aceitação.

A expansão para os módulos de infraestrutura, observabilidade e operações está planejada em [Evolução modular](docs/architecture/MODULAR.md); os módulos ainda não estão implementados como plataforma, e o aplicativo existente é experimental.

| Documento | Conteúdo |
|:--|:--|
| [🗺️ Plano mestre](docs/PLAN.md) | Marcos M0–M6, caminho crítico, riscos, decisões abertas e definição de pronto. |
| [✅ Backlog](docs/TODO.md) | Tarefas com ID, prioridade, dependências e critério de pronto. |
| [🧭 Roadmap](ROADMAP.md) | Visão resumida por fase, alinhada ao plano. |
| [📖 Glossário](docs/GLOSSARY.md) | Termos de produto, rede, segurança e operação. |

**Sequência de entrega:** M0 Fundação ✅ → M1 Definição → M2 MVP read-only → M3 Integrações reais → M4 Acesso remoto → M5 Operações supervisionadas → M6 Release 1.0.

> O backlog é vivo. Cada tarefa tem um ID estável (`CORE-01`, `SEC-04`, `MOB-06`…) que deve ser citado em issues, commits e PRs.

## Status em um relance

| Componente | Estado | Evidência |
|:--|:--|:--|
| Documentação e identidade | ✅ Publicadas | [docs/](docs/README.md) · [assets/](assets/README.md) |
| Plano e backlog | ✅ Publicados | [PLAN](docs/PLAN.md) · [TODO](docs/TODO.md) |
| Landing page estática | ✅ Publicada | [devfalconszz.github.io/NETRA](https://devfalconszz.github.io/NETRA/) |
| Deploy contínuo (GitHub Pages) | ✅ Ativo | [workflow](.github/workflows/deploy-pages.yml) |
| CI de contrato e testes | ✅ Ativo | [workflow](.github/workflows/contracts.yml) |
| Modelo de documentação de redes | ✅ Disponível | [network-site-template](docs/network-site-template/README.md) |
| NETRA Core / FastAPI | 🟡 Experimental | [server/](server/README.md) · leitura, autenticação, auditoria e integrações |
| Aplicativo Android | 🟡 Experimental; sem validação em dispositivo | [apps/mobile/](apps/mobile/README.md) · [pré-releases](https://github.com/DevFalconszz/netra/releases) |
| Adaptadores pfSense / UniFi | 🟡 Somente leitura; validação real parcial | [guia](docs/operations/INTEGRACOES.md) · [backlog](docs/TODO.md) (`ADP-03`, `ADP-04`, `ADP-16`) |
| NETRA Central de Comando | 🟡 Experimental (Linux e Windows) | [guia](docs/operations/CENTRAL.md) |
| Ações supervisionadas | 🟡 Experimentais, desligadas por padrão, testadas só com equipamentos falsos | [guia](docs/operations/ACOES.md) |

## Arquitetura em 30 segundos

![Diagrama conceitual NETRA](assets/netra-architecture.svg)

```mermaid
flowchart LR
    A["📱 NETRA Mobile<br/>Android · Kotlin"] -->|HTTPS + identidade| B["⬡ NETRA Core<br/>Python · FastAPI"]
    B --> C["◉ Sentinel<br/>telemetria e alertas"]
    B --> D["▦ Inventário<br/>documentação e eventos"]
    B --> E["⌁ Adaptadores<br/>pfSense · UniFi · outros"]
    B -.-> F["◇ Automação<br/>futura e supervisionada"]
    E -.->|somente leitura no MVP| G["Equipamentos<br/>autorizados"]
```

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

**O padrão é somente leitura.** Existe um **modo de interação** opcional e experimental, desligado por padrão e ligável só no computador do Core, para executar ações catalogadas com senha, confirmação, limites e auditoria ([guia](docs/operations/ACOES.md)); foi testado apenas contra equipamentos falsos. A administração remota real continua dependendo de revisão de segurança.

O Gateway é uma camada de acesso seguro: HTTPS do Core ou proxy no uso local e proxy protegido com controles adicionais no acesso remoto. Não é necessário instalar o NETRA no firewall nem dedicar uma placa a cada dispositivo; o Master usa conectividade, rotas e VLANs autorizadas. Veja o [ADR 0007](docs/adr/0007-master-client.md).

## Princípios de engenharia

- **Verdade antes de vitrine.** Todo estado é rotulado como planejado, implementado ou validado.
- **Seguro por padrão.** Nenhum console administrativo exposto diretamente à internet.
- **Móvel de verdade.** O app deve ser útil em aparelhos modestos, com baixo consumo de RAM e bateria.
- **Módulos desacoplados.** Um fornecedor novo não deve exigir reescrever o núcleo.
- **Documentação versionável.** Topologia, inventário e serviços vivem junto do código.
- **Dados sintéticos primeiro.** Testes e demonstrações não usam redes reais de terceiros.

## Ecossistema de módulos

| Área | Papel | Diretório |
|:--|:--|:--|
| **Mobile** | Interface Android | [apps/mobile](apps/mobile/README.md) |
| **Core** | API, autenticação, inventário | [server](server/README.md) |
| **Sentinel / Modules** | Métricas, alertas e adaptadores | [modules](modules/README.md) |
| **Contracts** | Schemas e contratos tipados | [contracts](contracts/README.md) |
| **Console / Hardware** | Extensões opcionais | [apps/console](apps/console/README.md) · [hardware](hardware/README.md) |
| **Infraestrutura e testes** | Deploy, validação e ferramentas | [infrastructure](infrastructure/README.md) · [tests](tests/README.md) |

O [mapa do monorepo](docs/MONOREPO.md) distingue pastas documentais de código implementado e descreve as responsabilidades de cada área.

## Acesse por objetivo

| Quero... | Começar aqui |
|:--|:--|
| **Ver o site publicado** | [devfalconszz.github.io/NETRA](https://devfalconszz.github.io/NETRA/) |
| **Apresentar o NETRA em um pitch** | [Roteiro de pitch](docs/PITCH.md) |
| **Entender o projeto e a arquitetura** | [Projeto técnico](docs/PROJECT.md) · [Roadmap](ROADMAP.md) |
| **Consultar o estado dos componentes** | [Status do projeto](docs/STATUS.md) · [Backlog](docs/TODO.md) |
| **Executar o projeto do início ao fim** | [Roteiro de execução](docs/RUNBOOK.md) · [Plano mestre](docs/PLAN.md) · [Backlog](docs/TODO.md) · [Glossário](docs/GLOSSARY.md) |
| **Mapear uma instalação de rede** | [Modelo de documentação com DEFAULT](docs/network-site-template/README.md) |
| **Ver o caminho da internet na instalação** | [Topologia](docs/network-site-template/TOPOLOGY.md) · [WAN/LAN](docs/network-site-template/WAN-LAN.md) |
| **Contribuir ou usar IA no desenvolvimento** | [AGENTS.md](AGENTS.md) · [CONTRIBUTING.md](CONTRIBUTING.md) |
| **Conhecer identidade, segurança e decisões** | [Identidade](docs/branding/IDENTITY.md) · [Segurança](SECURITY.md) · [Changelog](CHANGELOG.md) |
| **Entender a publicação do site** | [PAGES.md](docs/PAGES.md) · [REPOSITORY.md](docs/REPOSITORY.md) |

## Comece em 2 minutos

O site não tem etapa de build: é HTML, CSS e JavaScript estáticos.

```bash
git clone https://github.com/DevFalconszz/netra.git
cd netra
python3 -m http.server 8080 --directory docs
# abra http://localhost:8080
```

Para revisar apenas a documentação, comece por [docs/README.md](docs/README.md). Para criar a documentação de um local real, copie [docs/network-site-template/](docs/network-site-template/README.md) para um repositório **privado** e substitua os valores `DEFAULT`.

## Roadmap

| Fase | Entrega | Estado |
|:--|:--|:--|
| **0 — Fundação documental** | Especificações, marca, modelos e website em código. | ✅ Concluída |
| **1 — Protótipo** | FastAPI, contratos e Android com dados simulados. | 🟡 Em andamento (falta validar o app em aparelho) |
| **2 — Observabilidade** | Integrações autorizadas, histórico, alertas e auditoria. | 🟡 Parcial: leitura de pfSense/UniFi e auditoria; histórico e alertas pendentes |
| **3 — Gateway seguro** | TLS, autenticação forte, autorização e rate limits. | Planejada |
| **4 — Operações supervisionadas** | Ações aprovadas, com limites e rollback. | 🟡 Experimental, só com equipamentos falsos; sem rollback |

Acompanhe as tarefas em [Issues](https://github.com/DevFalconszz/netra/issues) e os detalhes em [ROADMAP.md](ROADMAP.md).

## Privacidade e participação

Este repositório é **público**. O modelo `docs/network-site-template/` contém apenas valores `DEFAULT` e exemplos reservados para documentação. Inventários, topologias e configurações reais devem ficar em armazenamento **privado com acesso restrito**. Não publique credenciais, IPs de produção ou dados pessoais.

Contribuições são bem-vindas: leia [CONTRIBUTING.md](CONTRIBUTING.md) e [AGENTS.md](AGENTS.md) antes de abrir um pull request. Para falhas de segurança, siga [SECURITY.md](SECURITY.md).

## Licença

A licença ainda não foi definida; repositório público **não significa automaticamente** licença open source. Até a publicação de um arquivo `LICENSE`, não presuma permissão de uso ou redistribuição.

<div align="center">

---

**NETRA** · Visibilidade. Contexto. Operação responsável.  
[Documentação](docs/README.md) · [Pitch](docs/PITCH.md) · [Roadmap](ROADMAP.md) · [Segurança](SECURITY.md) · [Website](https://devfalconszz.github.io/NETRA/)

</div>

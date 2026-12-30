<div align="center">

![NETRA — Identidade](assets/netra-banner.png)

# NETRA

**Network Engineering, Telemetry, Recovery & Automation**

*Your infrastructure. One control point.*

[![Website](https://img.shields.io/badge/website-online-00C896?style=flat-square&logo=githubpages&logoColor=white)](https://devfalconszz.github.io/NETRA/)
[![Pages](https://img.shields.io/github/actions/workflow/status/DevFalconszz/netra/deploy-pages.yml?label=deploy&style=flat-square)](https://github.com/DevFalconszz/netra/actions/workflows/deploy-pages.yml)
[![Testes](https://img.shields.io/github/actions/workflow/status/DevFalconszz/netra/contracts.yml?label=testes&style=flat-square)](https://github.com/DevFalconszz/netra/actions/workflows/contracts.yml)
[![Estado](https://img.shields.io/badge/estado-experimental%20funcional-F6A623?style=flat-square)](docs/STATUS.md)
[![Versão](https://img.shields.io/github/v/release/DevFalconszz/NETRA?include_prereleases&label=vers%C3%A3o&style=flat-square&color=00A87E)](https://github.com/DevFalconszz/NETRA/releases)
[![Arquitetura](https://img.shields.io/badge/arquitetura-mobile--first-45E0A1?style=flat-square)](docs/PROJECT.md)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-a%20definir-263B35?style=flat-square)](#licença)

</div>

> [!NOTE]
> **NETRA · Navegação principal**  
> [🏠 Visão geral](README.md) · [📚 Documentação](docs/README.md) · [🗺️ Plano](docs/PLAN.md) · [✅ Backlog](docs/TODO.md) · [🏗️ Arquitetura](docs/PROJECT.md) · [🧭 Redes locais](docs/network-site-template/README.md) · [🎯 Pitch](docs/PITCH.md) · [🛡️ Segurança](SECURITY.md) · [🌐 Website](https://devfalconszz.github.io/NETRA/)

## O que é o NETRA?

NETRA é uma plataforma **modular e auto-hospedada**, experimental e em evolução, com intenção open source, para observabilidade, documentação, diagnóstico e administração supervisionada de redes autorizadas. O repositório é público, mas **a licença ainda não foi escolhida**; não é software já licenciado como open source.

Na arquitetura **NETRA Master–Client**, cada instalação terá um **Core Master** em um computador Linux ou Windows e o **NETRA Mobile** como cliente Android. O Master deverá processar e armazenar dados, autenticar usuários e comunicar-se com equipamentos autorizados, mesmo com o app desconectado. O Android oferece a interface; o operador mantém as decisões. O app não acessará consoles diretamente nem receberá credenciais dos equipamentos. Suporte aos dois sistemas operacionais e funcionamento como serviço são planejados, ainda não validados.

> [!IMPORTANT]
> **Estado real, sem marketing (0.3.x experimental):** o **Core** roda em um PC Linux ou Windows (instalador, atualização automática e Central), o **app Android** lê os dados ao vivo e o comando **`netra`** controla tudo pelo terminal. A leitura de **pfSense** e **UniFi** foi validada em equipamentos reais do mantenedor, e o **modo de interação** (ações com senha, confirmação, limites, auditoria e kill switch) é opcional, vem **desligado** e só foi testado contra equipamentos falsos. **Ainda não** há: acesso remoto validado, assinatura de código dos pacotes, teste do app em vários aparelhos, nem licença definida. Não use em produção sem revisar a [segurança](SECURITY.md).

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
| Landing page e deploy contínuo | ✅ No ar | [devfalconszz.github.io/NETRA](https://devfalconszz.github.io/NETRA/) · [workflow](.github/workflows/deploy-pages.yml) |
| CI (testes, contratos, Android, desktop, CodeQL) | ✅ Ativo | [workflows](.github/workflows/) |
| Modelo de documentação de redes | ✅ Disponível | [network-site-template](docs/network-site-template/README.md) |
| NETRA Core (FastAPI, SQLite, TLS, sessões) | ✅ Funcional e testado (CI, cobertura ≥ 85%) | [server/](server/README.md) |
| Central e terminal `netra` (menu ASCII, comandos, `--json`) | ✅ Linux validado (Debian, Ubuntu, Fedora, Arch); 🟡 Windows só no CI | [Central](docs/operations/CENTRAL.md) · [ADR 0011](docs/adr/0011-terminal-primeiro.md) |
| pfSense e UniFi (somente leitura) | ✅ Lidos em equipamentos reais | [Integrações](docs/operations/INTEGRACOES.md) |
| Registro de integrações para novos sistemas | ✅ Implementado e testado; nenhum terceiro ainda | [Guia](docs/development/ADAPTERS.md) · [ADR 0012](docs/adr/0012-registro-de-integracoes.md) |
| Aplicativo Android (dados ao vivo, atualização) | 🟡 Funciona no aparelho do mantenedor; sem medição de recursos nem auditoria de acessibilidade | [apps/mobile/](apps/mobile/README.md) |
| Modo de interação e ações | 🟡 Implementado e testado só com equipamentos falsos | [Ações](docs/operations/ACOES.md) |
| Instalação e atualização automática | ✅ Linux · 🟡 Windows (CI) · sem assinatura de código | [Instalar](docs/operations/INSTALAR.md) |
| Acesso remoto (WireGuard / gateway reverso) | 📄 Documentado, **não validado** | [Acesso remoto](docs/operations/ACESSO-REMOTO.md) |
| Licença | ⛔ **Não definida** (decisão do mantenedor) | [LICENÇA](#licença) |

Detalhes e datas em [docs/STATUS.md](docs/STATUS.md) e no [backlog](docs/TODO.md).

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

## Comece a usar

```bash
# Linux (sem root): baixa a release oficial, confere o SHA-256 e instala
curl -fsSL https://raw.githubusercontent.com/DevFalconszz/NETRA/main/scripts/install.sh | sh   # escolhe a release mais nova (todas são pré-lançamentos)
netra                  # menu ASCII; `netra --help` lista os comandos
netra configurar       # primeiro uso: cria o certificado e o administrador
netra integracao conectar unifi --url https://IP:8443 --usuario CONTA_LOCAL_SOMENTE_LEITURA
netra rede             # Link/WAN, pfSense e UniFi ao vivo
```

Windows: instalador `NETRA-Central-Setup.exe` nas [releases](https://github.com/DevFalconszz/NETRA/releases). Android: APK da mesma release (o app se atualiza sozinho depois). Guias: [Instalar](docs/operations/INSTALAR.md) · [Central](docs/operations/CENTRAL.md) · [pfSense e UniFi](docs/operations/INTEGRACOES.md).

## Quero contribuir com um sistema novo

O Core foi feito para ser estendido: um sistema novo é **um módulo + um teste**, e o Core aplica cofre cifrado, identidade fixada, somente leitura e isolamento de falhas. Comece pelo [guia de integrações](docs/development/ADAPTERS.md) e pelo [exemplo testado](docs/development/examples/demo_adapter.py).

## Ver o site localmente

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
| **0 — Fundação** | Especificações, marca, modelos e website. | ✅ Concluída |
| **1 — Definição e MVP somente leitura** | Core, contratos, Android e terminal. | ✅ Concluída (experimental) |
| **2 — Integrações reais** | pfSense e UniFi lidos em equipamentos reais; registro para novos sistemas. | 🟡 Em andamento (2 sistemas; histórico e alertas parciais) |
| **3 — Acesso remoto seguro** | WireGuard/gateway, TLS, rate limit e auditoria. | 📄 Documentado, não validado |
| **4 — Operações supervisionadas** | Ações com aprovação, limites e reversão em equipamentos reais. | 🟡 Motor pronto e testado com falsos |
| **5 — Release 1.0** | Licença, assinatura de pacotes, runbooks e suporte. | ⬜ Pendente |

Acompanhe as tarefas em [Issues](https://github.com/DevFalconszz/netra/issues) e os detalhes em [ROADMAP.md](ROADMAP.md).

## Privacidade e participação

Este repositório é **público**. O modelo `docs/network-site-template/` contém apenas valores `DEFAULT` e exemplos reservados para documentação. Inventários, topologias e configurações reais devem ficar em armazenamento **privado com acesso restrito**. Não publique credenciais, IPs de produção ou dados pessoais.

Contribuições são bem-vindas (integrações para novos sistemas, terminal, testes, documentação): leia [CONTRIBUTING.md](CONTRIBUTING.md) e [AGENTS.md](AGENTS.md) antes de abrir um pull request. **A licença ainda não foi definida pelo mantenedor**; sem ela, contribuições externas aguardam essa decisão. Para falhas de segurança, siga [SECURITY.md](SECURITY.md).

## Licença

A licença ainda não foi definida; repositório público **não significa automaticamente** licença open source. Até a publicação de um arquivo `LICENSE`, não presuma permissão de uso ou redistribuição.

<div align="center">

---

**NETRA** · Visibilidade. Contexto. Operação responsável.  
[Documentação](docs/README.md) · [Pitch](docs/PITCH.md) · [Roadmap](ROADMAP.md) · [Segurança](SECURITY.md) · [Website](https://devfalconszz.github.io/NETRA/)

</div>

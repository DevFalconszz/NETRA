> [!NOTE]
> **NETRA · Navegação**  
> [Visão](https://github.com/DevFalconszz/netra/blob/main/README.md) · [Plano](https://github.com/DevFalconszz/netra/blob/main/docs/PLAN.md) · [Backlog](https://github.com/DevFalconszz/netra/blob/main/docs/TODO.md) · [Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) · [Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) · [Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) · [Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md)

# 📚 NETRA · Central de documentação

![Arquitetura conceitual NETRA](../assets/netra-architecture.svg)

> [!IMPORTANT]
> O NETRA é **experimental**. Existem Core, Central de Comando e app Android em pré-release, com integrações somente leitura de pfSense e UniFi validadas em parte. O app não foi validado em aparelho e nada está pronto para produção. Detalhes no [status](STATUS.md).

## Comece por aqui

| Se você é... | Leia nesta ordem |
|:--|:--|
| **Curioso / visitante** | [README](../README.md) → [Pitch](PITCH.md) → [Website](https://devfalconszz.github.io/NETRA/) |
| **Quero executar o projeto** | [Plano mestre](PLAN.md) → [Backlog](TODO.md) → [Roadmap](../ROADMAP.md) |
| **Engenheiro de redes** | [Modelo de rede local](network-site-template/README.md) → [Topologia](network-site-template/TOPOLOGY.md) → [WAN/LAN](network-site-template/WAN-LAN.md) |
| **Desenvolvedor** | [Projeto técnico](PROJECT.md) → [Backlog](TODO.md) → [Roteiro de execução](RUNBOOK.md) → [Contratos](../contracts/README.md) → [Exemplos da API](API.md) → [AGENTS](../AGENTS.md) → [Contribuição](../CONTRIBUTING.md) |
| **Segurança** | [SECURITY](../SECURITY.md) → [Projeto técnico](PROJECT.md) → [Plano mestre](PLAN.md) |
| **Mantenedor do site** | [PAGES](PAGES.md) → [REPOSITORY](REPOSITORY.md) → [Identidade](branding/IDENTITY.md) |

## Mapa completo

### 🧭 Estratégia e produto

| Documento | Para quê |
|:--|:--|
| [Visão do projeto](PROJECT.md) | Objetivo, arquitetura, MVP e decisões em aberto. |
| [Definição de produto](product/README.md) | Personas, escopo, requisitos funcionais e não funcionais. |
| [Plano mestre](PLAN.md) | Marcos M0–M6, caminho crítico, riscos e definição de pronto. |
| [Backlog executável](TODO.md) | To-do list completo, com IDs, prioridades e dependências. |
| [Status do projeto](STATUS.md) | Quadro manual do estado e das validações por componente. |
| [Roadmap](../ROADMAP.md) | Visão por fases, alinhada ao plano e ao backlog. |
| [Pitch](PITCH.md) | Roteiro de apresentação e comparação de estado. |
| [Identidade visual](branding/IDENTITY.md) | Marca, tokens de cor e regras de uso. |
| [Glossário](GLOSSARY.md) | Termos de produto, rede, segurança e operação. |

### ⚙️ Engenharia e segurança

| Documento | Para quê |
|:--|:--|
| [Agentes de IA](../AGENTS.md) | Regras para desenvolvimento assistido. |
| [Estrutura do monorepo](MONOREPO.md) | Localização das áreas, responsabilidades e revisão de mudanças transversais. |
| [Guia de estilo](STYLE.md) | Escrita, estados, exemplos, links e revisão de documentação. |
| [Roteiro de execução](RUNBOOK.md) | Passo a passo local, Docker e Compose, com verificação e problemas comuns. |
| [Arquitetura C4](architecture/README.md) | Contexto, containers, implantação e fronteiras. |
| [Modelo de dados](architecture/DATA-MODEL.md) | Entidades, relações, índices e convenções. |
| [Eventos e telemetria](architecture/TELEMETRY.md) | Amostras, séries, incidentes, retenção e regras. |
| [Segurança](../SECURITY.md) | Limites, dados proibidos e disclosure. |
| [Threat model](security/THREAT-MODEL.md) | STRIDE, ativos, fronteiras e controles por marco. |
| [AuthN/AuthZ](security/AUTHZ.md) | Papéis, escopos, matriz de endpoints e testes. |
| [Classificação de dados](security/DATA-CLASSIFICATION.md) | O que pode ser armazenado, logado e compartilhado. |
| [Master–Client](adr/0007-master-client.md) | Core Master, cliente Android e vínculo por instalação. |
| [Política de segredos](security/SECRETS.md) | Armazenamento, rotação e resposta a vazamento planejados. |
| [Integração pfSense e UniFi](architecture/INTEGRACAO-PFSENSE-UNIFI.md) | Pesquisa e proposta original: APIs, painéis, atalhos por camada de risco e plano de teste (implementada em parte). |
| [Como adicionar um sistema (integrações)](development/ADAPTERS.md) | Registro de integrações, exemplo testado, kit de contrato e regras de segurança para contribuidores. |
| [Configurar pfSense e UniFi](operations/INTEGRACOES.md) | Passo a passo no computador do Core (cofre, identidade fixada, somente leitura); validação real parcial. |
| [Integrações futuras](architecture/INTEGRACOES-FUTURAS.md) | Pesquisa preliminar de fontes (pfSense, UniFi, computadores). |
| [Controle e ações](operations/ACOES.md) | Modo de interação, ações em pfSense e UniFi e as camadas de defesa (testado só com equipamentos falsos). |
| [Política de versões e release](RELEASE.md) | Versões, checklist de release, notas e atualização. |
| [FAQ](FAQ.md) · [Solução de problemas](operations/TROUBLESHOOTING.md) | Perguntas frequentes e diagnóstico por sintoma. |
| [Central de Comando](operations/CENTRAL.md) | Painel local do PC: primeiro uso, Core, celular, pfSense/UniFi, relatório de compatibilidade, logs e backup. |
| [Instalar (Linux e Windows)](operations/INSTALAR.md) | Instalação de 1 clique, com limites. |
| [Core como serviço](operations/SERVICO.md) | Unit systemd e instalação (experimental, não validado em host real). |
| [Backup e restauração](operations/BACKUP.md) | `python -m app.backup`: cifra, integridade e ensaio local. |
| [Acesso remoto (WireGuard)](operations/ACESSO-REMOTO.md) | Guia não validado; Core nunca exposto à internet. |
| [Assinatura do APK](operations/ASSINATURA-ANDROID.md) | Release assinado por variáveis de ambiente; sem chave de produção. |
| [Primeiro provisionamento](security/PROVISIONAMENTO.md) | Assistente local, ameaças e interrupções. |
| [Contribuição](../CONTRIBUTING.md) | Como propor mudanças. |
| [ADRs](adr/README.md) | Decisões de arquitetura registradas. |
| [Histórico](../CHANGELOG.md) | O que mudou e quando. |
| [Contratos](../contracts/README.md) | Schemas e interfaces planejadas. |
| [Exemplos da API](API.md) | Request/response por endpoint, erros e limites conhecidos. |
| [Estratégia de testes](QUALITY.md) | Pirâmide, ferramentas, comandos e cobertura real por área. |
| [Fixtures sintéticas](../contracts/fixtures/README.md) | Dataset reproduzível com quatro cenários e validador. |
| [NETRA Core](../server/README.md) | Backend experimental: API, autenticação, integrações, configuração e schema SQLite versionado. |

### 🌐 Website e metadados

| Documento | Para quê |
|:--|:--|
| [Landing page](index.html) | Site estático publicado no GitHub Pages. |
| [Publicação](PAGES.md) | Como o deploy funciona e como diagnosticar. |
| [Metadados do GitHub](REPOSITORY.md) | About, topics, homepage e social preview. |
| [Sitemap](sitemap.xml) · [Robots](robots.txt) | Indexação do site. |

## Mapa da rede local: arquivos

| Arquivo | O que registra |
|:--|:--|
| [SITE.md](network-site-template/SITE.md) | Identificação, escopo e validação. |
| [TOPOLOGY.md](network-site-template/TOPOLOGY.md) | Rede física e lógica em Mermaid. |
| [WAN-LAN.md](network-site-template/WAN-LAN.md) | WAN, gateways, VLANs, DNS e DHCP. |
| [INVENTORY.csv](network-site-template/INVENTORY.csv) | Dispositivos e inventário. |
| [LINKS.csv](network-site-template/LINKS.csv) | Conexões entre interfaces. |
| [SERVICES.md](network-site-template/SERVICES.md) | Serviços e dependências. |
| [DIAGNOSTICS.md](network-site-template/DIAGNOSTICS.md) | Roteiro de triagem e incidentes. |

**Importante:** os arquivos do modelo contêm valores `DEFAULT`; informações reais de um local devem ser documentadas em ambiente privado.

## Rode o site localmente

```bash
# na raiz do repositório
python3 -m http.server 8080 --directory docs
```

Abra `http://localhost:8080`. Não há dependências, build ou banco de dados.

## Convenções de escrita

- Um único bloco de navegação curto no topo de cada documento.
- Estados sempre explícitos: **planejado**, **implementado** ou **validado**.
- Exemplos usam `DEFAULT`, faixas reservadas e nomes fictícios.
- Nenhum segredo, IP público real, MAC real ou topologia de cliente no repositório.
- Links relativos dentro de `docs/`; links absolutos apenas para o site publicado.

## Publicar a landing page

O deploy é automático a cada alteração em `docs/` na branch `main`. Veja [PAGES.md](PAGES.md) para o fluxo completo e a lista de verificação.

**URL publicada:** https://devfalconszz.github.io/NETRA/

<!-- NETRA:NAV:START -->
> [!TIP]
> **🧭 NETRA · Central de navegação**
>
> | Visão geral | Projeto | Planejamento | Diretrizes |
> |:---|:---|:---|:---|
> | [🏠 Início](https://github.com/DevFalconszz/netra/blob/main/README.md) | [🏗️ Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) | [🗺️ Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) | [🛡️ Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md) |
> | [🌐 Pitch](https://devfalconszz.github.io/netra/) | [🧭 Modelo de rede](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) | [🧠 Agentes IA](https://github.com/DevFalconszz/netra/blob/main/AGENTS.md) | [🎨 Identidade](https://github.com/DevFalconszz/netra/blob/main/docs/branding/IDENTITY.md) |
> | [📚 Docs](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) | [📣 Pitch escrito](https://github.com/DevFalconszz/netra/blob/main/docs/PITCH.md) | [📄 Histórico](https://github.com/DevFalconszz/netra/blob/main/CHANGELOG.md) | [⚙️ Repo](https://github.com/DevFalconszz/netra/blob/main/docs/REPOSITORY.md) |
<!-- NETRA:NAV:END -->

# NETRA — Apresentação e roteiro de pitch

> [!TIP]
> **🧭 Navegação:** [🏠 Início](../README.md) · [🌐 Landing page](index.html) · [🏗️ Arquitetura](PROJECT.md) · [🗺️ Roadmap](../ROADMAP.md) · [🧭 Modelo de rede](network-site-template/README.md) · [🎨 Marca](branding/IDENTITY.md)

![Arquitetura conceitual NETRA](../assets/netra-architecture.svg)

## One-liner
**NETRA é uma visão de plataforma modular, mobile-first e auto-hospedada para entender a infraestrutura de rede, unificando observabilidade, inventário, documentação e operações supervisionadas.**

## Apresentação de aproximadamente 2 minutos

### 1 — Contexto
Ambientes de TI costumam combinar equipamentos, fornecedores, serviços e regras de rede diferentes. O diagnóstico pode exigir alternar entre vários consoles e documentos dispersos.

### 2 — Problema
Quando não existe uma fonte de verdade sobre topologia, ativos e dependências, fica mais difícil localizar a origem de falhas e entender como a internet circula no ambiente.

### 3 — Proposta
O NETRA reúne uma camada de visualização e documentação por cima da infraestrutura autorizada. Um cliente Android leve acessará um backend modular; adaptadores específicos fornecerão telemetria e contexto.

### 4 — Diferencial pretendido
Mobile-first, auto-hospedagem, módulos desacoplados e um modelo versionável de documentação de redes, do provedor aos serviços finais, com segurança por design.

### 5 — Estratégia de entrega
Primeiro: documentação e interfaces com dados sintéticos. Depois: observabilidade e integrações autorizadas. Em fases posteriores: acesso remoto robusto e automação supervisionada.

### 6 — Pedido ao público
Buscar feedback técnico sobre problemas de observabilidade e documentação, validar o fluxo read-only em ambiente de laboratório autorizado e priorizar o primeiro MVP.

## Comparação de estado
| Elemento | Estado real |
|---|---|
| README e documentação | Publicados |
| Identidade SVG e página estática | Código-fonte publicado |
| GitHub Pages no domínio público | Depende de habilitar a publicação e verificar o deploy |
| Core, Android, adaptadores, automações | Ainda não implementados |
| Clientes, receita, métricas e disponibilidade | Não alegados; sem dados verificados |

## Perguntas que o projeto precisa responder
- Quem é o usuário principal e qual o problema mais urgente?
- Quais equipamentos e versões serão suportados primeiro?
- Que métricas realmente ajudam a reduzir tempo de diagnóstico?
- Como limitar privilégios de acesso e validar segurança operacional?
- Como será medido o uso de RAM e bateria em dispositivos Android modestos?

**Não apresente imagens conceituais como capturas de um software funcional.**

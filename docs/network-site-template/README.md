<!-- NETRA:NAV:START -->
> [!TIP]
> **🧭 NETRA · Central de navegação**
>
> | Explorar | Documentar | Planejar | Padrões |
> |:---|:---|:---|:---|
> | [🏠 Início](https://github.com/DevFalconszz/netra/blob/main/README.md) | [🌐 Pitch](https://devfalconszz.github.io/netra/) | [📚 Docs](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) | [🏗️ Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) |
> | [🧭 Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) | [🗺️ Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) | [🧠 Agentes](https://github.com/DevFalconszz/netra/blob/main/AGENTS.md) | [🛡️ Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md) |
> | [🎨 Marca](https://github.com/DevFalconszz/netra/blob/main/docs/branding/IDENTITY.md) | [🤝 Contribuir](https://github.com/DevFalconszz/netra/blob/main/CONTRIBUTING.md) | [📄 Histórico](https://github.com/DevFalconszz/netra/blob/main/CHANGELOG.md) | [🚀 Publicar Pages](https://github.com/DevFalconszz/netra/blob/main/docs/PAGES.md) |
>
> **📡 Modelo local:** [📍 Local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/SITE.md) · [🔀 Topologia](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/TOPOLOGY.md) · [🌐 WAN/LAN](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/WAN-LAN.md) · [⚙️ Serviços](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/SERVICES.md) · [🧪 Diagnóstico](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/DIAGNOSTICS.md) · [📋 Inventário](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/INVENTORY.csv) · [🔗 Ligações](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/LINKS.csv)
<!-- NETRA:NAV:END -->

<!-- NETRA:NAV:START -->
> [!TIP]
> **🧭 NETRA · Central de navegação** — [Retornar ao índice](https://github.com/DevFalconszz/netra/blob/main/docs/README.md)
>
> | Explorar | Documentar | Planejar | Padrões |
> |:---|:---|:---|:---|
> | [🏠 Início](https://github.com/DevFalconszz/netra/blob/main/README.md) | [🌐 Pitch](https://devfalconszz.github.io/netra/) | [📚 Docs](https://github.com/DevFalconszz/netra/blob/main/docs/README.md) | [🏗️ Arquitetura](https://github.com/DevFalconszz/netra/blob/main/docs/PROJECT.md) |
> | [🧭 Rede local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/README.md) | [🗺️ Roadmap](https://github.com/DevFalconszz/netra/blob/main/ROADMAP.md) | [🧠 Agentes](https://github.com/DevFalconszz/netra/blob/main/AGENTS.md) | [🛡️ Segurança](https://github.com/DevFalconszz/netra/blob/main/SECURITY.md) |
> | [🎨 Marca](https://github.com/DevFalconszz/netra/blob/main/docs/branding/IDENTITY.md) | [🤝 Contribuir](https://github.com/DevFalconszz/netra/blob/main/CONTRIBUTING.md) | [📄 Histórico](https://github.com/DevFalconszz/netra/blob/main/CHANGELOG.md) | [🚀 Publicar Pages](https://github.com/DevFalconszz/netra/blob/main/docs/PAGES.md) |

> **📡 Arquivos do modelo de rede:** [📍 Local](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/SITE.md) · [🔀 Topologia](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/TOPOLOGY.md) · [🌐 WAN/LAN](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/WAN-LAN.md) · [⚙️ Serviços](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/SERVICES.md) · [🧪 Diagnóstico](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/DIAGNOSTICS.md) · [📋 Inventário](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/INVENTORY.csv) · [🔗 Ligações](https://github.com/DevFalconszz/netra/blob/main/docs/network-site-template/LINKS.csv)
<!-- NETRA:NAV:END -->

# Modelo de documentação de rede local

**Esta pasta é um esqueleto reutilizável.** Seus valores são `DEFAULT` ou exemplos fictícios — não representam uma instalação real.

## Objetivo
Compreender esquematicamente o caminho da conectividade, desde o provedor até cada segmento e dispositivo local, e manter inventário e referências de diagnóstico.

## Como utilizar
1. Copie esta pasta para o dossiê **privado** de um local.
2. Preencha a ficha de identificação e valide cada equipamento com o responsável autorizado.
3. Levante as conexões físicas, VLANs, Wi-Fi, endereçamento e serviços.
4. Atualize os diagramas Mermaid e as planilhas CSV.
5. Registre data, responsável e evidência da verificação.
6. Mantenha este modelo no repositório público sempre fictício.

## Arquivos
- [SITE.md](SITE.md): ficha e escopo do local.
- [TOPOLOGY.md](TOPOLOGY.md): diagramas lógico e físico.
- [WAN-LAN.md](WAN-LAN.md): WAN, LAN, VLANs, DHCP, DNS e gateway.
- [INVENTORY.csv](INVENTORY.csv): inventário de ativos.
- [LINKS.csv](LINKS.csv): ligações porta a porta.
- [SERVICES.md](SERVICES.md): serviços e dependências.
- [DIAGNOSTICS.md](DIAGNOSTICS.md): diagnóstico e incidentes.

**Legenda:** DEFAULT = não levantado; EXEMPLO = fictício; VALIDADO = conferido e documentado no dossiê privado.

Faixas `192.0.2.0/24` e `2001:db8::/32` são reservadas para exemplos de documentação.

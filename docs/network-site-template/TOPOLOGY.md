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

# Topologia de rede — DEFAULT

**Exemplo didático**, não é a topologia de um local real.

## Caminho físico

```mermaid
flowchart TD
    INET["Internet"] --> ISP["Provedor / ONT — DEFAULT"]
    ISP --> FW["Roteador/Firewall — DEFAULT"]
    FW --> SW["Switch principal — DEFAULT"]
    SW --> AP["Access Point — DEFAULT"]
    SW --> WIRED["Estações cabeadas — DEFAULT"]
    SW --> SERVER["Servidor/NAS — DEFAULT"]
    AP --> WLAN["Dispositivos Wi-Fi — DEFAULT"]
```

## Segmentação lógica

```mermaid
flowchart LR
    WAN["WAN — endereço fictício"] --> F["Firewall e NAT"]
    F --> A["VLAN 10 — Administração"]
    F --> U["VLAN 20 — Usuários"]
    F --> G["VLAN 30 — Visitantes"]
    F --> S["VLAN 40 — Serviços"]
```

## Como a internet percorre a instalação
1. O provedor entrega a conectividade na borda (ONT/modem).
2. O firewall/roteador aplica as políticas e encaminha tráfego; dependendo da configuração, realiza NAT.
3. O switch distribui a conectividade cabeada e pode transportar VLANs.
4. Os pontos de acesso conectam os dispositivos Wi-Fi aos segmentos permitidos.
5. DNS traduz nomes; DHCP pode distribuir endereço, gateway e DNS aos clientes.

## Perguntas pendentes
- ONT em modo bridge ou router? DEFAULT
- Onde ocorre NAT? DEFAULT
- Quem fornece DHCP e DNS? DEFAULT
- Quais VLANs existem de fato? DEFAULT
- Há redundância WAN ou links entre switches? DEFAULT
- Onde ficam as políticas entre redes? DEFAULT

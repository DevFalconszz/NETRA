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

# Serviços de rede — DEFAULT

| Serviço | Host responsável | Segmento | Função | Dependências | Estado |
|---|---|---|---|---|---|
| DHCP | DEFAULT | DEFAULT | Atribuição de endereços | DEFAULT | NÃO LEVANTADO |
| DNS | DEFAULT | DEFAULT | Resolução de nomes | DEFAULT | NÃO LEVANTADO |
| Firewall/NAT | DEFAULT | DEFAULT | Políticas e saída WAN | DEFAULT | NÃO LEVANTADO |
| NTP | DEFAULT | DEFAULT | Sincronismo de tempo | DEFAULT | NÃO LEVANTADO |
| Wi-Fi corporativo | DEFAULT | DEFAULT | Acesso sem fio | DEFAULT | NÃO LEVANTADO |
| Wi-Fi visitantes | DEFAULT | DEFAULT | Rede isolada | DEFAULT | NÃO LEVANTADO |
| Monitoramento | DEFAULT | DEFAULT | Disponibilidade e alertas | DEFAULT | NÃO LEVANTADO |

## Pontos únicos de falha
- Link principal: DEFAULT
- Equipamento de borda: DEFAULT
- Switch central: DEFAULT
- Energia e nobreak: DEFAULT
- DNS e DHCP: DEFAULT

Guardar credenciais apenas em gerenciador de segredos apropriado.

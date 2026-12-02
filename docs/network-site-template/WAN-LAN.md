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

# WAN, LAN e VLANs — DEFAULT

Endereços reservados de documentação; **não descrevem um local real**.

## Conexão WAN
| Campo | Valor |
|---|---|
| Provedor | DEFAULT |
| Plano/velocidade | DEFAULT Mbps |
| Equipamento de entrega | DEFAULT |
| Modo ONT | DEFAULT (bridge ou router) |
| Endereço IPv4 fictício | 192.0.2.10/24 |
| Gateway fictício | 192.0.2.1 |
| IPv6 fictício | 2001:db8::/32 |
| Link secundário | DEFAULT |
| CGNAT ou IP público | A VERIFICAR |
| DNS externo | DEFAULT |

## Redes locais (exemplos conceituais)
| VLAN | Finalidade | Sub-rede | Gateway | DHCP | SSID |
|---|---|---|---|---|---|
| 10 | Administração | DEFAULT | DEFAULT | DEFAULT | DEFAULT |
| 20 | Usuários | DEFAULT | DEFAULT | DEFAULT | DEFAULT |
| 30 | Visitantes | DEFAULT | DEFAULT | DEFAULT | DEFAULT |
| 40 | Servidores | DEFAULT | DEFAULT | DEFAULT | NÃO APLICÁVEL |

## Fluxos a mapear
| Origem | Destino | Serviço | Regra | Verificado |
|---|---|---|---|---|
| Usuários | Internet | HTTPS/DNS | DEFAULT | NÃO |
| Visitantes | Redes internas | DEFAULT | DEFAULT | NÃO |
| Administração | Equipamentos | Gestão | DEFAULT | NÃO |

## Checklist
- Determinar onde ocorre roteamento e NAT.
- Localizar DNS, DHCP, escopos e gateways.
- Identificar SSIDs, VLANs, trunks e portas de acesso.
- Conferir caminhos de saída, failover e responsabilidades.

Não registre IPs WAN reais nem regras privilegiadas detalhadas na base pública.

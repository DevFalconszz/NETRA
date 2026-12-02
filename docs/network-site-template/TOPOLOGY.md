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

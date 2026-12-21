> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Serviço](SERVICO.md) · [ADR 0006](../adr/0006-gateway-acesso-remoto.md) · [ADR 0010](../adr/0010-wireguard-acesso-remoto-operador-unico.md) · [Segurança](../../SECURITY.md)

# Acesso remoto ao Core por WireGuard (`GATE-10`)

> [!WARNING]
> **Guia não validado de ponta a ponta.** Nada aqui foi executado em um celular real, em uma rede real ou com um roteador real; é o procedimento previsto. **Não é o gateway reverso do [ADR 0006](../adr/0006-gateway-acesso-remoto.md)** (que continua sendo o caminho para mais usuários). Nunca abra a porta do Core (8443) na internet.

## Ideia

O celular cria um túnel **WireGuard** até o computador do Core e só então acessa `https://10.8.0.1:8443/api/v1`. A internet vê **apenas uma porta UDP** (51820), que não responde a quem não tem a chave. O Core continua escutando só na rede local/túnel, e o app ainda exige a identidade do Core (impressão digital) e o login.

```text
Celular (4G/Wi-Fi) ── túnel WireGuard (UDP 51820) ──► Roteador/firewall ──► PC do Core
                                                          10.8.0.2  ──────►  10.8.0.1:8443 (HTTPS + login)
```

## Antes de começar

- **IP público alcançável.** Compare o IP de WAN do roteador/firewall com o IP público visto na internet; se forem diferentes, a operadora usa CGNAT e o redirecionamento de porta não funcionará (peça IP público ou use outra solução).
- IP público dinâmico: use um nome DDNS no `Endpoint`.
- Controle do roteador/firewall (pfSense ou outro) para **redirecionar UDP 51820 para o PC**.

## 1. No PC do Core (Linux)

```bash
sudo apt install wireguard qrencode
umask 077
wg genkey | tee server.key | wg pubkey > server.pub
wg genkey | tee phone.key  | wg pubkey > phone.pub
sudo tee /etc/wireguard/wg0.conf >/dev/null <<EOF2
[Interface]
Address = 10.8.0.1/24
ListenPort = 51820
PrivateKey = $(cat server.key)

[Peer]
# celular do operador
PublicKey = $(cat phone.pub)
AllowedIPs = 10.8.0.2/32
EOF2
sudo chmod 600 /etc/wireguard/wg0.conf
sudo systemctl enable --now wg-quick@wg0
```

Firewall do PC (exemplo `ufw`): libere **UDP 51820** e permita **TCP 8443 somente** da rede local e da interface do túnel:

```bash
sudo ufw allow 51820/udp
sudo ufw allow in on wg0 to any port 8443 proto tcp
sudo ufw allow from <sub-rede-local> to any port 8443 proto tcp
```

## 2. Certificado com o endereço do túnel

O app só confia no Core se o endereço acessado constar no certificado. Renove incluindo o IP do túnel — a **chave (e a impressão digital) permanece**, então nada precisa ser reconfirmado:

```bash
cd server
../.venv/bin/python -m app.tls_setup --dir ~/netra-tls --name 10.8.0.1 --name <IP-da-rede-local> --renew
../.venv/bin/python -m app.serve --tls-dir ~/netra-tls --host 0.0.0.0 --port 8443
```

## 3. No roteador/firewall

Redirecione **UDP 51820** do IP de WAN para o PC. Não crie nenhuma outra regra de entrada. No pfSense, é uma regra de *Port Forward* (UDP, destino = WAN, porta 51820) com a regra de firewall associada; restrinja ao mínimo.

## 4. No celular

Crie `phone.conf` (contém a **chave privada do celular**: não envie por mensagem e apague depois):

```ini
[Interface]
PrivateKey = <conteúdo de phone.key>
Address = 10.8.0.2/32

[Peer]
PublicKey = <conteúdo de server.pub>
Endpoint = <nome-DDNS-ou-IP-publico>:51820
AllowedIPs = 10.8.0.1/32
PersistentKeepalive = 25
```

`AllowedIPs = 10.8.0.1/32` envia pelo túnel **apenas o tráfego do Core**; o resto do celular continua direto. No app oficial **WireGuard** (Android), importe por QR: `qrencode -t ansiutf8 < phone.conf`, leia o código, e em seguida `shred -u phone.conf phone.key`.

## 5. Testar (com Wi-Fi desligado, em dados móveis)

1. Ative o túnel no app WireGuard e confirme o "último handshake".
2. No NETRA, informe `https://10.8.0.1:8443/api/v1`, use **Verificar identidade do Core** e compare a impressão digital com a do PC.
3. Entre e abra a visão geral. Se algo falhar, veja a tabela abaixo.

## Riscos e boas práticas

- **Perder o celular = perder uma chave de acesso à rede.** Use bloqueio de tela e remova o `[Peer]` no PC (`sudo wg set wg0 peer <pubkey> remove` e retire do arquivo) ao perder o aparelho.
- O túnel dá alcance de rede ao Core, mas **não substitui o login** do NETRA: mantenha senha forte.
- Mantenha `wireguard` e o sistema atualizados. Registre quem tem peers.
- O acesso remoto é **somente leitura** como o restante do MVP.

## Problemas comuns

| Sintoma | Causa provável | Ação |
|:--|:--|:--|
| Sem "último handshake" | Porta não redirecionada, CGNAT ou `Endpoint` errado | Confirme o redirecionamento UDP 51820 e o IP público |
| Handshake ok, app não conecta | Firewall do PC bloqueia 8443 no `wg0` ou Core parado | Confira `ufw` e `python -m app.serve` |
| Erro de certificado/hostname | `10.8.0.1` fora do certificado | Refaça o passo 2 com `--renew` |
| Aviso de identidade alterada | Chave do Core mudou (certificado recriado) | Não confirme sem comparar a impressão digital |

## O que falta

Validação real (celular, roteador, DDNS), gateway reverso com TLS público e rate limit (`GATE-01..04`), varredura de portas expostas (`GATE-05`), hardening do host (`GATE-06`), auditoria de acesso (`GATE-07`) e teste de abuso (`GATE-08`).

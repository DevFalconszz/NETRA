> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Pesquisa](../architecture/INTEGRACAO-PFSENSE-UNIFI.md) · [Serviço](SERVICO.md) · [Segredos](../security/SECRETS.md) · [Backlog](../TODO.md) · [Segurança](../../SECURITY.md)

# Configurar pfSense e UniFi no Core (`ADP-13`, `SEC-15`)

> [!WARNING]
> **Experimental, com validação real parcial.** Leitura confirmada em um pfSense CE 2.7.2 (pfrest 2.4.3) e em um UniFi Network 10.1.89 com conta local; o adaptador da **API oficial** do UniFi só foi testado contra servidor falso, e campos de outras versões podem diferir. Este guia cobre **somente leitura**: a credencial de leitura nunca escreve. Ações ficam em [Controle e ações](ACOES.md), com chave separada, desligadas por padrão e **nunca executadas em equipamento real**.

**Tudo é configurado no computador do Core.** O celular não conhece endereços, chaves nem impressões digitais dos equipamentos: ele só recebe do Core o resultado já pronto (`/api/v1/integrations/...`).

## 0. Roteiro de teste em produção (use a [Central de Comando](CENTRAL.md))

Tudo é **somente leitura**. Faça uma etapa por vez e pare se algo parecer estranho.

1. **Identidade:** na Central, em *UniFi* ou *pfSense*, informe o endereço e toque em **1. Ler identidade**. Compare a impressão digital com a do certificado no painel web do equipamento. Se diferir, **pare**.
2. **Conectar:** cole a chave de leitura dedicada e toque em **2. Conectar**. Se a credencial for recusada ou a versão não for suportada, **nada é salvo** e a mensagem diz o motivo.
3. **Testar:** botão *Testar* mostra a versão e as contagens (dispositivos, clientes, gateways, serviços).
4. **Relatório de compatibilidade:** em *Testes em produção*, gere o relatório de cada equipamento e **copie**. Ele traz só estados e **nomes de campos** (nenhum valor, endereço ou chave) e me permite ajustar os adaptadores à sua versão. Pode colar no chat com segurança; **nunca cole chaves**.
5. **Rede ao vivo:** confira se o *Link / WAN* e os dispositivos batem com o painel do pfSense e do UniFi.
6. **Celular:** com o Core iniciado, conecte o app e veja a aba **Rede**.
7. **Observação:** deixe rodando por alguns dias, comparando com os painéis nativos, antes de qualquer decisão sobre ações.

Em caso de dúvida ou erro, o registro do Core aparece em *Logs* e o relatório mostra qual endpoint falhou (`unsupported_version`, `credential_rejected`, `unreachable`…).

## 1. UniFi Network (API oficial)

> **UniFi Network instalado por conta própria (porta 8443, sem UniFi OS)** não tem tela de chave de API: a rota `/integration/v1` existe, mas recusa qualquer chave. A alternativa persistente e **sem 2FA** é uma **conta local com o papel Somente leitura** (*Settings → Admins & Users → Create New*, acesso só local, sem vínculo com a conta Ubiquiti). Na Central, preencha o campo **Usuário** e use a senha dessa conta como segredo; pela linha de comando, `--username NOME`. O NETRA faz login só em `/api/login` e depois apenas `GET` (`stat/*`); atalhos de ação em dispositivos continuam exigindo a Integration API. Contas ligadas à conta Ubiquiti (com 2FA) são recusadas.

1. Use uma **conta dedicada** no UniFi com a menor função possível (idealmente somente visualização). A chave de API **herda os poderes da conta** que a cria; o NETRA só faz `GET`, mas uma chave vazada valeria tanto quanto a conta. Se o UniFi exigir administrador para criar a chave, crie-a e **guarde com o mesmo cuidado de uma senha de administrador**.
2. No UniFi Network: **Integrations** (ou *Settings → Control Plane → Integrations*) → *Create API Key*. A chave aparece **uma vez**.
3. Anote a URL base (servidor próprio costuma ser `https://HOST:8443`; consoles UniFi OS usam `https://HOST`). O Core testa os dois prefixos de API (`/proxy/network/integration` e `/integration`).
4. Exige uma versão recente do Network Application (a API oficial completa pede aproximadamente 10.1.78 ou superior; **confirme na sua versão**).

```bash
cd server
../.venv/bin/python -m app.integrations add unifi --url https://HOST:8443
```

## 2. pfSense (API REST do pacote pfrest)

> [!IMPORTANT]
> O pfSense não traz API REST nativa nas versões atuais. Este adaptador usa o pacote **de terceiros** `pfSense-pkg-RESTAPI`, que **roda como root no firewall**, está em **modo de manutenção** e deixará de funcionar quando o pfSense remover o PHP ([pesquisa](../architecture/INTEGRACAO-PFSENSE-UNIFI.md)). **Instalar é decisão sua**, fora do NETRA; instale apenas em versão suportada e restrinja o acesso. O adaptador está atrás de uma interface para trocar pela API nativa quando ela estiver documentada. Sem o pacote, o pfSense aparece como "não configurado" ou "versão não suportada" e **nada quebra**.

1. Instale o pacote conforme o [guia do projeto](https://pfrest.org/INSTALL_AND_CONFIG) para a **sua** versão.
2. Em *System → User Manager*, crie um usuário **dedicado à API**, **sem** `page-all`, apenas com os privilégios de leitura necessários (confira os nomes exatos na sua instância, em *System → REST API*): status do sistema, de gateways, de interfaces e de serviços, e versão do sistema.
3. Em *System → REST API → Settings*, limite **Allowed Interfaces** e use a **lista de acesso** para aceitar somente o IP do computador do Core; em *Authentication Methods*, habilite **API Key**.
4. Em *System → REST API → Keys*, gere a chave para esse usuário (aparece uma vez).

```bash
../.venv/bin/python -m app.integrations add pfsense --url https://IP-DO-PFSENSE
```

## 3. O que o comando faz

1. Lê a **impressão digital da chave pública** do equipamento (só o handshake TLS, sem enviar nada) e a mostra. **Confira com a do painel web do equipamento** e digite `sim`. (Em automação: `--pin <impressão digital>`.) Nunca desativamos a verificação de certificado: a identidade é **fixada**, e se mudar, o Core recusa e **não envia a chave**.
2. Pede a **chave de API sem eco** (ou lê de `--secret-env NOME_DA_VARIÁVEL`; evite colocá-la na linha de comando).
3. Faz as leituras de teste. Se a chave for recusada ou a versão não for suportada, **nada é salvo**.
4. Guarda a credencial **cifrada** (AES-256-GCM) em `NETRA_INTEGRATIONS_DIR` (padrão `./data/integrations`; diretório `0700`, chave `0600`).

```bash
../.venv/bin/python -m app.integrations test      # relê tudo e mostra contagens (sem valores sensíveis)
../.venv/bin/python -m app.integrations list
../.venv/bin/python -m app.integrations remove unifi
```

Reinicie o Core ou aguarde até 1 minuto (cache) para o app refletir mudanças.

## 4. O que o Core entrega ao app

| Rota | Escopo | Conteúdo |
|:--|:--|:--|
| `GET /integrations` | viewer, admin | Estado de cada integração (`connected`, `not_configured`, `credential_rejected`, `identity_changed`, `unsupported_version`, `unreachable`, `bad_response`, `vault_error`) |
| `GET /integrations/link` | viewer, admin | Gateways de saída (estado, latência, perda) e situação geral; sem dado, `unknown` |
| `GET /integrations/pfsense` | viewer, admin | Sistema, gateways, interfaces e serviços |
| `GET /integrations/unifi` | viewer, admin | Dispositivos (estado, firmware, uptime, CPU, memória) e totais de clientes |
| `GET /integrations/unifi/clients` | **admin** | Clientes conectados (nome, tipo, IP, dispositivo de acesso), **sem MAC** |

Toda leitura é **auditada** (`integration`). Respostas têm modelos explícitos: nenhuma credencial, URL interna, impressão digital ou MAC sai do Core.

## 5. Garantias e limites

- Só `GET`; caminhos validados; resposta limitada a 5 MB; sem redirecionamentos; timeout.
- Cache curto (20 s) e cache negativo (60 s para credencial recusada ou identidade alterada) para não martelar o equipamento nem bloquear a conta.
- Uma integração com falha **não afeta** a outra nem o restante do Core.
- **Limites do cofre:** protege contra cópia do arquivo, backup e leitura por outros usuários; **não** protege contra quem já controla a conta do sistema que roda o Core. O cofre **não entra** no `app.backup` (credenciais são revogáveis: recadastre-as após restaurar).
- Fora do escopo deste guia: ações e Wake-on-LAN (ver [Controle e ações](ACOES.md)), histórico persistente das leituras, SNMP, várias instâncias por tipo, revisão de segurança independente.

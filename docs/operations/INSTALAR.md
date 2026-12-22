> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Central](CENTRAL.md) · [Serviço](SERVICO.md) · [Assinatura](ASSINATURA-ANDROID.md) · [Backlog](../TODO.md)

# Instalar o NETRA Central (Linux e Windows) (`OPS-14`)

> [!WARNING]
> **Experimental.** Os pacotes são gerados pelo CI do GitHub e testados lá (executável, instalador silencioso e desinstalação). **Não são assinados digitalmente**: o Windows pode exibir o aviso do SmartScreen ("aplicativo não reconhecido"). Confira o SHA-256 publicado na release.

Baixe sempre da página de [releases](https://github.com/DevFalconszz/NETRA/releases) (as versões são pré-releases).

## Windows (1 clique)

1. Baixe **`NETRA-Central-Setup.exe`** e execute. Não precisa de administrador nem de Python.
2. Se aparecer o SmartScreen: **Mais informações → Executar assim mesmo** (o instalador não é assinado).
3. Ao terminar, abre a **NETRA Central** no navegador. Há atalhos no Menu Iniciar e (opcional) na Área de Trabalho.

Alternativa portátil: `netra-central-windows-x64.zip` (extraia e execute `netra-central.exe`).

## Linux (1 comando)

```bash
curl -fsSL https://raw.githubusercontent.com/DevFalconszz/NETRA/main/scripts/install.sh | sh
```

O script **reconhece o sistema** (Linux x86_64; avisa se for Windows, macOS ou outra arquitetura), baixa a versão mais recente, **confere o SHA-256**, instala em `~/.local/opt/netra-central` (sem root), cria o comando `netra-central` e o atalho "NETRA Central" no menu, e abre a Central. Para desinstalar: `sh install.sh --uninstall` (seus dados são **mantidos**). Requisito: glibc 2.35 ou superior (por exemplo Ubuntu 22.04+, Debian 12+).

## Depois de instalar

1. Na Central, faça o **primeiro uso** (usuário e senha de administrador) e o Core inicia.
2. Em **Celular**, anote o endereço e a impressão digital; no app, compare e entre.
3. Em **pfSense** e **UniFi**, conecte com chaves de leitura dedicadas ([guia](INTEGRACOES.md)).
4. Se o celular não conectar, libere a porta 8443 **somente para a rede local** no firewall (a Central mostra o comando do seu sistema).

## Desinstalar

- **Windows:** Configurações → Aplicativos → NETRA Central (ou o desinstalador). **Seus dados ficam em `%LOCALAPPDATA%\NETRA`.**
- **Linux:** `sh install.sh --uninstall`. Dados em `~/.local/share/netra`.

## Limites

Sem assinatura de código (Windows) nem pacote `.deb`/`.rpm`/AppImage; sem macOS e sem ARM; sem iniciar com o sistema; sem atualização automática (instale a versão nova por cima).

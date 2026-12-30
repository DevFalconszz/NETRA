> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [Instalar](INSTALAR.md) · [Integrações](INTEGRACOES.md) · [Backup](BACKUP.md) · [Provisionamento](../security/PROVISIONAMENTO.md) · [Backlog](../TODO.md)

# NETRA Central de Comando (`OPS-13`)

> [!WARNING]
> **Experimental.** Testada no Linux (autoteste do executável) e construída/testada no CI para Windows e Linux; **nunca usada com um pfSense ou UniFi reais**. O Core começa em **somente leitura**. A Central não envia comandos aos equipamentos; ela apenas decide se o **modo de interação** do Core está ligado ([controle e ações](ACOES.md)).

A Central é o painel que roda **neste computador** (no navegador, em `127.0.0.1`) para instalar, configurar e supervisionar o Core, sem terminal. O celular continua falando só com o Core.

## Pelo terminal (`netra`)

O jeito principal de usar o NETRA é o terminal: **`netra`** abre um menu ASCII colorido (setas ou atalho de uma tecla; `Esc` volta), e cada recurso tem um comando:

| Categoria | Exemplos |
|:--|:--|
| Visão geral | `netra status` · `netra rede` · `netra logs --linhas 100` |
| Core | `netra core iniciar\|parar\|reiniciar\|status` |
| Integrações | `netra integracao conectar unifi --url https://IP:8443 --usuario CONTA` · `listar` · `testar` · `relatorio pfsense` · `remover unifi` · `chave-acao pfsense` |
| Modo | `netra modo ver` · `netra modo leitura` (kill switch) · `netra modo interacao --acao-id ID --confirmo` · `netra historico` |
| Atualização | `netra atualizar` (estado) · `verificar` · `instalar` · `auto-ligar\|auto-desligar` |
| Backup | `netra backup criar` · `netra backup listar` |
| Diagnóstico | `netra diagnostico` (ou `[D]` no menu): verifica Central, Core, permissões das chaves, certificado (aviso 30 dias antes de vencer), disco, backup, integrações, modo e atualizações; só lê e diz o que fazer em cada caso. Sai com `--json` para scripts. |
| Autocompletar | `netra completar bash` ou `zsh` gera o script (a partir dos próprios comandos, então nunca fica desatualizado). Bash: `mkdir -p ~/.local/share/bash-completion/completions && netra completar bash > ~/.local/share/bash-completion/completions/netra`. Zsh: `echo 'source <(netra completar zsh)' >> ~/.zshrc`. Testado em bash; zsh usa a compatibilidade `bashcompinit` e **não foi testado**. |
| Painel web | `netra painel` (abre o visual no navegador; `--sem-abrir` só mostra o link) |
| Primeiro uso | `netra configurar` |

Todos aceitam `--json` (para scripts) e `--sem-cor`. Segredos nunca vão na linha de comando: são pedidos sem eco ou lidos de variável de ambiente (`--segredo-env`, `--senha-env`). O terminal usa a mesma API local da Central (iniciada em segundo plano quando preciso), então tem o mesmo comportamento do painel web. Decisão: [ADR 0011](../adr/0011-terminal-primeiro.md).

## O que ela faz

| Área | O que oferece |
|:--|:--|
| **Primeiro uso** | Cria banco, certificado (identidade) do Core e o administrador, sem senha padrão, em um passo. |
| **Core** | Iniciar, parar e reiniciar; estado de saúde (pela identidade fixada); porta, processo e pasta de dados. |
| **Celular** | Endereços da rede local para digitar no app, **impressão digital** do Core com botão de copiar e a dica de firewall do **seu** sistema (Windows ou Linux). |
| **pfSense e UniFi** | Formulário em 2 passos: **ler a identidade** do equipamento (você confere com o painel dele) e **conectar** com a chave de API. Testar, remover e ver o estado. |
| **Rede ao vivo** | Link/WAN (gateways), pfSense e UniFi, lidos pelo Core. |
| **Testes em produção** | **Relatório de compatibilidade**: o que cada equipamento respondeu, só com estados e *nomes* de campos (nenhum valor, endereço ou chave), para copiar e enviar ao desenvolvedor ajustar os adaptadores. |
| **Modo de operação** | Interruptor do **modo de interação** (desligado por padrão), habilitação das ações **uma a uma**, **chave de ação** por equipamento, histórico de ações e o botão **Voltar ao modo somente leitura agora** (kill switch). Veja [Controle e ações](ACOES.md). |
| **Atualizações** | Procura sozinha, ao abrir e a cada poucas horas, uma versão nova no GitHub oficial e a **identifica na tela** (com as notas). *Atualizar agora* baixa o pacote do seu sistema, confere o SHA-256, para o Core, instala e reabre a Central; só acontece **quando você pedir**. Dá para desligar a verificação automática e há *Verificar agora*. Sem internet, mantém o último resultado e tenta de novo depois. |
| **Logs e backup** | Registro do Core; backup cifrado (banco e identidade). |

## Como ela é protegida

- Escuta **somente em `127.0.0.1`**; `Host` diferente é recusado (contra *DNS rebinding*).
- Acesso por **token aleatório por execução**, trocado por cookie `HttpOnly` e `SameSite=Strict`. O link com o token fica em um arquivo `0600` na pasta de dados; só quem já controla a sua conta do sistema o lê.
- Escritas exigem o cabeçalho `X-Netra-Console` e a origem do próprio console; **CSP restritiva**, sem scripts em linha nem recursos externos.
- Credenciais digitadas **nunca são registradas nem devolvidas**; a impressão digital do equipamento é conferida de novo no momento de conectar, **antes** de enviar a chave.
- A configuração inicial **não existe na API do Core** (há teste que falha se aparecer): só nesta Central local.

## Onde ficam os dados

| Sistema | Pasta |
|:--|:--|
| Linux | `~/.local/share/netra` |
| Windows | `%LOCALAPPDATA%\NETRA` |
| Outro | variável `NETRA_HOME` |

Contém `netra.db`, `tls/` (chave e certificado), `integrations/` (cofre cifrado), `backups/` e `logs/`. **Desinstalar o programa não apaga essa pasta.** Para ver os caminhos: `netra-central paths`.

## Linha de comando (opcional)

```bash
netra-central                      # abre a Central
netra-central core --port 8443     # só o Core (usado pela Central)
netra-central integrations list    # CLI das integrações; também: add, test, report, remove
netra-central backup create ARQ --tls-dir PASTA --passphrase-env VAR
netra-central update [--check] [--yes]   # procura (e instala) versão nova
netra-central self-test            # verifica a instalação de ponta a ponta
```

## Limites e o que falta

- O Core fica acessível na **rede local** enquanto estiver iniciado; o firewall do sistema não é alterado pela Central (só orientado).
- Não é um serviço do sistema: se a Central fechar, o Core para. Iniciar no boot (serviço Windows/systemd) continua pendente (`OPS-11/12`).
- A [atualização](INSTALAR.md) é identificada sozinha e instalada a pedido; não há validação em um Windows interativo real (só no CI).
- [Ações](ACOES.md) são experimentais, desligadas por padrão e não testadas em equipamento real; não há histórico persistente das leituras nem revisão de segurança independente.

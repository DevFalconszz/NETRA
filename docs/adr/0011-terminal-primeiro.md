> [!NOTE]
> **NETRA · Navegação**
> [Visão](../../README.md) · [Documentação](../README.md) · [ADRs](README.md) · [Central](../operations/CENTRAL.md) · [Backlog](../TODO.md)

# ADR 0011 — NETRA terminal-primeiro (menu ASCII e comandos), painel web opcional

- **Status:** Aceito (pedido do mantenedor em 2026-12-22)
- **Data:** 2026-12-22
- **Decisão relacionada:** `CLI-01`, `CLI-02`, `CLI-03`, `OPS-13`

## Contexto

A Central de Comando nasceu como painel web local. O operador usa o NETRA principalmente por terminal e quer que o painel visual seja uma opção, não o caminho principal. O Core roda em um PC Linux (e, em teoria, Windows); distribuições variam, e o terminal pode não ter cor, UTF-8 ou sequer ser interativo (scripts, SSH sem TTY).

## Decisão

1. O comando **`netra`** é a entrada principal. Sem argumentos e em terminal interativo, abre um **menu ASCII colorido** com setas, atalho de uma tecla por item e submenus; fora de terminal, mostra a ajuda.
2. Os mesmos recursos existem como **comandos categorizados** (`netra status|core|integracao|rede|modo|historico|atualizar|backup|logs|painel|configurar`), todos com `--json` para scripts e `--sem-cor`.
3. O terminal **não reimplementa a lógica**: fala com a API local da Central (127.0.0.1, token em `central.json` legível só pelo usuário, `Host`/`Origin`/CSP), iniciando-a em segundo plano se preciso. Painel web e terminal têm, portanto, o mesmo comportamento e as mesmas proteções.
4. O painel web abre **somente** por `netra painel` (ou pelo atalho do menu de aplicativos).
5. **Portabilidade:** só biblioteca padrão (ANSI e `termios`, sem `curses`/`ncurses`); cor só quando a saída é um terminal e `NO_COLOR`/`TERM=dumb` não estão definidos; molduras Unicode só se a codificação for UTF-8, senão ASCII; sem terminal interativo, a leitura de teclas vira leitura de linhas.
6. Segredos nunca vão para a linha de comando: são pedidos sem eco ou lidos de variável de ambiente (`--segredo-env`, `--senha-env`). Ativar o modo de interação exige `--confirmo` (comando) ou digitar `ENTENDI` (menu); o kill switch continua a um comando/tecla de distância.

## Consequências

**Positivas:** uso por SSH, scripts e automação; uma só lógica; funciona em qualquer distribuição glibc sem dependências extras.

**Negativas:** a Central fica em segundo plano enquanto o NETRA está em uso (não há comando de encerrá-la ainda); o executável é glibc (não roda em Alpine/musl); Windows tem leitura de teclas via `msvcrt`, **não validada** em terminal real.

**Pendências:** testes em contêineres de várias distribuições (`CLI-03`), comando para encerrar a Central e conclusão da paridade com o painel (relatório de compatibilidade no menu, chaves de ação).

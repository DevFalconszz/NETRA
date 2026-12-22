"""Execução do ``netra``: interpreta os argumentos, chama o comando e escreve texto ou JSON."""

import contextlib
import json
import sys
from collections.abc import Callable

from app.paths import Layout
from app.tui.ansi import Ui, default_ui, read_key
from app.tui.client import CentralClient, CliError
from app.tui.commands import COMMANDS, build_parser


def _validate(args) -> None:
    if args.comando == "integracao":
        if args.acao == "conectar" and not (args.tipo and args.url):
            raise CliError("Use: netra integracao conectar pfsense|unifi --url https://ENDERECO[:PORTA]")
        if args.acao in ("relatorio", "remover", "chave-acao") and not args.tipo:
            raise CliError(f"Informe o tipo: netra integracao {args.acao} pfsense|unifi")
    if args.comando == "logs" and not 1 <= args.linhas <= 500:
        raise CliError("--linhas deve estar entre 1 e 500.")


def run(argv: list[str], layout: Layout, *, out=None, err=None, ui: Ui | None = None, client: CentralClient | None = None,
        keys: Callable[[], str] = read_key, interactive: bool | None = None) -> int:
    out, err = out or sys.stdout, err or sys.stderr
    parser = build_parser()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            args = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else 0
    ui = Ui(False, False) if args.sem_cor else (ui or default_ui(out))
    client = client or CentralClient(layout)
    tty = (sys.stdin.isatty() and getattr(out, "isatty", lambda: False)()) if interactive is None else interactive
    try:
        if args.comando in (None, "menu"):
            if args.comando is None and not tty:
                parser.print_help(out)
                return 0
            from app.tui.menu import Menu

            return Menu(client, ui, out, keys=keys).run()
        _validate(args)
        data_fn, text_fn = COMMANDS[args.comando]
        data = data_fn(client, args)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2), file=out)
        else:
            print("\n".join(text_fn(ui, data)), file=out)
        return 0
    except CliError as error:
        print(f"Erro: {error}", file=err)
        return 1
    except KeyboardInterrupt:
        print("\nInterrompido.", file=err)
        return 130

"""Autocompletar do terminal (bash e zsh) gerado a partir do próprio ``build_parser()``: novos comandos entram sozinhos."""

import argparse
import shlex

from app.tui.commands import build_parser


def _model() -> dict:
    parser = build_parser()
    global_options = sorted(o for a in parser._actions for o in a.option_strings if o.startswith("--"))   # noqa: SLF001
    commands: dict[str, dict] = {}
    for action in parser._actions:   # noqa: SLF001
        if isinstance(action, argparse._SubParsersAction):   # noqa: SLF001
            for name, sub in action.choices.items():
                positions: list[list[str]] = []
                options, with_value = [], []
                for a in sub._actions:   # noqa: SLF001
                    if a.option_strings:
                        long = [o for o in a.option_strings if o.startswith("--")]
                        options += long
                        if a.nargs != 0:
                            with_value += long
                    elif a.dest != "help":
                        positions.append(list(a.choices) if a.choices else [])
                commands[name] = {"positions": positions, "options": sorted(set(options) - {"--help"}), "with_value": sorted(set(with_value))}
    return {"global": global_options, "commands": commands}


def generate(shell: str) -> str:
    if shell not in ("bash", "zsh"):
        raise ValueError("Use bash ou zsh.")
    model = _model()
    setup, positional = [], []
    for name, info in model["commands"].items():
        setup.append(f"    {name}) opts={shlex.quote(' '.join(info['options']))}; valopts={shlex.quote(' '.join(info['with_value']))};;\n")
        choices = "".join(f"        {i}) words={shlex.quote(' '.join(c))};;\n" for i, c in enumerate(info["positions"]) if c)
        positional.append(f"    {name})\n      case $pos in\n{choices}      esac;;\n")
    head = ("# NETRA: autocompletar de `netra` (gerado por `netra completar`; não edite)\n"
            + ("autoload -U +X bashcompinit && bashcompinit\n" if shell == "zsh" else ""))
    return head + f"""_netra() {{
  local cur="${{COMP_WORDS[COMP_CWORD]}}" cmd="" pos=0 i=1 w opts="" valopts="" words=""
  COMPREPLY=()
  while [ $i -lt $COMP_CWORD ] && [ -z "$cmd" ]; do      # 1) acha o comando (opções globais não levam valor)
    w="${{COMP_WORDS[i]}}"
    case "$w" in -*) ;; *) cmd="$w";; esac
    i=$((i+1))
  done
  if [ -z "$cmd" ]; then
    case "$cur" in
      -*) COMPREPLY=( $(compgen -W {shlex.quote(' '.join(model['global']))} -- "$cur") );;
      *) COMPREPLY=( $(compgen -W {shlex.quote(' '.join(model['commands']))} -- "$cur") );;
    esac
    return 0
  fi
  case "$cmd" in
{''.join(setup)}  esac
  while [ $i -lt $COMP_CWORD ]; do                        # 2) conta as posições, pulando o valor das opções que o têm
    w="${{COMP_WORDS[i]}}"
    case "$w" in
      -*) case " $valopts " in *" $w "*) i=$((i+1));; esac;;
      *) pos=$((pos+1));;
    esac
    i=$((i+1))
  done
  case "$cmd" in
{''.join(positional)}  esac
  case "$cur" in
    -*) words="$opts {' '.join(model['global'])}";;
  esac
  COMPREPLY=( $(compgen -W "$words" -- "$cur") )
  return 0
}}
complete -F _netra netra
"""

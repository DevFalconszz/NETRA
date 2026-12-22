"""Terminal portátil: cores ANSI, molduras (Unicode com alternativa ASCII) e leitura de teclas, só com a biblioteca padrão.

Compatível com qualquer distribuição Linux: sem ``curses``/``ncurses`` nem pacotes extras. Sem cor quando a saída não é um
terminal, quando ``NO_COLOR`` está definida ou ``TERM=dumb``; sem moldura Unicode quando a codificação não é UTF-8.
"""

import os
import re
import shutil
import sys

_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
CODES = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35", "cyan": "36",
         "white": "97", "ok": "38;5;48", "acc": "38;5;49", "violet": "38;5;141", "sky": "38;5;81", "grey": "38;5;245",
         "bad": "38;5;204", "warn": "38;5;221"}


def visible(text: str) -> int:
    return len(_ANSI.sub("", text))


def color_supported(stream=None, environ=None) -> bool:
    env = os.environ if environ is None else environ
    stream = stream or sys.stdout
    return bool(getattr(stream, "isatty", lambda: False)()) and "NO_COLOR" not in env and env.get("TERM", "") != "dumb"


def unicode_supported(stream=None) -> bool:
    encoding = (getattr(stream or sys.stdout, "encoding", None) or "").lower().replace("-", "")
    return encoding == "utf8"


class Ui:
    """Estilo e molduras. ``color=False`` devolve o texto puro."""

    def __init__(self, color: bool = False, unicode: bool = False, width: int | None = None):
        self.color, self.unicode = color, unicode
        columns = shutil.get_terminal_size((88, 24)).columns or 88   # pty sem tamanho informado devolve 0
        self.width = width or max(40, min(columns, 100))
        self.box = ("╭", "╮", "╰", "╯", "─", "│") if unicode else ("+", "+", "+", "+", "-", "|")

    def paint(self, text: str, *styles: str) -> str:
        if not self.color or not styles:
            return text
        return "\x1b[" + ";".join(CODES[s] for s in styles) + "m" + text + "\x1b[0m"

    def pad(self, text: str, width: int) -> str:
        return text + " " * max(0, width - visible(text))

    def framed(self, lines: list[str], title: str = "", style: str = "acc") -> list[str]:
        tl, tr, bl, br, h, v = self.box
        inner = self.width - 4
        label = f" {title} " if title else ""
        top = self.paint(tl + h, style) + self.paint(label, "bold", style) + self.paint(h * max(0, self.width - 3 - len(label)) + tr, style)
        out = [top]
        for line in lines:
            clipped = line if visible(line) <= inner else _ANSI.sub("", line)[:inner]
            out.append(self.paint(v, style) + " " + self.pad(clipped, inner) + " " + self.paint(v, style))
        out.append(self.paint(bl + h * (self.width - 2) + br, style))
        return out

    def rule(self, label: str = "") -> str:
        text = (f" {label} " if label else "")
        return self.paint("─" if self.unicode else "-", "grey") * 2 + self.paint(text, "bold") + self.paint(("─" if self.unicode else "-") * max(0, self.width - 2 - len(text)), "grey")

    def dot(self, level: str) -> str:
        symbol = "●" if self.unicode else "*"
        return self.paint(symbol, {"ok": "ok", "warn": "warn", "bad": "bad"}.get(level, "grey"))


def default_ui(stream=None) -> Ui:
    return Ui(color=color_supported(stream), unicode=unicode_supported(stream))


# ---------- teclas ----------
def read_key() -> str:
    """Uma tecla: ``up``, ``down``, ``left``, ``right``, ``enter``, ``esc``, ``backspace`` ou o caractere digitado (minúsculo).

    Sem terminal interativo (canal, arquivo), lê uma linha: o primeiro caractere vale como tecla e linha vazia é ``enter``.
    """
    if not sys.stdin.isatty():
        line = sys.stdin.readline()
        if line == "":
            return "esc"
        return line.strip().lower()[:1] or "enter"
    if os.name == "nt":
        import msvcrt

        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(msvcrt.getwch(), "")
        return _plain(char)
    import select
    import termios
    import tty

    descriptor = sys.stdin.fileno()
    saved = termios.tcgetattr(descriptor)
    try:
        tty.setcbreak(descriptor, termios.TCSANOW)   # TCSAFLUSH descartaria o que foi digitado durante o desenho da tela
        char = os.read(descriptor, 1).decode("utf-8", "ignore")
        if char == "\x1b":
            if not select.select([descriptor], [], [], 0.05)[0]:
                return "esc"
            rest = os.read(descriptor, 2).decode("utf-8", "ignore")
            return {"[A": "up", "[B": "down", "[C": "right", "[D": "left"}.get(rest, "")
        return _plain(char)
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, saved)


def _plain(char: str) -> str:
    if char in ("\r", "\n"):
        return "enter"
    if char in ("\x7f", "\b"):
        return "backspace"
    if char == "\x03":
        raise KeyboardInterrupt
    return char.lower()


def clear(out) -> None:
    out.write("\x1b[2J\x1b[H")

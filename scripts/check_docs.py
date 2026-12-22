#!/usr/bin/env python3
"""Verifica links locais Markdown/HTML e estrutura básica do site, sem rede."""

from __future__ import annotations

import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
INLINE_LINK = re.compile(r"!?\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+[^)]*)?\)")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+).*?\1")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.duplicates: list[str] = []
        self.links: list[tuple[int, str]] = []
        self.tags: set[str] = set()
        self.doctype = False

    def handle_decl(self, decl):
        self.doctype = decl.lower() == "doctype html"

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        attrs = dict(attrs)
        identifier = attrs.get("id")
        if identifier:
            if identifier in self.ids:
                self.duplicates.append(identifier)
            self.ids.add(identifier)
        for name in ("href", "src"):
            if tag != "base" and attrs.get(name):
                self.links.append((self.getpos()[0], attrs[name]))


def markdown_links(text: str):
    marker = None
    for line_number, line in enumerate(text.splitlines(), 1):
        fence = FENCE.match(line)
        if fence:
            value = fence.group(1)
            if marker is None:
                marker = value
            elif value[0] == marker[0] and len(value) >= len(marker):
                marker = None
            continue
        if marker is None:
            line = INLINE_CODE.sub("", line)
            for match in INLINE_LINK.finditer(line):
                yield line_number, match.group(1) or match.group(2)


def check_files(root: Path, paths: list[Path]) -> list[str]:
    root = root.resolve()
    errors = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        page = None
        if path.suffix.lower() == ".html":
            page = Page()
            page.feed(text)
            if not page.doctype or not {"html", "head", "body"}.issubset(page.tags):
                errors.append(f"{path.relative_to(root)}: estrutura HTML básica ausente")
            errors.extend(f"{path.relative_to(root)}: id duplicado {identifier}" for identifier in page.duplicates)
            links = page.links
        else:
            links = markdown_links(text)
        for line, target in links:
            url = urlsplit(target)
            if url.scheme or url.netloc or target.startswith("//"):
                continue
            decoded = unquote(url.path)
            if decoded.startswith(("/netra/", "/NETRA/")):
                destination = root / "docs" / decoded[len("/netra/"):]
            elif decoded.startswith("/"):
                errors.append(f"{path.relative_to(root)}:{line}: caminho absoluto não suportado: {target}")
                continue
            else:
                destination = path.parent / decoded if decoded else path
            destination = destination.resolve()
            if not destination.is_relative_to(root) or not destination.exists():
                errors.append(f"{path.relative_to(root)}:{line}: destino local ausente: {target}")
                continue
            if page and not decoded and url.fragment and unquote(url.fragment) not in page.ids:
                errors.append(f"{path.relative_to(root)}:{line}: âncora HTML ausente: {target}")
    return errors


def main() -> int:
    result = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                            cwd=ROOT, check=True, stdout=subprocess.PIPE)
    names = result.stdout.decode("utf-8").split("\0")
    # A página da Central de Comando é interface servida na raiz do console local, não documentação.
    paths = sorted({ROOT / name for name in names if name and Path(name).suffix.lower() in {".md", ".html"}
                    and not name.startswith("server/app/console/static/") and (ROOT / name).is_file()})
    errors = check_files(ROOT, paths)
    for error in errors:
        print(error, file=sys.stderr)
    print(f"Documentos verificados: {len(paths)}; erros: {len(errors)}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())

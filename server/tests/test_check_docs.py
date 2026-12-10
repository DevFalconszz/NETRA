"""Valida o escopo local do verificador sem rede ou escrita no repositório."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_docs.py"
SPEC = importlib.util.spec_from_file_location("check_docs", SCRIPT)
check_docs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_docs)


def test_markdown_paths_code_fences_and_external_links(tmp_path):
    document = tmp_path / "index.md"
    (tmp_path / "existe com espaço.md").write_text("# conteúdo", encoding="utf-8")
    document.write_text(
        "[ok](existe%20com%20espaço.md) [externo](https://example.com/missing)\n"
        "`[código](ignorado.md)`\n```md\n[exemplo](ignorado.md)\n```\n"
        "[quebrado](ausente.md)\n", encoding="utf-8")
    errors = check_docs.check_files(tmp_path, [document])
    assert len(errors) == 1 and "ausente.md" in errors[0]


def test_html_structure_ids_local_resources_and_fragments(tmp_path):
    doc = tmp_path / "index.html"
    doc.write_text('<!doctype html><html><head></head><body><div id="a"></div>'
                   '<a href="#a">ok</a><a href="#missing">x</a>'
                   '<img src="missing.png"><div id="a"></div></body></html>', encoding="utf-8")
    errors = check_docs.check_files(tmp_path, [doc])
    assert len(errors) == 3
    assert any("duplicado" in error for error in errors)
    assert any("âncora" in error for error in errors)
    assert any("missing.png" in error for error in errors)
    doc.write_text("<p>sem estrutura</p>", encoding="utf-8")
    assert any("estrutura HTML" in error for error in check_docs.check_files(tmp_path, [doc]))


def test_cannot_resolve_local_link_outside_repository(tmp_path):
    doc = tmp_path / "index.md"
    doc.write_text("[fora](../fora.md)", encoding="utf-8")
    assert len(check_docs.check_files(tmp_path, [doc])) == 1

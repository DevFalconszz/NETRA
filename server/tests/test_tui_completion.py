"""Autocompletar do terminal: gerado do parser e exercitado em um bash real."""

import json
import shutil
import subprocess

import pytest

from app.tui.commands import build_parser
from app.tui.completion import _model, generate
from tests.test_tui import term  # noqa: F401  (fixture reutilizada)

BASH = shutil.which("bash")


def complete(script_path, words, trailing_space=True):
    """Simula o Tab no bash: ``words`` são as palavras já digitadas e a próxima (vazia) é a que se completa."""
    quoted = " ".join(f"'{w}'" for w in words) + (" ''" if trailing_space else "")
    code = f"source '{script_path}'; COMP_WORDS=({quoted}); COMP_CWORD=$(( ${{#COMP_WORDS[@]}} - 1 )); _netra; echo \"${{COMPREPLY[*]}}\""
    return subprocess.run([BASH, "-c", code], capture_output=True, text=True, timeout=30).stdout.split()


@pytest.fixture()
def script(tmp_path):
    path = tmp_path / "netra.bash"
    path.write_text(generate("bash"))
    return path


def test_model_follows_the_real_parser():
    model = _model()
    parser_commands = next(a for a in build_parser()._actions if hasattr(a, "choices") and a.choices and "status" in a.choices).choices  # noqa: SLF001
    assert set(model["commands"]) == set(parser_commands)                                # nenhum comando esquecido
    assert model["commands"]["core"]["positions"] == [["status", "iniciar", "parar", "reiniciar"]]
    assert "--url" in model["commands"]["integracao"]["with_value"] and "--sim" not in model["commands"]["integracao"]["with_value"]
    assert "--json" in model["global"] and "--help" not in model["commands"]["status"]["options"]


@pytest.mark.skipif(BASH is None, reason="bash ausente")
def test_bash_completion_is_position_aware_and_skips_option_values(script):
    assert {"status", "core", "integracao", "diagnostico", "completar"} <= set(complete(script, ["netra"]))
    assert complete(script, ["netra", "co"], trailing_space=False) == ["core", "configurar", "completar"]
    assert complete(script, ["netra", "core"]) == ["status", "iniciar", "parar", "reiniciar"]
    assert "conectar" in complete(script, ["netra", "integracao"])
    assert set(complete(script, ["netra", "integracao", "conectar"])) == {"pfsense", "unifi"}
    assert complete(script, ["netra", "integracao", "conectar", "unifi", "--url", "https://exemplo"]) == []     # valor da opção não conta como posição
    assert "--confirmo" in complete(script, ["netra", "modo", "interacao", "--"], trailing_space=False)
    assert complete(script, ["netra", "--j"], trailing_space=False) == ["--json"]
    assert complete(script, ["netra", "comando-inexistente", ""], trailing_space=False) == []                  # nada a sugerir, sem erro


@pytest.mark.skipif(BASH is None, reason="bash ausente")
def test_generated_script_has_valid_bash_syntax(script):
    assert subprocess.run([BASH, "-n", str(script)], capture_output=True).returncode == 0


def test_zsh_variant_enables_bash_compatibility_and_unknown_shells_are_refused():
    zsh = generate("zsh")
    assert zsh.startswith("# NETRA") and "bashcompinit" in zsh and "complete -F _netra netra" in zsh
    assert "bashcompinit" not in generate("bash")
    with pytest.raises(ValueError):
        generate("fish")


def test_command_prints_script_and_json(term):  # noqa: F811
    cli, *_ = term
    code, out, _ = cli("completar", "bash")
    assert code == 0 and "_netra()" in out and "complete -F _netra netra" in out
    data = json.loads(cli("--json", "completar", "zsh")[1])
    assert data["shell"] == "zsh" and "bashcompinit" in data["script"]
    assert cli("completar", "fish")[0] == 2                                                     # argparse recusa shell desconhecido

#!/usr/bin/env python3
"""NETRA no terminal ponta a ponta com o executável REAL (Linux): `netra` inicia a Central em segundo plano, configura,
liga o Core, consulta e encerra tudo. Dados sintéticos em pasta temporária.

    test_cli_e2e.py EXECUTAVEL
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def main(exe: Path) -> int:
    with tempfile.TemporaryDirectory(prefix="netra-cli-e2e-") as directory:
        env = {**os.environ, "NETRA_HOME": str(Path(directory) / "dados"), "NETRA_ADMIN_PASSWORD": "senha-sintetica-de-teste-1",
               "TERM": "dumb", "NO_COLOR": "1", "NETRA_CORE_PORT": "18443"}

        def netra(*args, timeout=180):
            return subprocess.run([str(exe), "cli", *args], env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)

        help_ = netra("--help")
        assert help_.returncode == 0 and "integracao" in help_.stdout and "menu" in help_.stdout, help_.stdout + help_.stderr
        # sem terminal interativo, `netra` sem argumentos mostra a ajuda em vez de travar no menu
        bare = netra()
        assert bare.returncode == 0 and "NETRA no terminal" in bare.stdout, bare.stdout + bare.stderr
        try:
            status = netra("--json", "status")                              # inicia a Central em segundo plano
            assert status.returncode == 0, status.stdout + status.stderr
            data = json.loads(status.stdout)
            assert data["state"]["setup"]["initialized"] is False and data["mode"]["mode"] == "read_only"
            core = netra("core", "iniciar")
            assert core.returncode == 1 and "configuração inicial" in core.stderr, core.stdout + core.stderr
            setup = netra("configurar", "--usuario", "administrador", "--senha-env", "NETRA_ADMIN_PASSWORD")
            assert setup.returncode == 0 and "NETRA configurado" in setup.stdout, setup.stdout + setup.stderr
            start = netra("core", "iniciar")
            assert start.returncode == 0, start.stdout + start.stderr
            deadline = time.monotonic() + 60
            while "em execução" not in netra("core", "status").stdout:
                assert time.monotonic() < deadline, "o Core não ficou saudável"
                time.sleep(2)
            mode = netra("--json", "modo", "ver")
            assert json.loads(mode.stdout)["mode"] == "read_only"
            assert "NETRA" in netra("status").stdout and netra("integracao", "listar").returncode == 0
            panel = netra("painel", "--sem-abrir")
            assert panel.returncode == 0 and "http://127.0.0.1:" in panel.stdout
            print("Terminal: status, configuração, Core, modo, integrações e painel validados com o executável real.")
        finally:
            stop = netra("encerrar")
            assert stop.returncode == 0 or "não está em execução" in stop.stderr, stop.stdout + stop.stderr
            time.sleep(3)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]))) if len(sys.argv) == 2 else SystemExit(__doc__)

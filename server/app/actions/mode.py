"""Modo de operação e kill switch.

O padrão é **somente leitura**. O modo de interação e a lista de ações habilitadas só mudam por um arquivo local
alterado pela Central de Comando (neste computador); a API do Core e o app **não** conseguem alterá-lo. O arquivo é
relido a cada pedido (vale na hora, sem reiniciar). Qualquer erro de leitura, arquivo adulterado, tipo inesperado ou
variável ``NETRA_FORCE_READ_ONLY`` resultam em somente leitura (falha fechada).
"""

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

READ_ONLY = "read_only"
INTERACTIVE = "interactive"


@dataclass(frozen=True)
class Mode:
    mode: str = READ_ONLY
    enabled: frozenset[str] = frozenset()
    changed_at: str | None = None

    @property
    def interactive(self) -> bool:
        return self.mode == INTERACTIVE

    def allows(self, action_id: str) -> bool:
        return self.interactive and action_id in self.enabled


class ModeStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def read(self) -> Mode:
        if os.environ.get("NETRA_FORCE_READ_ONLY", "").strip().lower() in ("1", "true", "yes", "sim"):
            return Mode()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("mode") != INTERACTIVE:
                return Mode(changed_at=data.get("changed_at") if isinstance(data.get("changed_at"), str) else None)
            enabled = data.get("enabled", [])
            if not isinstance(enabled, list) or not all(isinstance(item, str) for item in enabled):
                return Mode()
            return Mode(INTERACTIVE, frozenset(enabled), data.get("changed_at") if isinstance(data.get("changed_at"), str) else None)
        except (OSError, ValueError, AttributeError):
            return Mode()

    def write(self, mode: str, enabled: list[str] | None = None) -> Mode:
        if mode not in (READ_ONLY, INTERACTIVE):
            raise ValueError("Modo inválido.")
        data = {"mode": mode, "enabled": sorted(set(enabled or [])),
                "changed_at": datetime.now(timezone.utc).isoformat()}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(temporary, self.path)
        return self.read()

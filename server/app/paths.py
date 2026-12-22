"""Sistema operacional, pastas de dados e recursos empacotados (funciona também dentro de um executável PyInstaller)."""

import os
import platform
import sys
from pathlib import Path


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_dir() -> Path:
    """Raiz dos recursos (``migrations/``, ``app/console/static``): pasta do bundle ou a pasta ``server/``."""
    if frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[1]


def os_kind() -> str:
    system = platform.system().lower()
    return "windows" if system == "windows" else "macos" if system == "darwin" else "linux"


def os_label() -> str:
    names = {"windows": "Windows", "linux": "Linux", "macos": "macOS"}
    return f"{names[os_kind()]} ({platform.machine() or 'desconhecido'})"


def data_home() -> Path:
    """Onde ficam banco, certificado, cofre, backups e logs. ``NETRA_HOME`` tem prioridade."""
    override = os.environ.get("NETRA_HOME")
    if override:
        return Path(override).expanduser()
    kind = os_kind()
    if kind == "windows":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "NETRA"
    if kind == "macos":
        return Path.home() / "Library" / "Application Support" / "NETRA"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "netra"


class Layout:
    def __init__(self, home: Path):
        self.home = home
        self.database = home / "netra.db"
        self.tls = home / "tls"
        self.integrations = home / "integrations"
        self.backups = home / "backups"
        self.logs = home / "logs"
        self.mode_file = home / "mode.json"

    @property
    def database_url(self) -> str:
        return "sqlite:///" + self.database.as_posix()

    def ensure(self) -> None:
        self.home.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name == "posix":
            self.home.chmod(0o700)
        for folder in (self.backups, self.logs):
            folder.mkdir(exist_ok=True, mode=0o700)


def apply_environment(layout: Layout) -> None:
    """Aponta o Core para as pastas da instalação. Deve rodar **antes** de importar ``app.main``/``app.db``."""
    layout.ensure()
    os.environ.setdefault("NETRA_ENV", "production")
    os.environ.setdefault("NETRA_DATABASE_URL", layout.database_url)
    os.environ.setdefault("NETRA_INTEGRATIONS_DIR", str(layout.integrations))
    os.environ.setdefault("NETRA_LOG_LEVEL", "INFO")
    os.environ.setdefault("NETRA_MODE_FILE", str(layout.mode_file))

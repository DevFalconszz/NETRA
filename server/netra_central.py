"""Entrada do executável (PyInstaller): ``netra-central``."""

import multiprocessing

from app.launcher import entry

if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(entry())

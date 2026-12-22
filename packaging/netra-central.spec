# -*- mode: python ; coding: utf-8 -*-
# Executável autônomo do NETRA Central (PyInstaller, modo pasta). Uso, da raiz do repositório:
#   pyinstaller packaging/netra-central.spec --noconfirm
import os
import sys

from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))   # os caminhos do spec são relativos à pasta do spec

hidden = (collect_submodules("uvicorn") + collect_submodules("app") + collect_submodules("alembic", filter=lambda name: not name.startswith("alembic.testing"))
          + collect_submodules("sqlalchemy.dialects.sqlite") + ["argon2", "_argon2_cffi_bindings", "cryptography.hazmat.primitives.ciphers.aead"])
datas = [(os.path.join(ROOT, "server", "migrations"), "migrations"),
         (os.path.join(ROOT, "server", "app", "console", "static"), "app/console/static")]

analysis = Analysis(
    [os.path.join(ROOT, "server", "netra_central.py")], pathex=[os.path.join(ROOT, "server")], datas=datas, hiddenimports=hidden,
    excludes=["tkinter", "pytest", "ruff", "jsonschema", "openapi_spec_validator", "yaml", "httpx"],
)
pyz = PYZ(analysis.pure)
exe = EXE(pyz, analysis.scripts, [], exclude_binaries=True, name="netra-central", console=(sys.platform != "win32"))
coll = COLLECT(exe, analysis.binaries, analysis.datas, name="netra-central")

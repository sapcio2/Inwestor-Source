# -*- mode: python ; coding: utf-8 -*-
"""WIN1.5 build foundation. Build on native Windows from repo root."""
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

# SPECPATH is the directory containing this spec: <repo>/deployment/windows.
# Its second parent is the repository root. Do not use parents[0] here.
root = Path(SPECPATH).resolve().parents[1]
if not (root / 'app' / 'windows_portable_launcher.py').is_file():
    raise RuntimeError(f'Invalid repository root for spec: {root}')
frontend = root / 'app' / 'frontend'
if not (frontend / 'index.html').is_file():
    raise RuntimeError(f'Missing frontend: {frontend}')

# Preserve relative app/frontend paths within the frozen distribution.
datas = [(str(frontend), 'app/frontend')]
hiddenimports = collect_submodules('uvicorn')

analysis = Analysis(
    [str(root / 'app' / 'windows_portable_launcher.py')],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name='Inwestor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
)
coll = COLLECT(analysis.binaries, analysis.datas, exe, name='Inwestor', strip=False, upx=False)

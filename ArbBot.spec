# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

# Bundle config files so app finds them when run from exe
config_src = Path('config')
datas = [(str(config_src), 'config')] if config_src.exists() else []

a = Analysis(
    ['src/app/main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'PySide6.QtCore',
        'PySide6.QtWidgets',
        'PySide6.QtGui',
        'ccxt',
        # App modules that PyInstaller can occasionally miss
        'src.app.ui.theme',
        'src.providers.sports_arb',
        'src.providers.sports_sources.base',
        'src.providers.sports_sources.bovada',
        'src.providers.sports_sources.espn',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ArbBot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for WinRice."""

import sys
from pathlib import Path

block_cipher = None

# Project paths
PROJECT_ROOT = Path(SPECPATH)
PROFILES_DIR = PROJECT_ROOT / "profiles"

# Collect all profile INI files
profile_files = [(str(f), "profiles") for f in PROFILES_DIR.glob("*.ini")]

a = Analysis(
    ["winrice/main.py"],
    pathex=[str(PROJECT_ROOT)],
    binaries=[],
    datas=profile_files,
    hiddenimports=[
        "winrice.core.models",
        "winrice.core.profile_manager",
        "winrice.gui.main_window",
        "winrice.gui.widgets",
        "winrice.gui.dialogs",
        "winrice.system.settings",
        "winrice.lib.registry",
        "winrice.lib.elevation",
        "pydantic",
        "pydantic_core",
        "win32api",
        "win32con",
        "win32event",
        "win32process",
        "win32service",
        "win32serviceutil",
        "win32security",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
        "PIL",
        "cv2",
        "tensorflow",
        "torch",
        "pytest",
        "hypothesis",
        "mypy",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="WinRice",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # GUI application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,  # Request admin privileges
    uac_uiaccess=False,
    icon=None,  # Add icon path if available
    version=None,  # Add version info file if available
)

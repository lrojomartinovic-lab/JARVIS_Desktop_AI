# -*- mode: python ; coding: utf-8 -*-
"""Windows onedir bundle for the authenticated JARVIS worker."""
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve().parents[1]
PACKAGE_NAMES = [
    "mediapipe", "cv2", "numpy",
    "fastapi", "starlette", "uvicorn", "websockets", "httpx",
    "pydantic", "pydantic_settings", "cryptography", "keyring",
    "sounddevice", "faster_whisper", "ctranslate2", "av",
    "piper_tts", "onnxruntime", "scipy",
]
datas, binaries, hiddenimports = [], [], []
for package in PACKAGE_NAMES:
    package_datas, package_binaries, package_hidden = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hidden

hiddenimports += [
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.on",
    "websockets.legacy",
    "websockets.legacy.server",
    "websockets.legacy.client",
    "piper_tts.download_voices",
    "faster_whisper.utils",
    "jarvis.host",
    "jarvis.server",
    "jarvis.vision",
    "jarvis.voice",
]

a = Analysis(
    [str(ROOT / "build" / "host_entry.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "ruff", "tkinter", "unittest"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="jarvis-backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,  # Electron hides the child window; stdout is the private IPC channel.
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="jarvis-backend",
)

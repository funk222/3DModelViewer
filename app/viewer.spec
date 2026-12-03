# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: 3D Model Viewer -> single-file Windows exe.
# Build on the GitHub Windows runner (see .github/workflows/build-windows-exe.yml):
#   cd app && pyinstaller --noconfirm --clean viewer.spec
# Output: dist/3DModelViewer.exe (one file, no console, double-click to run).
# Size is dominated by OpenCascade (OCP, STEP/IGES conversion) + pythonnet.
# UPX is OFF: compressing OCP DLLs risks breaking them; size is reported as-is.
from PyInstaller.utils.hooks import collect_all

datas = [("3d-viewer.html", ".")]
binaries = []
hiddenimports = ["clr", "pythonnet"]
for _pkg in ("webview", "clr_loader", "OCP", "build123d"):
    _tmp = collect_all(_pkg)
    datas += _tmp[0]
    binaries += _tmp[1]
    hiddenimports += _tmp[2]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    name="3DModelViewer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

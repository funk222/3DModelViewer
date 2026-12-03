# 3D Model Viewer — desktop exe wrapper

`main.py` opens `3d-viewer.html` full-window. The page handles STL / 3MF /
OBJ by itself; STEP / IGES files are sent to Python through the JS bridge,
converted with OpenCascade (`step_convert.py`, build123d) and injected back
into the page through `window.viewerAddMesh()`.

## Backends

- **Primary: pywebview** — Edge WebView2, built into Windows 11.
- **Fallback: PySide6 + Qt WebEngine** — used only if pywebview cannot be
  imported or started. The fallback is in `main.py` but is NOT bundled in
  the exe (keeping the download smaller); to build the fallback variant,
  add `PySide6` + `PySide6-WebEngine` to `requirements.txt` and add a
  `collect_all("PySide6")` line to `viewer.spec`.

## Build locally (Windows)

```
cd app
copy ..\3d-viewer.html .
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean viewer.spec
REM -> dist/3DModelViewer.exe
```

Cloud build: push to `main` — GitHub Actions (windows-latest) builds the
exe, see `.github/workflows/build-windows-exe.yml`.

## Notes

- The exe is large: OpenCascade (OCP) alone is ~150 MB, plus pythonnet
  and the viewer. That is the price of STEP/IGES support.
- `step_convert.py` is shared with the Linux test `test-step-convert.py`
  at the repo root (runs in the CAD venv with build123d installed).

"""3D Model Viewer — desktop exe wrapper.

Opens 3d-viewer.html full-window. Primary backend: pywebview (Edge
WebView2, built into Windows 11). Fallback: PySide6 + Qt WebEngine
(only used if pywebview cannot be imported/started; needs PySide6
installed — see README.md).

The page itself handles STL / 3MF / OBJ. STEP / IGES files picked in
the page are sent to Python through the JS bridge, converted with
OpenCascade (build123d, see step_convert.py) and injected back into
the page through window.viewerAddMesh().
"""
import base64
import os
import sys
import tempfile

from step_convert import convert_cad_to_stl_bytes


def _html_path():
    if hasattr(sys, "_MEIPASS"):
        p = os.path.join(sys._MEIPASS, "3d-viewer.html")
        if os.path.exists(p):
            return p
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "3d-viewer.html"),
                 os.path.join(here, "..", "3d-viewer.html")):
        if os.path.exists(cand):
            return os.path.abspath(cand)
    raise FileNotFoundError("3d-viewer.html not found")


def _convert_step(name, b64):
    """Shared by both backends: CAD bytes in, base64 STL out (dict)."""
    try:
        data = base64.b64decode(b64)
        ext = os.path.splitext(name)[1].lower()
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "in" + ext)
            with open(path, "wb") as f:
                f.write(data)
            stl = convert_cad_to_stl_bytes(path)
        out_name = os.path.splitext(name)[0] + ".stl"
        return {"ok": True, "name": out_name,
                "stl": base64.b64encode(stl).decode()}
    except Exception as e:  # noqa: BLE001 - report to the page, don't crash
        return {"ok": False, "error": str(e)[:300]}


def run_pywebview():
    import webview

    class Api:
        def convert_step(self, name, b64):
            return _convert_step(name, b64)

    window = webview.create_window(
        "3D 模型查看器", _html_path(), width=1200, height=850, js_api=Api()
    )
    webview.start()
    return True


def run_pyside6():
    from PySide6.QtCore import QObject, QUrl, Slot
    from PySide6.QtWebChannel import QWebChannel
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QApplication

    class StepBridge(QObject):
        @Slot(str, str, result=dict)
        def convert_step(self, name, b64):
            return _convert_step(name, b64)

    app = QApplication(sys.argv)
    view = QWebEngineView()
    channel = QWebChannel(view.page())
    channel.registerObject("stepBridge", StepBridge())
    view.page().setWebChannel(channel)
    view.setWindowTitle("3D 模型查看器")
    view.resize(1200, 850)
    view.load(QUrl.fromLocalFile(_html_path()))
    view.show()
    app.exec()
    return True


def _show_error(msg):
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror("3D 模型查看器", msg)
        root.destroy()
    except Exception:
        pass


def main():
    try:
        import webview  # noqa: F401
    except Exception:
        webview = None
    if webview is not None:
        try:
            run_pywebview()
            return 0
        except Exception as e:  # noqa: BLE001 - fall through to PySide6
            print("pywebview failed, falling back to PySide6:", e, file=sys.stderr)
    try:
        run_pyside6()
        return 0
    except Exception as e:  # noqa: BLE001 - last resort: tell the user
        print("PySide6 fallback failed:", e, file=sys.stderr)
        _show_error(
            "3D 模型查看器无法启动。\n"
            "请确认电脑已安装 Edge WebView2（Windows 11 自带），\n"
            "或安装 .NET Framework 4.7.2 以上版本后重试。\n\n"
            "错误：%s" % str(e)[:300])
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

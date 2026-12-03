# 3D Model Viewer

独立 3D 模型查看器：打开一个文件夹，里面的模型文件每个单独列出，
前面有勾选框，可以显示 / 隐藏。

## 浏览器版（免安装，任意电脑）

直接用浏览器打开 `3d-viewer.html`：点「选择文件夹」，或把文件/文件夹
拖到页面上。

- 支持 **STL**（二进制 + ASCII）、**3MF**（一个文件里的每个零件单独列出）、**OBJ**
- STEP / IGES 浏览器打不开，需要下面的桌面 exe 版。

## 桌面 exe 版（Windows）

`3DModelViewer.exe`（Actions 构建产物）：在浏览器版的基础上支持
**STEP / STP / IGES / IGS**——选文件夹时，STEP 文件由内置的 OpenCascade
自动转成 STL 再显示。双击即用，不用安装 Python。

## 源码结构

- `build_3d_viewer.py` — 生成 `3d-viewer.html`（Three.js 以 base64 内嵌，零联网）
- `stl-parser.js` / `3mf-parser.js` / `obj-parser.js` / `b64.js` — 解析器（node 可测）
- `test-parser.js` / `test-formats.js` / `test-hook.js` — node 测试（共 27 项）
- `test-step-convert.py` — STEP/IGES 转换测试（需 build123d 的 CAD 环境）
- `app/` — 桌面 exe 包装（pywebview + OpenCascade，PyInstaller 打包）
- `.github/workflows/build-windows-exe.yml` — Windows 构建流程

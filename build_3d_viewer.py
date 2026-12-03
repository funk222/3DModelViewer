"""Build 3d-viewer.html: standalone 3D model viewer (no server, no install).

Open the file in any browser, pick a folder (or drop files/folders on it),
and every STL / 3MF / OBJ file in it is listed as its own part with a
checkbox to show/hide it — same interaction as the enclosure viewer, but
for ANY models, not just the enclosure. STEP/IGES files are detected and
reported (they need the desktop exe, which converts them with OpenCascade).

Three.js is embedded as base64 data-URI import-map entries (no CDN, no
network). The three mesh parsers (stl/3mf/obj) are inlined from the files
next to this script, so the shipped code is exactly the code node-tested
here (test-parser.js, test-formats.js). The desktop exe injects converted
meshes through window.viewerAddMesh(name, base64Stl), and STEP/IGES files
are sent to the Python wrapper through window.pywebview.api.convert_step
when that bridge exists (browser-only use falls back to "unsupported").
"""
import base64
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PALETTE = ["#e67e00", "#6b8cae", "#2e7d32", "#c0392b", "#8e44ad",
           "#16a085", "#d35400", "#2c3e50", "#b7950b", "#7b241c"]


def _data_uri(fname):
    with open(os.path.join(HERE, fname), "rb") as f:
        return "data:text/javascript;base64," + base64.b64encode(f.read()).decode()


def _read(fname):
    with open(os.path.join(HERE, fname), "r", encoding="utf-8") as f:
        return f.read()


importmap = json.dumps({"imports": {
    "three": _data_uri("three.module.js"),
    "three/addons/controls/OrbitControls.js": _data_uri("OrbitControls.js"),
}}, separators=(",", ":"))

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>3D 模型查看器 — STL / 3MF / OBJ</title>
<style>
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body { margin: 0; font-family: "Optimistic AI VF", system-ui, sans-serif; background: #f4f2ee; color: #222; }
  /* 左右布局：左边 3D 视图，右边控制栏，中间分隔条可左右拖动。 */
  #wrap { display: flex; width: 100%; height: 100vh; }
  #viewPane { flex: 1 1 auto; min-width: 200px; position: relative; }
  #view { width: 100%; height: 100%; display: block; touch-action: none; background: #eef1f4; }
  #splitter { flex: 0 0 8px; cursor: col-resize; background: #d8d5d0; position: relative; touch-action: none; }
  #splitter::after { content: ""; position: absolute; left: 3px; top: 50%; transform: translateY(-50%); width: 2px; height: 40px; background: #999; border-radius: 1px; }
  #splitter:hover, #splitter.drag { background: #b9b5af; }
  #side { flex: 0 0 auto; width: 320px; overflow-y: auto; background: #f4f2ee; }
  #bar { display: flex; flex-wrap: wrap; gap: 6px; padding: 8px; align-items: center; }
  @media (max-width: 760px) {
    /* 窄屏（手机）回落到上下布局，分隔条隐藏。 */
    #wrap { flex-direction: column; height: auto; }
    #viewPane { flex: none; width: 100%; height: 55vh; }
    #splitter { display: none; }
    #side { flex: none; width: 100%; overflow-y: visible; }
  }
  button { border: 1px solid #999; background: #fff; color: #222; border-radius: 16px; padding: 7px 12px; font-size: 14px; cursor: pointer; }
  button.on { background: #222; color: #fff; border-color: #222; }
  button.primary { background: #222; color: #fff; border-color: #222; }
  #hint { padding: 0 10px 8px; font-size: 13px; color: #666; }
  #status { padding: 0 10px 8px; font-size: 13px; color: #222; }
  #status .err { color: #a00; }
  #parts { padding: 0 10px 10px; display: flex; flex-direction: column; gap: 2px; }
  #parts label { display: flex; align-items: center; gap: 6px; font-size: 14px; padding: 5px 6px; border-radius: 8px; }
  #parts label:hover { background: #e8e6e2; }
  #parts .dot { display: inline-block; width: 12px; height: 12px; border-radius: 50%; flex: none; }
  #parts .meta { color: #888; font-size: 12px; margin-left: auto; white-space: nowrap; }
  #parts .empty { color: #888; font-size: 13px; padding: 4px 6px; }
  #err { padding: 20px; color: #a00; display: none; }
</style>
<script type="importmap">
__IMPORTMAP__
</script>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
</head>
<body>
<div id="wrap">
  <div id="viewPane"><canvas id="view"></canvas></div>
  <div id="splitter" title="拖动调整左右宽度"></div>
  <div id="side">
  <div id="bar">
    <button id="btnFolder" class="primary">选择文件夹</button>
    <button id="btnFiles">选择文件</button>
    <button id="btnClear">清空</button>
    <button id="btnAll">全部显示</button>
    <button id="btnNone">全部隐藏</button>
    <button id="btnTransparent">透明模式</button>
    <button id="btnExplode">分解</button>
    <button id="btnRotate">自动旋转</button>
    <button id="btnReset">复位视角</button>
    <button id="btnFront">正面</button>
    <button id="btnOrtho" class="on">正交视图</button>
  </div>
  <div id="hint">支持 STL / 3MF / OBJ（一个 3MF 里的每个零件单独列出）。文件只在本地读进内存，不会上传到任何地方。点“选择文件夹”，整个文件夹里的模型都会列出来；也可以把文件或文件夹直接拖到页面上，不用点按钮。每个零件前面有勾选框，勾掉就隐藏。STEP / IGES 需要桌面 exe 版转换才能看。拖动中间的分隔条可以调整左右宽度；点“分解”会把所有零件都炸开。</div>
  <div id="status">还没有加载文件。</div>
  <div id="parts"><div class="empty">零件列表为空。</div></div>
  <div id="err">3D 库加载失败，请重新打开这个文件。</div>
  </div>
  <input type="file" id="folderInput" webkitdirectory multiple style="display:none">
  <input type="file" id="fileInput" multiple accept=".stl,.3mf,.obj,.step,.stp,.iges,.igs" style="display:none">
</div>
<script>
__PARSER_STL__
__PARSER_3MF__
__PARSER_OBJ__
__B64__
</script>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const PALETTE = __PALETTE__;
const CAD_ONLY = ["step", "stp", "iges", "igs", "sldprt", "f3d"];
const parts = [];   // { name, mesh, triangles, color, visible, explodeDir, explodeDist }
let colorIdx = 0;
let assemblyCenter = new THREE.Vector3(0, 0, 0);
let maxDim = 100;
const state = { transparent: false, exploded: false, rotate: false, ortho: true };

const canvas = document.getElementById('view');
const side = document.getElementById('side');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xeef1f4);
const perspCamera = new THREE.PerspectiveCamera(45, 2, 1, 100000);
let FRUSTUM = 178;
const orthoCamera = new THREE.OrthographicCamera(-FRUSTUM, FRUSTUM, FRUSTUM, -FRUSTUM, 1, 100000);
let camera = orthoCamera;
const HOME_DIR = new THREE.Vector3(1, 0.7, 1.3).normalize();
const controls = new OrbitControls(camera, canvas);
controls.target.copy(assemblyCenter);
controls.enableDamping = true;
controls.autoRotateSpeed = 1.2;

scene.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 1.1));
const dir = new THREE.DirectionalLight(0xffffff, 1.4);
dir.position.set(200, 300, 400);
scene.add(dir);
const dir2 = new THREE.DirectionalLight(0xffffff, 0.5);
dir2.position.set(-200, -100, -200);
scene.add(dir2);

function addPart(displayName, positions, triangles) {  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  const g2 = geo.toNonIndexed();
  g2.computeVertexNormals();
  const color = PALETTE[colorIdx++ % PALETTE.length];
  const mat = new THREE.MeshStandardMaterial({
    color, metalness: 0.15, roughness: 0.6,
    flatShading: true, side: THREE.DoubleSide,
  });
  const mesh = new THREE.Mesh(g2, mat);
  scene.add(mesh);
  g2.computeBoundingBox();
  const center = g2.boundingBox.getCenter(new THREE.Vector3());
  const part = { name: displayName, mesh, triangles, color, visible: true,
                 center, explodeDir: new THREE.Vector3(0, 0, 1), explodeDist: 0 };
  parts.push(part);
  rebuildPartsList();
  autoFit();
  updateStatus();
}

// Desktop-exe hook: inject a mesh from base64 STL bytes
// (base64 -> ArrayBuffer -> parseSTL -> addPart). The Python wrapper
// calls this with the STL converted from a STEP/IGES file.
window.viewerAddMesh = function (name, b64) {
  const r = parseSTL(b64ToArrayBuffer(b64));
  addPart(name, r.positions, r.triangles);
};

// STEP/IGES bridge: pywebview (primary) or Qt WebChannel (PySide6 fallback).
// In a plain browser neither exists and CAD files stay "unsupported".
let qtBridge = null;
if (typeof QWebChannel !== 'undefined' && window.qt && window.qt.webChannelTransport) {
  new QWebChannel(window.qt.webChannelTransport, channel => {
    qtBridge = channel.objects.stepBridge;
  });
}
async function convertStepViaBridge(name, b64) {
  if (window.pywebview && window.pywebview.api && window.pywebview.api.convert_step) {
    return await window.pywebview.api.convert_step(name, b64);
  }
  if (qtBridge && qtBridge.convert_step) {
    return await new Promise(resolve => qtBridge.convert_step(name, b64, resolve));
  }
  return null;
}

function rebuildPartsList() {
  const box = document.getElementById('parts');
  box.innerHTML = '';
  if (!parts.length) {
    box.innerHTML = '<div class="empty">零件列表为空。</div>';
    return;
  }
  parts.forEach((p, i) => {
    const label = document.createElement('label');
    const dot = document.createElement('span');
    dot.className = 'dot';
    dot.style.background = p.color;
    const chk = document.createElement('input');
    chk.type = 'checkbox';
    chk.checked = p.visible;
    chk.onchange = () => { p.visible = chk.checked; p.mesh.visible = chk.checked; updateStatus(); };
    const name = document.createElement('span');
    name.textContent = p.name;
    const meta = document.createElement('span');
    meta.className = 'meta';
    meta.textContent = p.triangles.toLocaleString() + ' 三角形';
    label.append(dot, chk, name, meta);
    box.appendChild(label);
  });
}

function updateStatus(errors, unsupported) {
  const total = parts.reduce((s, p) => s + p.triangles, 0);
  let html = parts.length
    ? `已加载 ${parts.length} 个零件，共 ${total.toLocaleString()} 个三角形。`
    : '还没有加载文件。';
  if (unsupported && unsupported.length) {
    html += `<br><span class="err">检测到 ${unsupported.length} 个 STEP/IGES 文件（${unsupported.slice(0, 3).join('、')}${unsupported.length > 3 ? ' 等' : ''}）：浏览器版打不开，请用桌面 exe 版转换查看。</span>`;
  }
  if (errors && errors.length) {
    html += '<br><span class="err">' + errors.map(e => e.replace(/</g, '&lt;')).join('<br>') + '</span>';
  }
  document.getElementById('status').innerHTML = html;
}

function autoFit() {
  if (!parts.length) return;
  const box = new THREE.Box3();
  for (const p of parts) box.union(p.mesh.geometry.boundingBox);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const md = Math.max(size.x, size.y, size.z) || 100;
  assemblyCenter.copy(center);
  maxDim = md;
  controls.target.copy(center);
  camera.position.copy(center).addScaledVector(HOME_DIR, md * 1.9);
  FRUSTUM = md * 0.75;
  resize();
  // 分解方向：先把中心互相靠近的零件聚成一簇（比如 10 寸和 7 寸的
  // 框架，中心只差 0.2 mm）。同一簇的零件如果按各自的偏离方向飞，
  // 偏离方向几乎平行、距离也几乎相等，会落到同一个地方，看起来
  // 根本没拆开（2026-12-03 实测：两个框架都飞到 (0,0,126)，
  // 中心距 0）。所以同一簇的每个零件取一个全局 Fibonacci 球面方向，
  // 各飞各的方向；落单的零件沿偏离中心的方向飞。
  const clusterR = md * 0.05;
  const clusters = [];
  for (const p of parts) {
    const c = clusters.find(c => p.center.distanceTo(c[0].center) < clusterR);
    if (c) c.push(p); else clusters.push([p]);
  }
  const clustered = clusters.filter(c => c.length > 1).flat();
  const nCl = clustered.length;
  const ga = Math.PI * (3 - Math.sqrt(5));
  clustered.forEach((p, j) => {
    const y = nCl === 1 ? 1 : 1 - (j / (nCl - 1)) * 2;
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    const th = ga * j;
    p.explodeDir = new THREE.Vector3(Math.cos(th) * r, y, Math.sin(th) * r).normalize();
    p.explodeDist = md * 0.5;
  });
  for (const p of parts) {
    if (clustered.includes(p)) continue;
    const d = p.center.clone().sub(center);
    const len = d.length();
    if (len < 1e-6) { p.explodeDir = new THREE.Vector3(0, 1, 0); p.explodeDist = md * 0.5; continue; }
    p.explodeDir = d.normalize();
    p.explodeDist = md * 0.3 + len * 0.5;
  }
  controls.update();
}

async function handleFileList(files) {
  const errors = [];
  const unsupported = [];
  for (const file of files) {
    const name = file.webkitRelativePath || file._display || file.name;
    const ext = name.split('.').pop().toLowerCase();
    try {
      if (ext === 'stl') {
        const r = parseSTL(await file.arrayBuffer());
        addPart(name, r.positions, r.triangles);
      } else if (ext === '3mf') {
        const objs = await parse3MF(await file.arrayBuffer());
        for (const o of objs) addPart(name + ' / ' + o.name, o.positions, o.triangles);
      } else if (ext === 'obj') {
        const r = parseOBJ(await file.text());
        addPart(name, r.positions, r.triangles);
      } else if (CAD_ONLY.includes(ext)) {
        if (window.pywebview && window.pywebview.api && window.pywebview.api.convert_step) {
          // Desktop exe: send the CAD file to Python (OpenCascade) and
          // inject the converted STL back through viewerAddMesh.
          const b64 = arrayBufferToBase64(await file.arrayBuffer());
          const res = await convertStepViaBridge(name, b64);
          if (res && res.ok) {
            window.viewerAddMesh(res.name || name, res.stl);
          } else {
            errors.push(name + '：转换失败：' + ((res && res.error) || '未知错误'));
          }
        } else {
          unsupported.push(name);
        }
      }
    } catch (e) {
      errors.push(name + '：' + e.message);
    }
  }
  updateStatus(errors, unsupported);
}

function walkEntry(entry, files) {
  return new Promise(resolve => {
    if (entry.isFile) {
      entry.file(f => { f._display = entry.fullPath.replace(/^\//, ''); files.push(f); resolve(); },
        () => resolve());
    } else if (entry.isDirectory) {
      const reader = entry.createReader();
      reader.readEntries(async entries => {
        for (const en of entries) await walkEntry(en, files);
        resolve();
      }, () => resolve());
    } else resolve();
  });
}

document.getElementById('btnFolder').onclick = () => document.getElementById('folderInput').click();
document.getElementById('btnFiles').onclick = () => document.getElementById('fileInput').click();
document.getElementById('folderInput').onchange = e => { handleFileList([...e.target.files]); e.target.value = ''; };
document.getElementById('fileInput').onchange = e => { handleFileList([...e.target.files]); e.target.value = ''; };
document.getElementById('btnClear').onclick = () => {
  for (const p of parts) { scene.remove(p.mesh); p.mesh.geometry.dispose(); p.mesh.material.dispose(); }
  parts.length = 0; colorIdx = 0;
  rebuildPartsList(); updateStatus();
};
document.getElementById('btnAll').onclick = () => { for (const p of parts) { p.visible = true; p.mesh.visible = true; } rebuildPartsList(); };
document.getElementById('btnNone').onclick = () => { for (const p of parts) { p.visible = false; p.mesh.visible = false; } rebuildPartsList(); };
document.getElementById('btnTransparent').onclick = e => {
  state.transparent = !state.transparent;
  e.currentTarget.classList.toggle('on', state.transparent);
  applyState();
};
document.getElementById('btnExplode').onclick = e => {
  state.exploded = !state.exploded;
  e.currentTarget.classList.toggle('on', state.exploded);
};
document.getElementById('btnRotate').onclick = e => {
  state.rotate = !state.rotate;
  e.currentTarget.classList.toggle('on', state.rotate);
  controls.autoRotate = state.rotate;
};
document.getElementById('btnReset').onclick = () => autoFit();
document.getElementById('btnFront').onclick = () => {
  camera.position.copy(controls.target).add(new THREE.Vector3(0, 0, maxDim * 1.9));
  controls.update();
};
document.getElementById('btnOrtho').onclick = e => setOrtho(state.ortho === false);
window.addEventListener('dragover', e => e.preventDefault());
window.addEventListener('drop', async e => {
  e.preventDefault();
  const files = [];
  const items = [...(e.dataTransfer.items || [])];
  for (const item of items) {
    const entry = item.webkitGetAsEntry && item.webkitGetAsEntry();
    if (entry) await walkEntry(entry, files);
    else if (item.getAsFile()) files.push(item.getAsFile());
  }
  if (!files.length) files.push(...e.dataTransfer.files);
  await handleFileList(files);
});

function setOrtho(on) {
  const old = camera;
  camera = on ? orthoCamera : perspCamera;
  camera.position.copy(old.position);
  camera.zoom = 1;
  camera.updateProjectionMatrix();
  controls.object = camera;
  controls.update();
  state.ortho = on;
  document.getElementById('btnOrtho').classList.toggle('on', on);
  applyState();
  resize();
}

function applyState() {
  for (const p of parts) {
    const m = p.mesh.material;
    m.transparent = !!state.transparent;
    m.opacity = state.transparent ? 0.3 : 1.0;
    m.depthWrite = !state.transparent;
    m.needsUpdate = true;
  }
}

function resize() {
  const pane = document.getElementById('viewPane');
  if (window.innerWidth <= 760) side.style.width = '';  // 窄屏回落上下布局时清掉拖出来的宽度
  const w = pane.clientWidth || canvas.clientWidth || 800;
  const h = pane.clientHeight || 520;
  renderer.setSize(w, h, false);
  const aspect = w / h;
  perspCamera.aspect = aspect;
  perspCamera.updateProjectionMatrix();
  orthoCamera.left = -FRUSTUM * aspect;
  orthoCamera.right = FRUSTUM * aspect;
  orthoCamera.top = FRUSTUM;
  orthoCamera.bottom = -FRUSTUM;
  orthoCamera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
if (window.ResizeObserver) new ResizeObserver(resize).observe(document.getElementById('viewPane'));
resize();

// 分隔条：拖动调整左右宽度（左侧视图 / 右侧控制栏），控制栏 240–560 px。
const splitter = document.getElementById('splitter');
let splitDragX = null, splitStartW = 0;
splitter.addEventListener('pointerdown', e => {
  splitDragX = e.clientX;
  splitStartW = side.getBoundingClientRect().width;
  splitter.classList.add('drag');
  splitter.setPointerCapture(e.pointerId);
});
splitter.addEventListener('pointermove', e => {
  if (splitDragX === null) return;
  const w = Math.min(560, Math.max(240, splitStartW + (splitDragX - e.clientX)));
  side.style.width = w + 'px';
  resize();
});
const endSplitDrag = () => { splitDragX = null; splitter.classList.remove('drag'); };
splitter.addEventListener('pointerup', endSplitDrag);
splitter.addEventListener('pointercancel', endSplitDrag);

function tick() {
  requestAnimationFrame(tick);
  for (const p of parts) {
    const target = state.exploded ? p.explodeDir.clone().multiplyScalar(p.explodeDist) : new THREE.Vector3(0, 0, 0);
    p.mesh.position.lerp(target, 0.12);
  }
  controls.update();
  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
}
tick();
</script>
</body>
</html>
"""

html = (html.replace("__IMPORTMAP__", importmap)
            .replace("__PARSER_STL__", _read("stl-parser.js"))
            .replace("__PARSER_3MF__", _read("3mf-parser.js"))
            .replace("__PARSER_OBJ__", _read("obj-parser.js"))
            .replace("__B64__", _read("b64.js"))
            .replace("__PALETTE__", json.dumps(PALETTE)))

out = os.path.join(HERE, "3d-viewer.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", out, len(html), "bytes")

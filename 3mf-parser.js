// 3mf-parser.js — minimal 3MF reader. No dependencies: hand-rolled ZIP
// central-directory parsing + DecompressionStream ('deflate-raw') + regex
// XML parsing of 3D/3dmodel.model. Works in browsers (Chrome/Edge/Firefox,
// Safari 16.4+) and node 18+.
// parse3MF(arrayBuffer) -> Promise<[{ name, positions, triangles }]> — one
// entry per <object> that carries a <mesh>.
async function parse3MF(buffer) {
  const bytes = new Uint8Array(buffer);
  if (bytes.length < 22) throw new Error("不是有效的 ZIP/3MF 文件");
  // Find End of Central Directory record ("PK\x05\x06") scanning backwards.
  let eocd = -1;
  const minEocd = Math.max(0, bytes.length - 65557);
  for (let i = bytes.length - 22; i >= minEocd; i--) {
    if (bytes[i] === 0x50 && bytes[i + 1] === 0x4b && bytes[i + 2] === 0x05 && bytes[i + 3] === 0x06) { eocd = i; break; }
  }
  if (eocd < 0) throw new Error("不是有效的 ZIP/3MF 文件");
  const dv = new DataView(buffer);
  const cdCount = dv.getUint16(eocd + 10, true);
  let cdOff = dv.getUint32(eocd + 16, true);
  const entries = [];
  for (let n = 0; n < cdCount; n++) {
    const method = dv.getUint16(cdOff + 10, true);
    const compSize = dv.getUint32(cdOff + 20, true);
    const nameLen = dv.getUint16(cdOff + 28, true);
    const extraLen = dv.getUint16(cdOff + 30, true);
    const commentLen = dv.getUint16(cdOff + 32, true);
    const localOff = dv.getUint32(cdOff + 42, true);
    const name = new TextDecoder().decode(bytes.subarray(cdOff + 46, cdOff + 46 + nameLen));
    entries.push({ name, method, compSize, localOff });
    cdOff += 46 + nameLen + extraLen + commentLen;
  }
  const model = entries.find(e => /3dmodel\.model$/i.test(e.name)) ||
                entries.find(e => /\.model$/i.test(e.name));
  if (!model) throw new Error("3MF 里没有找到 3dmodel.model");
  const xml = await readZipEntry(bytes, dv, model);
  return parseModelXml(xml);
}

async function readZipEntry(bytes, dv, entry) {
  const off = entry.localOff;
  const nameLen = dv.getUint16(off + 26, true);
  const extraLen = dv.getUint16(off + 28, true);
  const start = off + 30 + nameLen + extraLen;
  const comp = bytes.subarray(start, start + entry.compSize);
  if (entry.method === 0) return new TextDecoder().decode(comp);
  if (entry.method === 8) {
    const ds = new DecompressionStream("deflate-raw");
    const out = await new Response(new Blob([comp]).stream().pipeThrough(ds)).arrayBuffer();
    return new TextDecoder().decode(out);
  }
  throw new Error("不支持的 ZIP 压缩方式: " + entry.method);
}

function parseModelXml(xml) {
  const parts = [];
  const objRe = /<object\b([^>]*)>([\s\S]*?)<\/object>/g;
  let om;
  while ((om = objRe.exec(xml)) !== null) {
    const attrs = om[1];
    const body = om[2];
    const nameAttr = /name="([^"]*)"/.exec(attrs);
    const idAttr = /id="([^"]*)"/.exec(attrs);
    const name = nameAttr ? nameAttr[1] : ("object" + (idAttr ? idAttr[1] : ""));
    const meshM = /<mesh>([\s\S]*?)<\/mesh>/.exec(body);
    if (!meshM) continue;
    const mesh = meshM[1];
    const verts = [];
    const vRe = /<vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"/g;
    let vm;
    while ((vm = vRe.exec(mesh)) !== null) {
      verts.push(parseFloat(vm[1]), parseFloat(vm[2]), parseFloat(vm[3]));
    }
    const tris = [];
    const tRe = /<triangle\s+v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"/g;
    let tm;
    while ((tm = tRe.exec(mesh)) !== null) {
      const a = parseInt(tm[1], 10) * 3, b = parseInt(tm[2], 10) * 3, c = parseInt(tm[3], 10) * 3;
      tris.push(verts[a], verts[a + 1], verts[a + 2],
                verts[b], verts[b + 1], verts[b + 2],
                verts[c], verts[c + 1], verts[c + 2]);
    }
    if (tris.length) parts.push({ name, positions: new Float32Array(tris), triangles: tris.length / 9 });
  }
  if (!parts.length) throw new Error("3MF 里没有找到带 mesh 的 object");
  return parts;
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { parse3MF };
}

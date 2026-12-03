// obj-parser.js — minimal Wavefront OBJ reader (vertices + faces only).
// Faces may be triangles or quads/polygons (fan-triangulated); indices may
// use the v/vt/vn form and negative (relative) indices.
// parseOBJ(text) -> { positions: Float32Array, triangles: number }
function parseOBJ(text) {
  const verts = [];
  const pos = [];
  for (const line of text.split(/\r?\n/)) {
    if (line.startsWith("v ")) {
      const p = line.slice(2).trim().split(/\s+/);
      verts.push(parseFloat(p[0]), parseFloat(p[1]), parseFloat(p[2]));
    } else if (line.startsWith("f ")) {
      const idx = line.slice(2).trim().split(/\s+/).map(tok => {
        const v = parseInt(tok.split("/")[0], 10);
        return v > 0 ? v - 1 : verts.length / 3 + v;
      });
      for (let i = 1; i < idx.length - 1; i++) {
        for (const k of [idx[0], idx[i], idx[i + 1]]) {
          pos.push(verts[k * 3], verts[k * 3 + 1], verts[k * 3 + 2]);
        }
      }
    }
  }
  if (!pos.length) throw new Error("OBJ 里没有找到面");
  return { positions: new Float32Array(pos), triangles: pos.length / 9 };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { parseOBJ };
}

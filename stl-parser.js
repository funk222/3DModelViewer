// parseSTL: parse an STL file (binary or ASCII) into flat triangle positions.
// Input: ArrayBuffer. Returns { positions: Float32Array, triangles: number }.
// Same code runs in the browser viewer and in node tests (CommonJS export below).
function parseSTL(buffer) {
  if (!buffer || buffer.byteLength < 84) {
    throw new Error("文件太小，不是 STL");
  }
  const view = new DataView(buffer);
  const triCount = view.getUint32(80, true); // 80-byte header, then count at 80..83
  const isBinary = (84 + triCount * 50 === buffer.byteLength);
  if (isBinary) {
    const positions = new Float32Array(triCount * 9);
    let p = 0;
    for (let i = 0; i < triCount; i++) {
      const base = 84 + i * 50;
      // 12 bytes normal (skipped), then 3 vertices x 3 floats
      for (let v = 0; v < 3; v++) {
        const vb = base + 12 + v * 12;
        positions[p++] = view.getFloat32(vb, true);
        positions[p++] = view.getFloat32(vb + 4, true);
        positions[p++] = view.getFloat32(vb + 8, true);
      }
    }
    return { positions, triangles: triCount };
  }
  // ASCII: "solid ... / facet normal ... / vertex x y z (x3) / endfacet ..."
  const text = new TextDecoder("utf-8").decode(buffer);
  const re = /vertex\s+(-?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+(-?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+(-?\d*\.?\d+(?:[eE][+-]?\d+)?)/g;
  const nums = [];
  let m;
  while ((m = re.exec(text)) !== null) {
    nums.push(parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]));
  }
  if (nums.length === 0 || nums.length % 9 !== 0) {
    throw new Error("解析失败：既不是二进制 STL，也不是 ASCII STL");
  }
  return { positions: new Float32Array(nums), triangles: nums.length / 9 };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { parseSTL };
}

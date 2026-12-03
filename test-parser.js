const fs = require("fs");
const { parseSTL } = require("./stl-parser.js");

let pass = 0, fail = 0;
function check(name, cond, extra) {
  if (cond) { pass++; console.log("PASS", name, extra || ""); }
  else { fail++; console.log("FAIL", name, extra || ""); }
}

// 1. Real binary STL: the press strip (known: 540 faces from the viewer build)
const bin = fs.readFileSync("/home/hatch/workspace/goals/esp32-s3/files/enclosure-v3/press-strip-tip-10inch.stl");
const r1 = parseSTL(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
check("binary press-strip triangles == 540", r1.triangles === 540, "got " + r1.triangles);
check("binary positions length == 540*9", r1.positions.length === 540 * 9, "got " + r1.positions.length);
let finite = true;
for (let i = 0; i < r1.positions.length; i++) { if (!Number.isFinite(r1.positions[i])) { finite = false; break; } }
check("binary positions all finite", finite);
// bounding box sanity: the FLAT strip file is 30 x 6.26 x 1.5 (the -tip file is
// the same strip already rotated into its assembled position, so its AABB differs)
const flat = fs.readFileSync("/home/hatch/workspace/goals/esp32-s3/files/enclosure-v3/aht20-press-strip.stl");
const r1b = parseSTL(flat.buffer.slice(flat.byteOffset, flat.byteOffset + flat.byteLength));
check("flat strip triangles == 540", r1b.triangles === 540, "got " + r1b.triangles);
let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
for (let i = 0; i < r1b.positions.length; i += 3) {
  for (let a = 0; a < 3; a++) {
    mn[a] = Math.min(mn[a], r1b.positions[i + a]);
    mx[a] = Math.max(mx[a], r1b.positions[i + a]);
  }
}
const size = mx.map((v, i) => +(v - mn[i]).toFixed(2));
console.log("  flat strip bbox size:", size);
check("flat strip bbox ~ [30, 6.26, 4.5] in some order", size.slice().sort((a, b) => a - b).join(",") === "4.5,6.26,30", JSON.stringify(size));

// 2. Real binary STL: big housing (6388 faces per viewer build)
const big = fs.readFileSync("/home/hatch/workspace/goals/esp32-s3/files/enclosure-v3/enclosure-v3-housing-tip-10inch.stl");
const r2 = parseSTL(big.buffer.slice(big.byteOffset, big.byteOffset + big.byteLength));
check("binary housing triangles == 6388", r2.triangles === 6388, "got " + r2.triangles);

// 3. Synthetic ASCII STL: one triangle + one quad-as-2-triangles
const ascii = `solid test
  facet normal 0 0 1
    outer loop
      vertex 0 0 0
      vertex 10 0 0
      vertex 0 10 0
    endloop
  endfacet
  facet normal 0 0 1
    outer loop
      vertex 1e1 0 0
      vertex 2.5 0 0
      vertex 0 -3.25 0
    endloop
  endfacet
endsolid test
`;
const r3 = parseSTL(new TextEncoder().encode(ascii).buffer);
check("ascii triangles == 2", r3.triangles === 2, "got " + r3.triangles);
check("ascii first vertex == (0,0,0)", r3.positions[0] === 0 && r3.positions[1] === 0 && r3.positions[2] === 0);
check("ascii sci-notation vertex == 10", r3.positions[9] === 10, "got " + r3.positions[9]);

// 4. Garbage must throw, not silently produce a mesh
let threw = false;
try { parseSTL(new TextEncoder().encode("hello world, not an stl").buffer); } catch (e) { threw = true; }
check("garbage throws", threw);

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);

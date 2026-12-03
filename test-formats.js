const fs = require("fs");
const { parse3MF } = require("./3mf-parser.js");
const { parseOBJ } = require("./obj-parser.js");

(async () => {
  let pass = 0, fail = 0;
  const check = (n, c, e) => {
    if (c) { pass++; console.log("PASS", n, e || ""); }
    else { fail++; console.log("FAIL", n, e || ""); }
  };

  const buf3mf = fs.readFileSync("./testdata/test.3mf");
  const parts = await parse3MF(buf3mf.buffer.slice(buf3mf.byteOffset, buf3mf.byteOffset + buf3mf.byteLength));
  check("3mf parts == 2", parts.length === 2, "got " + parts.length);
  check("3mf Box == 12 tris", parts[0].triangles === 12 && parts[0].name === "Box", parts[0].name + " " + parts[0].triangles);
  check("3mf Pyramid == 6 tris", parts[1].triangles === 6 && parts[1].name === "Pyramid", parts[1].name + " " + parts[1].triangles);
  check("3mf Box first vertex 0,0,0", parts[0].positions[0] === 0 && parts[0].positions[1] === 0 && parts[0].positions[2] === 0);
  check("3mf Box max coord 10", Math.max(...parts[0].positions) === 10);

  const obj = parseOBJ(fs.readFileSync("./testdata/test.obj", "utf-8"));
  check("obj triangles == 12", obj.triangles === 12, "got " + obj.triangles);
  check("obj bbox max 10", Math.max(...obj.positions) === 10);

  let threw = false;
  try { await parse3MF(new TextEncoder().encode("not a zip").buffer); } catch (e) { threw = true; }
  check("3mf garbage throws", threw);

  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();

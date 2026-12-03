// Test the desktop-exe hook in the built 3d-viewer.html:
//  - the HTML must contain window.viewerAddMesh + the pywebview bridge call
//  - the hook's data path (base64 -> ArrayBuffer -> parseSTL) must reproduce
//    the known triangle counts, using the exact b64.js shipped in the viewer.
const fs = require("fs");
const { parseSTL } = require("./stl-parser.js");
const { b64ToArrayBuffer, arrayBufferToBase64 } = require("./b64.js");

let pass = 0, fail = 0;
const check = (n, c, e) => {
  if (c) { pass++; console.log("PASS", n, e || ""); }
  else { fail++; console.log("FAIL", n, e || ""); }
};

const html = fs.readFileSync("./3d-viewer.html", "utf-8");
check("html contains window.viewerAddMesh", html.includes("window.viewerAddMesh = function"));
check("hook decodes base64 then parseSTL then addPart",
  html.includes("parseSTL(b64ToArrayBuffer(b64))") && html.includes("addPart(name, r.positions, r.triangles)"));
check("html contains pywebview convert_step bridge call",
  html.includes("window.pywebview.api.convert_step"));
check("html contains QWebChannel fallback bridge",
  html.includes("convertStepViaBridge") && html.includes("qrc:///qtwebchannel/qwebchannel.js") && html.includes("channel.objects.stepBridge"));
check("html contains b64 helpers", html.includes("function b64ToArrayBuffer") && html.includes("function arrayBufferToBase64"));
check("html has no unreplaced placeholders",
  !html.includes("__PARSER_") && !html.includes("__B64__") && !html.includes("__IMPORTMAP__") && !html.includes("__PALETTE__"));

// Simulate exactly what viewerAddMesh does, on a real binary STL.
const bin = fs.readFileSync("/home/hatch/workspace/goals/esp32-s3/files/enclosure-v3/press-strip-tip-10inch.stl");
const ab = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength);
const b64 = arrayBufferToBase64(ab);
const r = parseSTL(b64ToArrayBuffer(b64));
check("hook round-trip press-strip == 540 tris", r.triangles === 540, "got " + r.triangles);
check("hook round-trip positions match original",
  r.positions[0] === parseSTL(ab).positions[0] && r.positions.length === 540 * 9);

// ASCII STL round-trip through the same path.
const ascii = "solid t\n facet normal 0 0 1\n  outer loop\n   vertex 0 0 0\n   vertex 5 0 0\n   vertex 0 5 0\n  endloop\n endfacet\nendsolid t\n";
const r2 = parseSTL(b64ToArrayBuffer(arrayBufferToBase64(new TextEncoder().encode(ascii).buffer)));
check("hook round-trip ascii == 1 tri", r2.triangles === 1, "got " + r2.triangles);

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);

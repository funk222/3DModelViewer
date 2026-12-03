const fs = require("fs");
const { parseSTL } = require("./stl-parser.js");
let pass = 0, fail = 0;
function check(name, cond, extra) {
  if (cond) { pass++; console.log("PASS", name, extra || ""); }
  else { fail++; console.log("FAIL", name, extra || ""); }
}
// Regression test for 2026-12-03: two screenmounts (10" + 7") share almost
// the same centre (Z 32.8 vs 33.0) and used to fly to the exact same spot
// (both (0,0,126), centre distance 0) because the old concentric threshold
// (1% of maxDim) missed them and their offset directions were parallel.
// The fix clusters parts by centre proximity and gives each clustered part
// a distinct Fibonacci-sphere direction.
const files = ["enclosure-v3-powermodule.stl","enclosure-v3-housing-10inch.stl","enclosure-v3-housing-7inch.stl","enclosure-v3-screenmount-10inch.stl","enclosure-v3-screenmount-7inch.stl"];
const base = "/home/hatch/workspace/goals/esp32-s3/files/enclosure-v3/";
const parts = files.map(f => {
  const bin = fs.readFileSync(base + f);
  const r = parseSTL(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
  const mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
  for (let i=0;i<r.positions.length;i+=3) for (let a=0;a<3;a++){mn[a]=Math.min(mn[a],r.positions[i+a]);mx[a]=Math.max(mx[a],r.positions[i+a]);}
  return { name: f.replace("enclosure-v3-","").replace(".stl",""),
    center: mn.map((v,i)=>(v+mx[i])/2), size: mn.map((v,i)=>mx[i]-v), mn, mx };
});
const mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
parts.forEach(p=>{for(let a=0;a<3;a++){mn[a]=Math.min(mn[a],p.mn[a]);mx[a]=Math.max(mx[a],p.mx[a]);}});
const ac = mn.map((v,i)=>(v+mx[i])/2);
const md = Math.max(...mn.map((v,i)=>mx[i]-v));
const clusterR = md * 0.05;
const clusters = [];
for (const p of parts) {
  const c = clusters.find(c => Math.hypot(...p.center.map((v,i)=>v-c[0].center[i])) < clusterR);
  if (c) c.push(p); else clusters.push([p]);
}
const clustered = clusters.filter(c => c.length > 1).flat();
const nCl = clustered.length, ga = Math.PI * (3 - Math.sqrt(5));
clustered.forEach((p, j) => {
  const y = nCl === 1 ? 1 : 1 - (j / (nCl - 1)) * 2;
  const r = Math.sqrt(Math.max(0, 1 - y * y));
  const th = ga * j;
  p.dir = [Math.cos(th)*r, y, Math.sin(th)*r];
  const l = Math.hypot(...p.dir); p.dir = p.dir.map(v => v/l);
  p.dist = md * 0.5;
});
for (const p of parts) {
  if (clustered.includes(p)) continue;
  const off = p.center.map((v,i)=>v-ac[i]);
  const len = Math.hypot(...off);
  if (len < 1e-6) { p.dir=[0,1,0]; p.dist=md*0.5; continue; }
  p.dir = off.map(v=>v/len); p.dist = md*0.3 + len*0.5;
}
parts.forEach(p => { p.final = p.center.map((v,i)=>v+p.dir[i]*p.dist); });
const byName = Object.fromEntries(parts.map(p => [p.name, p]));
const d = (a,b) => Math.hypot(...a.final.map((v,k)=>v-b.final[k]));
check("screenmounts in same cluster", clusters.some(c => c.includes(byName["screenmount-10inch"]) && c.includes(byName["screenmount-7inch"])));
check("screenmount centre distance > 100", d(byName["screenmount-10inch"], byName["screenmount-7inch"]) > 100, "got " + d(byName["screenmount-10inch"], byName["screenmount-7inch"]).toFixed(0));
check("all pairs centre distance > 100", parts.every((a,i) => parts.every((b,j) => i >= j || d(a,b) > 100)));
check("all explode dirs distinct", new Set(parts.map(p => p.dir.map(v=>v.toFixed(3)).join(","))).size === parts.length);
console.log(pass + " passed, " + fail + " failed");
process.exit(fail ? 1 : 0);

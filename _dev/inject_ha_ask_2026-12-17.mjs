import fs from "node:fs";
const SRC = "assets/app-e5dedd43.js";
const block = fs.readFileSync("_dev/ha_ask_block_2026-12-17.txt", "utf8").trimEnd();
const s = fs.readFileSync(SRC, "utf8");
const A1 = "function Lw({onExit:a}){";
const A2 = "(0,e.jsx)(Lw,{onExit:()=>x(!1)})";
const A3 = 'children:"Back"})]}),(0,e.jsx)("p",{className:"cf-note",children:"Screened abstracts';
for (const a of [A1, A2, A3]) if (s.split(a).length - 1 !== 1) throw new Error("anchor not unique: " + a);
const p1 = s.indexOf(A1);
const out =
  s.slice(0, p1) + block + "\n" + s.slice(p1)
    .replace(A1, "function Lw({onExit:a,owner:ow}){")
    .replace(A2, "(0,e.jsx)(Lw,{onExit:()=>x(!1),owner:he})")
    .replace(A3, 'children:"Back"})]}),ow?(0,e.jsx)(HaGuard,{children:(0,e.jsx)(HaAskBox,{})}):null,(0,e.jsx)("p",{className:"cf-note",children:"Screened abstracts');
// invariants: strip every inserted string and the original must come back byte-identical
const mount = ",ow?(0,e.jsx)(HaGuard,{children:(0,e.jsx)(HaAskBox,{})}):null";
const back = out.replace(block + "\n", "").replace(",owner:ow", "").replace(",owner:he", "").replace(mount, "");
if (back !== s) { let i = 0; while (i < back.length && back[i] === s[i]) i++; throw new Error("round-trip mismatch at " + i + ": " + JSON.stringify(back.slice(i - 40, i + 40))); }
const delta = out.length - s.length;
const expected = block.length + 1 + (",owner:ow".length) + (",owner:he".length) + (",ow?(0,e.jsx)(HaGuard,{children:(0,e.jsx)(HaAskBox,{})}):null".length);
if (delta !== expected) throw new Error("byte delta " + delta + " != expected " + expected);
const dest = process.argv[2] || "/tmp/app-ha-ask.js";
fs.writeFileSync(dest, out);
console.log(JSON.stringify({ dest, src_bytes: s.length, out_bytes: out.length, delta, expected }));

#!/usr/bin/env node
// Rec tombstone patch for the tabank chunk.
//
// The chunk is rebuilt at publishes, so this patch is carried by a gate:
// the publish must run `--verify` against the file it is about to serve (or
// against the served URL) and must fail if the hook is not there. Without the
// hook nothing errors; deletions silently go back to being resurrected.
//
//   node patch_rec_tombstone.mjs --in app-XXXX.js --out app-XXXX.js
//   node patch_rec_tombstone.mjs --verify app-XXXX.js
//   node patch_rec_tombstone.mjs --verify https://host/assets/app-XXXX.js
//
// Exit 0 = patched / verified. Exit 1 = anchor missing, anchor ambiguous,
// double-applied, output fails `node --check`, or the hook is absent.

import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';

// --- the three regions ------------------------------------------------------
// 1. Og(): the rec union. Insert the tombstone union before it and the
//    tombstone pass after it. c = local profile, r = remote profile.
const A1 = 'let h={...c.recs};for(let[y,g]of Object.entries(r.recs||{}))(!h[y]||(g.t||0)>(h[y].t||0))&&(h[y]=g);';
const R1 = 'let h={...c.recs},q={...r.recTomb||{}};try{window.__haRecTombMerge=2}catch{}'
         + 'for(let[y,g]of Object.entries(c.recTomb||{}))q[y]=Math.max(q[y]||0,g);'
         + 'for(let[y,g]of Object.entries(r.recs||{}))(!h[y]||(g.t||0)>(h[y].t||0))&&(h[y]=g);'
         + 'for(let[y,g]of Object.entries(q))h[y]&&(h[y].t||0)<=g&&delete h[y];';

// 2. Og(): the explicit field list. Without this, {...r,...c} lets the local
//    map win wholesale and the other device's tombstones are dropped.
const A2 = 'tabs:f,tabTomb:d}}return o}';
const R2 = 'tabs:f,tabTomb:d,recTomb:q}}return o}';

// 3. The single mutator `g`. Snapshot rec keys, run the mutation, tombstone
//    every key that disappeared, then prune (180 day floor, 500 -> 400 cap).
const A3 = 'let L={...w,recs:{...w.recs},tabs:w.tabs?{...w.tabs}:void 0,tabTomb:w.tabTomb?{...w.tabTomb}:void 0};u(L);';
const R3 = 'let L={...w,recs:{...w.recs},tabs:w.tabs?{...w.tabs}:void 0,tabTomb:w.tabTomb?{...w.tabTomb}:void 0,'
         + 'recTomb:{...w.recTomb||{}}},__tk=Object.keys(w.recs||{});u(L);'
         + '(function(){let T=L.recTomb,now=Date.now(),cut=now-15552e6,i,k;'
         + 'for(i=0;i<__tk.length;i++){let q=__tk[i];q in L.recs||(T[q]=now)}'
         + 'for(i=0,k=Object.keys(T);i<k.length;i++)T[k[i]]<cut&&delete T[k[i]];'
         + 'if((k=Object.keys(T)).length>500){k.sort((a,b)=>T[a]-T[b]);for(i=0;i<k.length-400;i++)delete T[k[i]]}'
         + 'try{window.__haRecTombWrite=2}catch{}})();';

const EDITS = [[A1, R1], [A2, R2], [A3, R3]];

// markers that must be present in a patched file
const MUST = [
  'recTomb:{...w.recTomb||{}}',
  'Math.max(q[y]||0,g)',
  'recTomb:q}}return o}',
  'window.__haRecTombMerge=2',
  'window.__haRecTombWrite=2',
];
// strings that must be GONE, so a double application cannot pass
const GONE = [
  'tabs:f,tabTomb:d}}return o}',
  'tabTomb:w.tabTomb?{...w.tabTomb}:void 0};u(L);',
];

const count = (s, n) => s.split(n).length - 1;
const sha = (s) => createHash('sha256').update(s).digest('hex');

function verifyText(src, label) {
  const problems = [];
  for (const m of MUST) if (!src.includes(m)) problems.push('missing hook: ' + m.slice(0, 48));
  for (const g of GONE) if (src.includes(g)) problems.push('unpatched anchor still present: ' + g.slice(0, 48));
  if (problems.length) {
    console.error('VERIFY FAILED for ' + label);
    for (const p of problems) console.error('  - ' + p);
    console.error('  The publish must not ship this file: deletions would be resurrected silently.');
    return false;
  }
  console.log('VERIFY OK ' + label + ' (' + src.length + ' chars, sha256 ' + sha(src) + ')');
  return true;
}

async function readTarget(target) {
  if (/^https?:\/\//.test(target)) {
    const r = await fetch(target, { cache: 'no-store' });
    if (!r.ok) throw new Error('fetch ' + target + ' -> HTTP ' + r.status);
    return await r.text();
  }
  return readFileSync(target, 'utf8');
}

const argv = process.argv.slice(2);
const flag = (n) => { const i = argv.indexOf(n); return i < 0 ? null : argv[i + 1]; };

if (argv.includes('--verify')) {
  const target = flag('--verify');
  if (!target) { console.error('--verify needs a path or URL'); process.exit(1); }
  let src;
  try { src = await readTarget(target); }
  catch (e) { console.error('VERIFY FAILED: could not read ' + target + ': ' + e.message); process.exit(1); }
  process.exit(verifyText(src, target) ? 0 : 1);
}

const inPath = flag('--in'), outPath = flag('--out');
if (!inPath || !outPath) {
  console.error('usage: --in <chunk.js> --out <chunk.js>  |  --verify <path|url>');
  process.exit(1);
}

let src = readFileSync(inPath, 'utf8');
const before = src.length;
console.log('input  ' + inPath + '  ' + before + ' chars  sha256 ' + sha(src));

// every anchor must appear exactly once, or we refuse to touch the file
let refused = false;
for (const [a] of EDITS) {
  const n = count(src, a);
  if (n !== 1) {
    console.error('ANCHOR ' + (n === 0 ? 'MISSING' : 'AMBIGUOUS (' + n + ' hits)') + ': ' + a.slice(0, 70));
    refused = true;
  }
}
if (refused) {
  console.error('Refusing to patch ' + inPath + '. The chunk moved: re-derive the anchors from this build.');
  process.exit(1);
}

// the snapshot name must not collide with anything the minifier already uses
if (count(src, '__tk') !== 0 || count(src, 'recTomb') !== 0) {
  console.error('NAME COLLISION: the build already uses __tk or recTomb');
  process.exit(1);
}

for (const [a, r] of EDITS) src = src.replace(a, r);
if (count(src, '__tk') !== 3) {
  console.error('APPLY FAILED: __tk appears ' + count(src, '__tk') + ' times, expected 3');
  process.exit(1);
}

writeFileSync(outPath, src);
console.log('output ' + outPath + '  ' + src.length + ' chars (' + (src.length - before) + ')  sha256 ' + sha(src));

try { execFileSync(process.execPath, ['--check', outPath], { stdio: 'pipe' }); console.log('node --check OK'); }
catch (e) {
  console.error('node --check FAILED: ' + String(e.stderr || e.message));
  process.exit(1);
}

process.exit(verifyText(src, outPath) ? 0 : 1);

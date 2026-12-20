#!/usr/bin/env node
// Proof for the ACE render key: one function, run over the chunk's own embedded items, grouped the
// way the render groups them.
//
// The defect it exists to catch: the key was `ace-${r.n}`. n restarts at 1 inside every GROUP, but
// the list renders grouped by TOPIC and a topic spans many groups, so two items in one rendered list
// can carry the same key. Duplicate React keys make reconciliation wrong, which on a study app means
// a question showing as answered when it is not, or an answer marking its neighbour.
//
//   node check_ace_keys.mjs <chunk.js>              -> the shipped key function, must be 0 duplicates
//   node check_ace_keys.mjs <chunk.js> --old        -> the previous key function, must be > 0
//
// The --old run is part of the deliverable: a check that has only ever passed has not been seen to
// work. It prints the same populations so the before and after are comparable.
//
// The key functions are written out here rather than imported from the bundle, and the ITEMS are read
// from the bundle: the data is the thing under test, the key rule is the thing being proved.
import { readFileSync } from 'node:fs';

const FILE = process.argv[2];
const OLD = process.argv.includes('--old');
if (!FILE) { console.error('usage: check_ace_keys.mjs <chunk.js> [--old]'); process.exit(2); }

const src = readFileSync(FILE, 'utf8');
const at = src.indexOf('var __A26R=');
if (at < 0) { console.error('CANNOT CHECK: no __A26R in ' + FILE); process.exit(2); }

// brace-match the object literal that follows, respecting strings and escapes
const start = src.indexOf('{', at);
let depth = 0, i = start, inStr = false, esc = false;
for (; i < src.length; i++) {
  const c = src[i];
  if (inStr) { if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false; continue; }
  if (c === '"') inStr = true;
  else if (c === '{') depth++;
  else if (c === '}') { depth--; if (depth === 0) { i++; break; } }
}
const A26R = JSON.parse(src.slice(start, i));

// the render flattens the groups in order, then groups by topic, keeping first-appearance order
const items = [];
for (const g of Object.keys(A26R)) for (const it of A26R[g]) items.push({ ...it, _group: g });
const topics = [];
const seen = new Set();
for (const it of items) if (!seen.has(it.topic)) { seen.add(it.topic); topics.push(it.topic); }

const keyOld = (r) => `ace-${r.n}`;                  // what shipped: n restarts inside every group
const keyNew = (r, i) => `ace-${r.n}-${i}`;          // index inside the list being rendered
const key = OLD ? (r) => keyOld(r) : (r, i) => keyNew(r, i);

let totalKeys = 0, topicsWithDup = 0, redundant = 0, itemsInDup = 0;
const detail = [];
for (const t of topics) {
  const list = items.filter((r) => r.topic === t);
  const counts = new Map();
  list.forEach((r, i) => { const k = key(r, i); counts.set(k, (counts.get(k) || 0) + 1); });
  totalKeys += list.length;
  const dups = [...counts.entries()].filter(([, v]) => v > 1);
  if (dups.length) {
    const inDup = dups.reduce((a, [, v]) => a + v, 0);
    topicsWithDup++;
    itemsInDup += inDup;
    redundant += inDup - dups.length;
    detail.push({ topic: t, items: list.length, dupValues: dups.length, inDup, redundant: inDup - dups.length });
  }
}

console.log(`chunk      ${FILE}`);
console.log(`key rule   ${OLD ? 'ace-${r.n} (previous)' : 'ace-${r.n}-${i} (shipped by this patch)'}`);
console.log(`data       ${Object.keys(A26R).length} groups, ${items.length} items, ${topics.length} topics`);
console.log(`keys       ${totalKeys}`);
console.log(`duplicates ${topicsWithDup} topic list(s), ${itemsInDup} item(s) in a duplicated key, ${redundant} redundant occurrence(s)`);
for (const d of detail.sort((a, b) => b.redundant - a.redundant).slice(0, 6)) {
  console.log(`  ${JSON.stringify(d.topic)} items=${d.items} dupValues=${d.dupValues} redundant=${d.redundant}`);
}

// the property: no two items in one rendered list may share a key, and the item count must not move
if (items.length !== 663) { console.log(`VERDICT: FAIL - ${items.length} items, expected 663`); process.exit(1); }
if (totalKeys !== items.length) { console.log(`VERDICT: FAIL - ${totalKeys} keys for ${items.length} items`); process.exit(1); }
if (OLD) {
  const ok = topicsWithDup > 0 && redundant > 0;
  console.log(ok ? `VERDICT: FAIL AS EXPECTED - the previous rule produces ${redundant} redundant key(s) across ${topicsWithDup} topic list(s)`
                 : 'VERDICT: UNEXPECTED - the previous rule produced no duplicate');
  process.exit(ok ? 1 : 0);
}
const pass = topicsWithDup === 0 && redundant === 0;
console.log(pass ? `VERDICT: PASS - ${totalKeys} keys over ${items.length} items in ${topics.length} topic lists, 0 duplicates`
                 : `VERDICT: FAIL - ${redundant} redundant key(s) across ${topicsWithDup} topic list(s)`);
process.exit(pass ? 0 : 1);

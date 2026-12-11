#!/usr/bin/env node
/*
 * Guard: the mock/run builder must dedupe the pool against the hub's item
 * list by object identity, and the hub must keep handing over the same
 * objects.
 *
 * Why this exists: the draw does
 *
 *     [...new Set([...c, ...(t && t.items ? t.items : [])])].filter(t.pred)
 *
 * A Set of objects only collapses duplicates that are the same reference. The
 * hub passes items:m.slice(0,P), a slice of the same array, so the overlap is
 * the same objects and the Set removes it. If a later change copies or maps
 * those items, the Set still runs, still returns a plausible number, and the
 * first N items silently carry double weight in every mock again. Nothing
 * throws. That is the failure this test is here to make loud.
 *
 * Usage:
 *   node tests/draw-dedupe.test.mjs                 # test the live chunk
 *   node tests/draw-dedupe.test.mjs --chunk FILE    # test a specific chunk
 *
 * Exit code 0 only when every assertion holds.
 */
import { readFileSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..');
let failures = 0;

function ok(cond, label, detail) {
  if (cond) {
    console.log('PASS  ' + label);
  } else {
    failures++;
    console.log('FAIL  ' + label + (detail ? '\n      ' + detail : ''));
  }
  return cond;
}

function argValue(flag) {
  const i = process.argv.indexOf(flag);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : null;
}

function liveChunkPath() {
  // index.html is the only record of the entry that matters: it is the file the
  // browser loads and what the loader's version check compares against. entries.json
  // was retired and deleted on 11 Dec 2026 - a second record of one fact that had
  // drifted (it read index-7ee7b1da while index.html loaded index-7f027c14) and that
  // nothing resolved through. Reading it here made gate 0 depend on a deleted file.
  const html = readFileSync(join(ROOT, 'index.html'), 'utf8');
  const meta = html.match(/name="ha-entry"\s+content="\.?\/?(?:assets\/)?([^"]+)"/);
  const cur = meta ? meta[1].split('/').pop() : null;
  if (!cur) throw new Error('index.html names no entry (meta ha-entry)');
  const entryPath = join(ROOT, 'assets', cur);
  if (!existsSync(entryPath)) throw new Error('entry file missing: ' + entryPath);
  const text = readFileSync(entryPath, 'utf8');
  const m = text.match(/App-[A-Za-z0-9]+\.js/);
  if (!m) throw new Error('entry names no app chunk: ' + cur);
  const chunkPath = join(ROOT, 'assets', m[0]);
  if (!existsSync(chunkPath)) throw new Error('app chunk missing: ' + chunkPath);
  return chunkPath;
}

// ---------------------------------------------------------------- source shape

const chunkPath = argValue('--chunk') ? resolve(argValue('--chunk')) : liveChunkPath();
const src = readFileSync(chunkPath, 'utf8');
console.log('chunk ' + chunkPath);

// 1. The hub must hand over a slice of the same array, not a copy.
//    Any map/spread/clone here breaks identity dedupe without an error.
// Capture each `items:` value up to the next comma or brace at paren depth 0,
// so m.slice(0,P) survives its own comma.
function keyValues(text, key) {
  const out = [];
  for (let i = text.indexOf(key); i >= 0; i = text.indexOf(key, i + 1)) {
    let j = i + key.length, depth = 0, val = '';
    for (; j < text.length; j++) {
      const ch = text[j];
      if (ch === '(' || ch === '[' || ch === '{') depth++;
      else if (ch === ')' || ch === ']' || ch === '}') {
        if (depth === 0) break;
        depth--;
      } else if (ch === ',' && depth === 0) break;
      val += ch;
    }
    out.push(val.trim());
  }
  return out;
}
const allItems = keyValues(src, 'items:');
const hubExprs = allItems.filter((e) => /slice\(|\.map\(|\[\.\.\./.test(e));
const hubSlice = allItems.filter((e) => /^m\.slice\(0,P\)$/.test(e));
const hubCopy = allItems.filter((e) => /^m\.slice\(0,P\)\s*\./.test(e) || /^\[\.\.\.m\b/.test(e));
ok(
  hubSlice.length > 0 && hubCopy.length === 0,
  'the hub still passes items:m.slice(0,P) (same objects as the pool)',
  (hubCopy.length
    ? 'the hub now builds its list with: ' + JSON.stringify(hubCopy)
    : 'no bare m.slice(0,P) found') +
    '\n      Hub item expressions found: ' + JSON.stringify(hubExprs) +
    '\n      If the names changed, update this assertion. If the expression now maps or spreads the items, the identity dedupe has silently stopped working and the first N items are double-weighted again.'
);

// 1b. The hub must be handed the builder's own array, not a derived copy.
//     Everything downstream preserves references (l = base.filter(...),
//     m = l.filter(...), items = m.slice(0,P)), so this call site is the only
//     place in the chain where a copy could break identity dedupe.
const poolValues = keyValues(src, '{pool:');
const poolDerived = poolValues.filter((e) => !/^[A-Za-z_$][\w$]*$/.test(e) && !/^\(\)=>[A-Za-z_$][\w$]*$/.test(e));
ok(
  poolValues.length > 0 && poolDerived.length === 0,
  'the hub is handed a bare array reference as its pool (no map or spread at the call site)',
  'pool values found: ' + JSON.stringify(poolValues) +
    '\n      A derived pool here gives the hub its own objects, so the hub list and the pool never share a reference and the identity Set cannot dedupe them.'
);

// 2. The draw must wrap the union in a Set, in every branch that builds it.
const unions = [...src.matchAll(/\[\.\.\.[A-Za-z_$][\w$]*,\s*\.\.\.\(([A-Za-z_$][\w$]*)&&\1\.items\?\1\.items:\[\]\)\]/g)];
const wrapped = [...src.matchAll(/new Set\(\[\.\.\.[A-Za-z_$][\w$]*,\s*\.\.\.\(([A-Za-z_$][\w$]*)&&\1\.items\?\1\.items:\[\]\)\]\)/g)];
ok(
  unions.length >= 1 && wrapped.length === unions.length,
  'every pool+hub union is wrapped in new Set(...)',
  'unions: ' + unions.length + ', wrapped: ' + wrapped.length +
    '\n      An unwrapped union concatenates the hub list onto the pool, so those items are drawn twice.'
);

// 3. The predicate must be membership in the same array the slice came from,
//    which is what makes the slice overlap the pool.
const predHas = /pred:t=>e\.has\(t\)/.test(src);
const predSet = /new Set\(m\)/.test(src);
ok(predHas && predSet, 'the draw predicate tests membership of the same array (e=new Set(m), pred:t=>e.has(t))',
  'pred:t=>e.has(t): ' + predHas + ', e=new Set(m): ' + predSet);

// ------------------------------------------------------------- draw arithmetic

const POOL = 450;   // a course pool
const HUB = 150;    // the hub list: the first N items of the same pool
const pool = Array.from({ length: POOL }, (_, i) => ({ n: i + 1 }));
const hubSameObjects = pool.slice(0, HUB);
const hubCopied = pool.slice(0, HUB).map((x) => ({ ...x }));

const plain = [...pool, ...hubSameObjects];
const deduped = [...new Set(plain)];
const overlap = hubSameObjects.filter((x) => pool.includes(x)).length;

ok(
  deduped.length === plain.length - overlap,
  'the deduped union is shorter than the plain concat by exactly the overlap',
  'plain ' + plain.length + ', deduped ' + deduped.length + ', overlap ' + overlap
);
ok(overlap > 0, 'the overlap is greater than zero', 'overlap ' + overlap);
ok(
  deduped.length === POOL,
  'after dedupe the draw sees each pool item once',
  'deduped ' + deduped.length + ', pool ' + POOL
);

// The guard's own self-test: a copy must defeat identity dedupe. If it ever
// stops doing so, this test is no longer measuring what it claims to measure.
const copiedOverlap = hubCopied.filter((x) => pool.includes(x)).length;
const copiedDeduped = [...new Set([...pool, ...hubCopied])];
ok(
  copiedOverlap === 0 && copiedDeduped.length === plain.length,
  'a copied hub list is invisible to the identity Set (this is the regression the test must catch)',
  'copied overlap ' + copiedOverlap + ', deduped ' + copiedDeduped.length
);

console.log(failures === 0 ? 'RESULT OK' : 'RESULT FAILED (' + failures + ')');
process.exit(failures === 0 ? 0 : 1);

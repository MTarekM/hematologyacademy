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
 * SHAPE, NOT SPELLING (changed 11 Dec 2026). Every pattern below used to name
 * a minifier's identifiers - App-<hash>.js, m.slice(0,P), new Set(m),
 * pred:t=>e.has(t). A rebuild with a different bundler emitted app-<hash>.js
 * and renamed m to b, G to t, and the guard went red on a build whose dedupe
 * was intact: it was reporting on its own vocabulary rather than on the thing
 * it checks. Each assertion now matches the shape and treats identifiers as
 * wildcards, and each one is proved able to fail by the broken-chunk check
 * described in the commit that changed it.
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

// The app chunk is the one the entry loads lazily. Find it by asking the entry
// which chunk it dynamic-imports, not by recognising a filename convention:
// both App-<hash>.js and app-<hash>.js are the same thing to this test, and so
// is any future spelling. A statically imported file is a dependency (the
// vendor chunk), not the app.
function liveChunkPath() {
  const html = readFileSync(join(ROOT, 'index.html'), 'utf8');
  const meta = html.match(/name="ha-entry"\s+content="\.?\/?(?:assets\/)?([^"]+)"/);
  const cur = meta ? meta[1].split('/').pop() : null;
  if (!cur) throw new Error('index.html names no entry (meta ha-entry)');
  const entryPath = join(ROOT, 'assets', cur);
  if (!existsSync(entryPath)) throw new Error('entry file missing: ' + entryPath);
  const text = readFileSync(entryPath, 'utf8');

  const lazy = [...new Set(
    [...text.matchAll(/import\(\s*[`"']\.\/([A-Za-z0-9._-]+\.js)[`"']/g)].map((m) => m[1])
  )];
  const staticImports = new Set(
    [...text.matchAll(/from\s*"\.\/([A-Za-z0-9._-]+\.js)"/g)].map((m) => m[1])
  );
  const candidates = lazy.filter((n) => !staticImports.has(n) && n !== cur && existsSync(join(ROOT, 'assets', n)));
  if (!candidates.length) {
    throw new Error('entry lazy-imports no chunk besides its own dependencies: ' + cur +
      '\n      lazy imports found: ' + JSON.stringify(lazy) +
      '\n      static imports found: ' + JSON.stringify([...staticImports]));
  }
  // More than one lazy chunk is legal; the app chunk is the largest of them.
  candidates.sort((a, b) => readFileSync(join(ROOT, 'assets', b)).length - readFileSync(join(ROOT, 'assets', a)).length);
  return join(ROOT, 'assets', candidates[0]);
}

// ---------------------------------------------------------------- source shape

const chunkPath = argValue('--chunk') ? resolve(argValue('--chunk')) : liveChunkPath();
const src = readFileSync(chunkPath, 'utf8');
console.log('chunk ' + chunkPath);

// Capture each `key:` value up to the next comma or brace at paren depth 0,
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

// 1. The hub must be handed a slice of the same array, not a copy.
//    Any map/spread/clone here breaks identity dedupe without an error.
//    Shape: <pool>.slice(0, <count>) as the hub's items value.
const allItems = keyValues(src, 'items:');
const SLICE = /^([A-Za-z_$][\w$]*)\.slice\(\s*0\s*,\s*[A-Za-z_$][\w$]*\s*\)$/;
const slices = allItems.map((e) => ({ expr: e, m: SLICE.exec(e) })).filter((x) => x.m);
const poolIdent = slices.length ? slices[0].m[1] : null;
// A copy is any items value that spreads, maps or post-processes THE SAME array
// the slice was taken from. Expressions over other arrays are somebody else's
// list and none of this test's business - scoping it this way is what keeps the
// assertion about the hub instead of about every map() in a 9 MB bundle.
const esc = (x) => x.replace(/\$/g, '\\$');
const copies = poolIdent
  ? allItems.filter((e) =>
      new RegExp('^\\[\\.\\.\\.\\s*' + esc(poolIdent) + '\\b').test(e) ||
      new RegExp('^' + esc(poolIdent) + '\\.slice\\(.*\\)\\s*\\.').test(e) ||
      new RegExp('^' + esc(poolIdent) + '\\.map\\(').test(e))
  : [];
ok(
  slices.length > 0 && copies.length === 0,
  'the hub still passes a slice of the pool array (same objects as the pool)',
  (copies.length
    ? 'the hub now builds its list with: ' + JSON.stringify(copies)
    : 'no <pool>.slice(0,<count>) found') +
    '\n      pool identifier: ' + poolIdent +
    '\n      A spread, map or post-processing step on that array hands the hub its own objects, so the identity Set cannot dedupe them.'
);

// 1b. The hub must be handed the builder's own array, not a derived copy.
const poolValues = keyValues(src, '{pool:');
const poolDerived = poolValues.filter((e) => !/^[A-Za-z_$][\w$]*$/.test(e) && !/^\(\)=>[A-Za-z_$][\w$]*$/.test(e));
ok(
  poolValues.length > 0 && poolDerived.length === 0,
  'the hub is handed a bare array reference as its pool (no map or spread at the call site)',
  'pool values found: ' + JSON.stringify(poolValues) +
    '\n      A derived pool here gives the hub its own objects, so the hub list and the pool never share a reference and the identity Set cannot dedupe them.'
);

// 2. The draw must wrap the union in a Set, in every branch that builds it.
//    Shape: [...<pool>, ...<hub> && <hub>.items ? <hub>.items : []], optionally
//    parenthesised (a minifier may drop the parens), and it must sit inside
//    new Set(...).
const UNION = /\[\.\.\.([A-Za-z_$][\w$]*),\s*\.\.\.\(?([A-Za-z_$][\w$]*)&&\2\.items\?\2\.items:\[\]\)?\]/g;
const unions = [...src.matchAll(UNION)];
const wrapped = unions.filter((m) => {
  const before = src.slice(Math.max(0, m.index - 12), m.index);
  return /new Set\(\s*$/.test(before);
});
ok(
  unions.length >= 1 && wrapped.length === unions.length,
  'every pool+hub union is wrapped in new Set(...)',
  'unions: ' + unions.length + ', wrapped: ' + wrapped.length +
    (unions.length && wrapped.length !== unions.length
      ? '\n      unwrapped at: ' + JSON.stringify(unions.filter((m) => !wrapped.includes(m)).map((m) => m[0]))
      : '') +
    '\n      An unwrapped union concatenates the hub list onto the pool, so those items are drawn twice.'
);

// 3. The draw predicate must test membership of a Set built from the same array
//    the slice came from, which is what makes the slice overlap the pool.
//    Shape: <set>=new Set(<pool>), items:<pool>.slice(0,<n>), pred:<x>=><set>.has(<x>).
const setOfPool = poolIdent
  ? [...src.matchAll(new RegExp('([A-Za-z_$][\\w$]*)\\s*=\\s*new Set\\(\\s*' + poolIdent.replace(/\$/g, '\\$') + '\\s*\\)', 'g'))]
      .map((m) => m[1])
  : [];
const predOk = setOfPool.some((setVar) => {
  const sliceOk = new RegExp('items:\\s*' + poolIdent.replace(/\$/g, '\\$') + '\\.slice\\(\\s*0\\s*,').test(src);
  const hasOk = new RegExp('pred:\\s*([A-Za-z_$][\\w$]*)\\s*=>\\s*' + setVar.replace(/\$/g, '\\$') + '\\.has\\(\\s*\\1\\s*\\)').test(src);
  return sliceOk && hasOk;
});
ok(
  predOk,
  'the draw predicate tests membership of a set built from the sliced array',
  'pool identifier: ' + poolIdent +
    ', sets built from it: ' + JSON.stringify(setOfPool) +
    ', predicate match: ' + predOk +
    '\n      Without this, the slice and the Set can be built from different arrays and the overlap silently survives as double weight.'
);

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

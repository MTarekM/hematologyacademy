#!/usr/bin/env node
/**
 * gate.js - browser-free startup gate for the Hematology Academy app.
 *
 * WHY THIS EXISTS
 * The live site serves a sign-in gate to everyone. The gate lives in the entry
 * chunk (index-*.js); the app shell is a *second* chunk (App-*.js) that is only
 * imported after unlock, once the payload has been decrypted into window.__D.
 * The App chunk even reads window.__D['data/imgsba28'] at module top level, so
 * it cannot load before the payload exists. Consequence: an anonymous visit, a
 * URL checker or an uptime monitor never loads the App chunk at all, and will
 * report the site healthy while every signed-in user is broken. That is exactly
 * how the z56 crash shipped. This gate loads the App chunk the way a signed-in
 * user does: payload in window.__D, chunk imported, then the real lecture index
 * builder, word counter and figure builder are called on the real lecture data.
 *
 * WHAT IT RUNS
 * - the chunk's own bytes, imported as an ES module in node with a stub DOM
 * - the real lecture index builder: the arrow inside the search-index useMemo
 *   that contains `for(let t of js)`, extracted from the chunk source verbatim
 *   and evaluated in the chunk's own module scope (so js/ms/T/Ru are the real
 *   module bindings, not copies)
 * - Cl(section) - the word counter the lecture renderer calls
 * - wl(blocks)  - the figure builder the lecture renderer calls
 *
 * WHAT IT CANNOT CATCH
 * - the lecture render components themselves: they are React components and use
 *   hooks, so they cannot be called outside a render. The gate calls the pure
 *   helpers those components call, plus the index builder, which is where the
 *   z56 crash was.
 * - anything behind a click (opening a page, switching tab) beyond those paths.
 *
 * USAGE
 *   node gate.js --build z62                     (build dir under /downloads/builds/<id>)
 *   node gate.js --build z63 --lectures payload.json
 *   node gate.js --chunk <url|path> --lectures <file.json> [--name label]
 *   node gate.js --build z62 --builds-dir /path/to/builds
 *
 * A build directory holds the build's own App-*.js, its entry index-*.js and a
 * lectures.json (the plaintext LECTURES array for that build). A local build
 * directory wins over the live site, so a build stays checkable after the site
 * prunes its chunk. Without a local dir, --build resolves the chunk the live
 * site serves right now (index.html -> entry -> App chunk).
 *
 * --lectures accepts either a bare array or {"LECTURES": [...]} or the whole
 * payload object.
 *
 * Exit code 0 = PASS, 1 = FAIL (a throw or an assertion), 2 = setup problem.
 *
 * KNOWN-GOOD PAIR (the reason to trust it)
 *   node gate.js --build z62   -> PASS  214 lectures, 1751 sections, 270 index entries, 8949 figures
 *   node gate.js --build z56   -> FAIL  TypeError: Cannot read properties of undefined (reading 'map')
 * and the fixed chunk also passes on the older payload:
 *   node gate.js --chunk builds/z62/App-cd956211.js --lectures lectures-z56.json -> PASS
 */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

function parseArgs(argv) {
  const a = { chunk: null, build: null, lectures: null, name: null, entry: null, buildsDir: null };
  for (let i = 0; i < argv.length; i++) {
    const s = argv[i];
    if (s === '--chunk') a.chunk = argv[++i];
    else if (s === '--build') a.build = argv[++i];
    else if (s === '--lectures') a.lectures = argv[++i];
    else if (s === '--name') a.name = argv[++i];
    else if (s === '--entry') a.entry = argv[++i];
    else if (s === '--builds-dir') a.buildsDir = argv[++i];
  }
  return a;
}

const BUILDS_DIR = process.env.GATE_BUILDS_DIR || '/downloads/builds';

const BASE = 'https://mtarekm.github.io/hematologyacademy/';

async function fetchText(url) {
  const r = await fetch(url, { headers: { 'cache-control': 'no-cache' } });
  if (!r.ok) throw new Error(`fetch ${url} -> ${r.status}`);
  return r.text();
}

// Resolve the live build: index.html -> entry -> App chunk name.
async function resolveLive() {
  const html = await fetchText(BASE + 'index.html?cb=' + Date.now());
  const entry = (html.match(/assets\/index-[A-Za-z0-9_-]+\.js/) || [])[0];
  if (!entry) throw new Error('no entry script in index.html');
  const entrySrc = await fetchText(BASE + entry + '?cb=' + Date.now());
  const chunk = (entrySrc.match(/App-[A-Za-z0-9_-]+\.js/) || [])[0];
  if (!chunk) throw new Error('no App chunk referenced by ' + entry);
  return { entryUrl: BASE + entry, chunkUrl: BASE + 'assets/' + chunk, entryName: path.basename(entry), chunkName: chunk };
}

// Brace-match from an opening brace, skipping string and template literals.
function matchBrace(s, start) {
  let depth = 0;
  for (let j = start; j < s.length; j++) {
    const c = s[j];
    if (c === '`' || c === '"' || c === "'") {
      const q = c; j++;
      while (j < s.length && s[j] !== q) { if (s[j] === '\\') j++; j++; }
      continue;
    }
    if (c === '{') depth++;
    else if (c === '}') { depth--; if (depth === 0) return j; }
  }
  return -1;
}

// Pull the lecture index builder out of the chunk source, verbatim.
function extractIndexBuilder(src) {
  const anchor = src.indexOf('for(let t of js)');
  if (anchor < 0) throw new Error('lecture index builder not found (no `for(let t of js)`)');
  const memo = src.lastIndexOf('useMemo)(', anchor);
  if (memo < 0) throw new Error('enclosing useMemo not found');
  const arrowAt = src.indexOf('()=>', memo);
  if (arrowAt < 0 || arrowAt > anchor) throw new Error('enclosing arrow not found');
  const braceAt = src.indexOf('{', arrowAt);
  const end = matchBrace(src, braceAt);
  if (end < 0) throw new Error('unbalanced builder body');
  return src.slice(arrowAt, end + 1);
}

// Read an expression from `start` up to the first top-level `,` or `;`.
function readExpression(src, start) {
  let depth = 0;
  for (let j = start; j < src.length; j++) {
    const c = src[j];
    if (c === '`' || c === '"' || c === "'") {
      const q = c; j++;
      while (j < src.length && src[j] !== q) { if (src[j] === '\\') j++; j++; }
      continue;
    }
    if (c === '(' || c === '[' || c === '{') depth++;
    else if (c === ')' || c === ']' || c === '}') { if (depth === 0) return src.slice(start, j); depth--; }
    else if ((c === ',' || c === ';') && depth === 0) return src.slice(start, j);
  }
  return src.slice(start);
}

// The builder's text normaliser is declared inside the component that owns it
// (`T=e=>String(e||'').toLowerCase()...`). Pull that arrow out so the builder can
// be evaluated with the same binding it has in the app.
function extractNormaliser(src) {
  const i = src.indexOf('T=e=>String(');
  if (i < 0) throw new Error('text normaliser (T=e=>String(...)) not found in chunk');
  const expr = readExpression(src, i + 2);
  return expr;
}

function findFunction(src, name) {
  const needle = 'function ' + name + '(';
  const i = src.indexOf(needle);
  if (i < 0) throw new Error('function ' + name + ' not found in chunk');
  const braceAt = src.indexOf('{', i);
  const end = matchBrace(src, braceAt);
  if (end < 0) throw new Error('unbalanced body for ' + name);
  return src.slice(i, end + 1);
}

function installStubs() {
  const doc = {
    nodeType: 9, createElement: () => el(), createTextNode: () => el(), createDocumentFragment: () => el(),
    querySelectorAll: () => [], querySelector: () => null, getElementById: () => el(),
    addEventListener() {}, removeEventListener() {}, documentElement: null, head: null, body: null,
  };
  function el() {
    const e = {
      ownerDocument: doc, nodeType: 1, tagName: 'DIV', firstChild: null, parentNode: null, children: [],
      style: { setProperty() {}, removeProperty() {}, getPropertyValue() { return ''; }, cssText: '' },
      dataset: {}, classList: { add() {}, remove() {}, contains: () => false },
      relList: { supports: () => false },
      setAttribute() {}, getAttribute() { return null; }, removeAttribute() {},
      appendChild(c) { return c; }, insertBefore(c) { return c; }, removeChild(c) { return c; }, replaceChild(c) { return c; },
      addEventListener() {}, removeEventListener() {}, dispatchEvent() {}, click() {},
      getBoundingClientRect: () => ({ x: 0, y: 0, width: 0, height: 0, top: 0, left: 0, right: 0, bottom: 0 }),
      querySelectorAll: () => [], querySelector: () => null, focus() {}, blur() {}, contains: () => false,
    };
    return e;
  }
  doc.documentElement = el(); doc.head = el(); doc.body = el();
  globalThis.window = globalThis;
  globalThis.self = globalThis;
  globalThis.document = doc;
  try { Object.defineProperty(globalThis, 'navigator', { value: { userAgent: 'node-gate', language: 'en', languages: ['en'] }, configurable: true, writable: true }); } catch (e) {}
  globalThis.location = { href: BASE, origin: 'https://mtarekm.github.io', protocol: 'https:', host: 'mtarekm.github.io', search: '', pathname: '/hematologyacademy/' };
  globalThis.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, clear() {} };
  globalThis.sessionStorage = globalThis.localStorage;
  globalThis.matchMedia = () => ({ matches: false, addEventListener() {}, addListener() {}, removeEventListener() {} });
  globalThis.addEventListener = () => {};
  globalThis.removeEventListener = () => {};
  globalThis.dispatchEvent = () => {};
  globalThis.CustomEvent = class { constructor(t, o) { this.type = t; this.detail = o && o.detail; } };
  globalThis.requestAnimationFrame = (f) => setTimeout(f, 0);
  globalThis.cancelAnimationFrame = () => {};
  globalThis.MutationObserver = class { observe() {} disconnect() {} };
  globalThis.IntersectionObserver = class { observe() {} disconnect() {} };
  globalThis.ResizeObserver = class { observe() {} disconnect() {} };
  try { if (!globalThis.crypto || !globalThis.crypto.subtle) Object.defineProperty(globalThis, 'crypto', { value: require('crypto').webcrypto, configurable: true, writable: true }); } catch (e) {}
  try { Object.defineProperty(globalThis, 'indexedDB', { value: undefined, configurable: true, writable: true }); } catch (e) {}
  process.on('uncaughtException', (e) => { if (process.env.GATE_DEBUG) console.error('[async]', e && e.message); });
  process.on('unhandledRejection', (e) => { if (process.env.GATE_DEBUG) console.error('[async]', e && e.message); });
}

// window.__D: the real lectures under data/lectures, a permissive stub for every
// other payload key (the gate does not test the banks, and the chunk only needs
// them to exist at module init).
function seedWindowD(lectures) {
  const stub = () => new Proxy({}, { get: (t, p) => (p === 'then' ? undefined : p === 'LECTURES' ? lectures : []) });
  const store = { 'data/lectures': { LECTURES: lectures } };
  const D = new Proxy(store, {
    get: (t, p) => (p in t ? t[p] : typeof p === 'string' && p !== 'then' ? stub() : undefined),
    set: (t, p, v) => { t[p] = v; return true; },
    has: () => true,
    ownKeys: (t) => Reflect.ownKeys(t),
    getOwnPropertyDescriptor: (t, p) => Object.getOwnPropertyDescriptor(t, p) || { configurable: true, enumerable: true, writable: true, value: undefined },
  });
  globalThis.__D = D;
  globalThis.window.__D = D;
}

function loadLectures(file) {
  const raw = JSON.parse(fs.readFileSync(file, 'utf8'));
  if (Array.isArray(raw)) return raw;
  if (raw && Array.isArray(raw.LECTURES)) return raw.LECTURES;
  if (raw && raw['data/lectures'] && Array.isArray(raw['data/lectures'].LECTURES)) return raw['data/lectures'].LECTURES;
  if (raw && raw.lectures && Array.isArray(raw.lectures)) return raw.lectures;
  throw new Error('could not find a LECTURES array in ' + file);
}

(async () => {
  const a = parseArgs(process.argv.slice(2));
  const buildsDir = a.buildsDir || BUILDS_DIR;
  // a local build directory <builds>/<id> wins over the live site, so historical
  // builds stay checkable after the site prunes their chunks
  const localBuild = a.build ? path.join(buildsDir, a.build) : null;
  if (!a.lectures && localBuild && fs.existsSync(path.join(localBuild, 'lectures.json'))) {
    a.lectures = path.join(localBuild, 'lectures.json');
  }
  if (!a.lectures) { console.error('need --lectures <file.json> (or a lectures.json in the build dir)'); process.exit(2); }

  let chunkName, chunkSrc, entryName, entrySrc;
  if (a.chunk) {
    if (/^https?:/.test(a.chunk)) {
      chunkSrc = await fetchText(a.chunk);
      chunkName = path.basename(new URL(a.chunk).pathname);
      const entryUrl = new URL('index-z8f1174127.js', a.chunk).href;
      entrySrc = await fetchText(entryUrl).catch(() => null);
      entryName = 'index-z8f1174127.js';
    } else {
      chunkSrc = fs.readFileSync(a.chunk, 'utf8');
      chunkName = path.basename(a.chunk);
      const dir = path.dirname(a.chunk);
      entryName = (chunkSrc.match(/from"\.\/(index-[A-Za-z0-9_-]+\.js)"/) || [])[1] || 'index-z8f1174127.js';
      const ep = path.join(dir, entryName);
      entrySrc = fs.existsSync(ep) ? fs.readFileSync(ep, 'utf8') : null;
    }
  } else if (a.build) {
    if (localBuild && fs.existsSync(localBuild)) {
      const files = fs.readdirSync(localBuild);
      const chunkFile = files.find((f) => /^App-.*\.js$/.test(f));
      const entryFile = files.find((f) => /^index-.*\.js$/.test(f));
      if (!chunkFile) { console.error('no App-*.js in ' + localBuild); process.exit(2); }
      chunkSrc = fs.readFileSync(path.join(localBuild, chunkFile), 'utf8');
      chunkName = chunkFile;
      if (entryFile) { entrySrc = fs.readFileSync(path.join(localBuild, entryFile), 'utf8'); entryName = entryFile; }
    } else {
      const live = await resolveLive();
      chunkName = live.chunkName; chunkSrc = await fetchText(live.chunkUrl);
      entryName = live.entryName; entrySrc = await fetchText(live.entryUrl);
    }
  } else { console.error('need --chunk <url|path> or --build <id>'); process.exit(2); }
  if (!entrySrc) { console.error('entry chunk not available next to the chunk; pass a directory containing both'); process.exit(2); }

  const lectures = loadLectures(a.lectures);
  const label = a.name || a.build || chunkName.replace(/\.js$/, '');

  // build a runnable copy: real chunk + real entry + a small epilogue that
  // exposes the chunk's own module-scope bindings and its real builder.
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'gate-'));
  fs.writeFileSync(path.join(dir, entryName), entrySrc);
  const builder = extractIndexBuilder(chunkSrc);
  const clFn = findFunction(chunkSrc, 'Cl');
  const wlFn = findFunction(chunkSrc, 'wl');
  const normaliser = extractNormaliser(chunkSrc);
  const epilogue = `
;const __T = ${normaliser};
;globalThis.__GATE = {
  runIndex: () => { const f = ((T, Ru) => (${builder}))(__T, Ru); return f(); },
  Cl: ${clFn},
  wl: ${wlFn},
  js, ms, T: __T, Ru,
  guard: ${JSON.stringify(/\(e\.blocks\|\|e\.lines/.test(chunkSrc))},
};
`;
  fs.writeFileSync(path.join(dir, chunkName), chunkSrc + epilogue);

  installStubs();
  seedWindowD(lectures);

  const fail = (msg, extra) => {
    console.log(`GATE ${label}: FAIL`);
    console.log(`  ${msg}`);
    if (extra) console.log(String(extra).split('\n').slice(0, 6).map((l) => '  ' + l).join('\n'));
    process.exit(1);
  };

  let G;
  try {
    const mod = await import('file://' + path.join(dir, chunkName) + '?t=' + Date.now());
    G = globalThis.__GATE;
    if (!G) throw new Error('epilogue did not run');
  } catch (e) {
    fail(`chunk failed to import: ${e && e.message}`, e && e.stack);
  }

  // 1. the lecture index builder, exactly as the shell runs it
  let index;
  try {
    index = G.runIndex();
  } catch (e) {
    fail(`lecture index builder threw: ${e && e.message}`, e && e.stack);
  }
  if (!Array.isArray(index)) fail('index builder returned ' + typeof index);

  const byKey = new Map();
  for (const e of index) if (e && e.key) byKey.set(e.key, e);
  const lectureEntries = index.filter((e) => e && e.kind === 'lecture');
  if (lectureEntries.length !== lectures.length) fail(`index has ${lectureEntries.length} lecture entries for ${lectures.length} lectures`);

  let sections = 0, figSections = 0;
  for (const lec of lectures) {
    // 2. counter path: the lecture header calls Cl(lecture)
    let words;
    try { words = G.Cl(lec); } catch (e) { fail(`counter Cl() threw on lecture ${lec.key}: ${e && e.message}`, e && e.stack); }
    if (typeof words !== 'number' || !isFinite(words)) fail(`counter Cl() returned ${words} on lecture ${lec.key}`);
    const entry = byKey.get(lec.key);
    if (!entry) fail(`no index entry for lecture ${lec.key}`);
    const nSec = (lec.sections || []).length;
    if (!entry.secs || entry.secs.length !== nSec) fail(`lecture ${lec.key}: ${entry.secs && entry.secs.length} section rows for ${nSec} sections`);
    if (typeof entry.hay !== 'string') fail(`lecture ${lec.key}: index hay is ${typeof entry.hay}`);
    for (let i = 0; i < nSec; i++) {
      const sec = lec.sections[i];
      const row = entry.secs[i];
      if (!row || typeof row.hay !== 'string') fail(`lecture ${lec.key} section ${i}: no row hay`);
      if (!row.k && sec.k) fail(`lecture ${lec.key} section ${i}: row lost its key`);
      sections++;
      // 3. figure path
      const blocks = sec.blocks || sec.lines || [];
      let figs;
      try { figs = G.wl(blocks); } catch (e) { fail(`figure builder wl() threw on ${lec.key} section ${i}: ${e && e.message}`, e && e.stack); }
      if (!Array.isArray(figs)) fail(`figure builder wl() returned ${typeof figs} on ${lec.key} section ${i}`);
      for (const f of figs) {
        if (!f || typeof f !== 'object' || !('t' in f)) fail(`figure builder produced a non-node on ${lec.key} section ${i}: ${JSON.stringify(f).slice(0, 80)}`);
        figSections++;
      }
    }
  }

  console.log(`GATE ${label}: PASS`);
  console.log(`  chunk            ${chunkName} (${chunkSrc.length} bytes)`);
  console.log(`  shape guard      ${G.guard ? 'present in the lecture index builder' : 'ABSENT (builder reads e.blocks only)'}`);
  console.log(`  lectures         ${lectures.length}`);
  console.log(`  sections         ${sections} (every one produced a row, a word count and a figure array)`);
  console.log(`  index entries    ${index.length} (${lectureEntries.length} lectures + ${index.length - lectureEntries.length} review topics)`);
  console.log(`  figures built    ${figSections}`);
  process.exit(0);
})().catch((e) => {
  console.log('GATE: SETUP FAILED');
  console.log('  ' + (e && e.message));
  process.exit(2);
});

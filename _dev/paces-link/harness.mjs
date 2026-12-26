// node _dev/paces-link/harness.mjs assets/app-<hash>.js
// Lifts the real MRCP panel (Q4) and Lectures/Review screen (ud) out of the App chunk with acorn,
// runs them under a tiny hook-capable renderer with stubbed neighbours, and checks the PACES tile:
// its count, that it opens the Review screen on the PACES pill, and that Back returns to Part 1.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire('/opt/node22/lib/node_modules/');
const acorn = require('/opt/node-tools/node_modules/acorn');
const file = process.argv[2];
const src = fs.readFileSync(file, 'utf8');
process.on('uncaughtException', er => { console.log(String(er).slice(0, 300)); process.exit(3); });
const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module' });
const want = new Set(['Q4', 'ud', 'Z4', 'Za', 'bo', 'M2', '$o', 'Zs', 'qi', 'Ua', 'Ai']);
const got = {};
function grab(node) {
  if (node.type === 'FunctionDeclaration' && want.has(node.id.name)) got[node.id.name] = src.slice(node.start, node.end);
  if (node.type === 'VariableDeclaration') for (const d of node.declarations)
    if (d.id.type === 'Identifier' && want.has(d.id.name) && d.init) got[d.id.name] = 'var ' + src.slice(d.start, d.end) + ';';
}
for (const n of ast.body) { grab(n); if (n.type === 'ExportNamedDeclaration' && n.declaration) grab(n.declaration); }
const missing = [...want].filter(k => !got[k]);
if (missing.length) { console.log('missing from chunk:', missing.join(' ')); process.exit(2); }

// ---- tiny renderer with hooks ----
let hooks = new Map(), path = '', idx = 0, effects = [], dirty = false;
const p = {
  useState(init) { const k = path + '#' + idx++; if (!hooks.has(k)) hooks.set(k, typeof init === 'function' ? init() : init);
    return [hooks.get(k), v => { const cur = hooks.get(k); const nv = typeof v === 'function' ? v(cur) : v; if (nv !== cur) { hooks.set(k, nv); dirty = true; } }]; },
  useEffect(fn, deps) { const k = path + '#' + idx++; const prev = hooks.get(k);
    const changed = !prev || !deps || deps.some((d, i) => d !== prev[i]); if (changed) { hooks.set(k, deps || []); effects.push(fn); } },
  useMemo(fn) { idx++; return fn(); }, useRef(v) { const k = path + '#' + idx++; if (!hooks.has(k)) hooks.set(k, { current: v }); return hooks.get(k); },
  useCallback(f) { idx++; return f; }, useContext() { return {}; },
};
const Fragment = Symbol('frag');
const e = { jsx: (type, props, key) => ({ type, props: props || {}, key }), Fragment };
e.jsxs = e.jsx;
function render(node, at) {
  if (node == null || node === false || node === true) return null;
  if (Array.isArray(node)) return node.map((c, i) => render(c, at + '.' + i));
  if (typeof node !== 'object') return node;
  if (typeof node.type === 'function') {
    const savePath = path, saveIdx = idx; path = at + '/' + (node.type.name || 'c'); idx = 0;
    const out = node.type(node.props); const r = render(out, path); path = savePath; idx = saveIdx; return r;
  }
  return { type: node.type, props: node.props, children: render(node.props.children, at + '.' + String(node.type && node.type.toString())) };
}
function text(n) { if (n == null) return ''; if (Array.isArray(n)) return n.map(text).join(''); if (typeof n !== 'object') return String(n); return text(n.children); }
function find(n, pred, out = []) { if (Array.isArray(n)) n.forEach(c => find(c, pred, out)); else if (n && typeof n === 'object') { if (pred(n)) out.push(n); find(n.children, pred, out); } return out; }

// ---- stubbed neighbours ----
globalThis.window = globalThis; window.__D = {};
let lectureWaiters = [];
window.__waitD = k => new Promise(res => lectureWaiters.push(res));
window.addEventListener = () => {}; window.removeEventListener = () => {};
globalThis.localStorage = { getItem: () => null, setItem: () => {} };
const items = [];
for (let i = 0; i < 7; i++) items.push({ part: 1, system: 'Haematology', topic: 'Anaemia', q: { id: 'a' + i } });
for (let i = 0; i < 3; i++) items.push({ part: 2, system: 'Cardiology', topic: 'HF', q: { id: 'b' + i } });
window.__bankMemo = { mrcp: items };
window.__bankLoad = () => Promise.resolve(items);
const stubs = {
  p, e, ra: () => ({}), ti: () => Promise.resolve(items), At: () => '', eo: () => 'all', ao: () => 'all',
  na: it => it.q, Di: () => true, Qa: () => '', xi: () => true, Ra: () => '',
  mi: () => ({ type: 'button', props: { children: 'Blitz' } }),
  le: ({ v }) => v, Ki: s => String(s).toLowerCase(), Zf: (u, I) => I,
  M4: () => [], fo: {}, eh: ({ t }) => ({ type: 'div', props: { children: 'LECTURE ' + t.name } }),
  Tg: () => null, Dn: {}, hh: () => '', dh: () => '', xn: () => null, Nn: () => null,
};
const names = Object.keys(stubs);
const body = [got.Zs, got.M2, got.Za, got.bo, got.$o, got.qi, got.Ua, got.Ai, got.Z4, got.ud, got.Q4].join('\n') + '\nreturn {Q4};';
const { Q4 } = new Function(...names, body)(...names.map(k => stubs[k]));

let pass = 0, fail = 0;
const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); c ? pass++ : fail++; };
async function frame() {
  let tree; for (let i = 0; i < 20; i++) { dirty = false; effects = []; tree = render(e.jsx(Q4, {}), 'root');
    const ef = effects; effects = []; ef.forEach(f => f()); await new Promise(r => setTimeout(r, 0)); if (!dirty) break; }
  return tree;
}
const pacesBtn = t => find(t, n => n.type === 'button' && /^PACES/.test(text(n)))[0];

let t = await frame();
ok(/Part 1/.test(text(t)) && /7 items/.test(text(t)), 'MRCP panel renders with Part 1 (7 items)');
ok(/PACES0 pages/.test(text(pacesBtn(t))), 'before the lecture catalogue arrives the tile reads 0 pages');

// lecture catalogue arrives late, as in the app (payload extension). Keys only, no grp on two.
window.__D['data/lectures'] = { LECTURES: [
  { key: 'paces-resp-1', title: 'Respiratory examination: COPD', grp: 'PACES', subg: 'Respiratory examination', sections: [{}] },
  { key: 'paces-cvs-1', title: 'Cardiovascular examination: AS', subg: 'Cardiovascular examination', sections: [{}] },
  { key: 'paces-neuro-1', title: 'Neurological examination: Parkinson', subg: 'Neurological examination', sections: [{}] },
  { key: 'md1-itp', title: 'ITP', grp: 'MD1', subg: 'Platelets', sections: [{}] },
  { key: 'gl-bsh-1', title: 'BSH anaemia guideline', grp: 'Guidelines', subg: 'Red cells', sections: [{}] },
] };
lectureWaiters.forEach(r => r()); await new Promise(r => setTimeout(r, 0));
t = await frame();
const tile = text(pacesBtn(t));
ok(/PACES3 pages/.test(tile), 'after the catalogue arrives the tile shows the real count (got "' + tile + '")');

pacesBtn(t).props.onClick(); t = await frame();
const all = text(t);
ok(/Review \(Lectures and Guidelines\)/.test(all), 'tapping PACES opens the Lectures and guidelines screen');
const on = find(t, n => n.type === 'button' && /\bon\b/.test(n.props.className || ''));
ok(on.length && on.some(b => text(b) === 'PACES'), 'its PACES pill is the one selected');
ok(/Respiratory examination/.test(all) && /Cardiovascular examination/.test(all), 'PACES station tabs are listed');
ok(/COPD/.test(all) && !/ITP/.test(all), 'PACES lectures are listed and other groups are not');

const back = find(t, n => n.type === 'button' && text(n) === 'Back to start')[0];
ok(!!back, 'Back button present'); back.props.onClick(); t = await frame();
ok(/7 items/.test(text(t)) && !/Review \(Lectures/.test(text(t)), 'Back returns to MRCP Part 1');
console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);

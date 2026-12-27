// node _dev/morph-atlas/harness.mjs assets/app-<hash>.js assets/morph-reports-<hash>.js <ts.json> <decoded-D.json.gz>
// Lifts Ma (with its cache hook), K4, the report helpers and the nav pieces out of the App chunk with acorn
// and checks: the home list is rebuilt once after the deferred sets arrive and the screens are told;
// every morphology picture the app can show finds a report with the card's own key rule; the
// Morphology Atlas pill is wired to the Morphology module tab.
import fs from 'fs'; import zlib from 'zlib';
import { createRequire } from 'module';
const require = createRequire('/opt/node22/lib/node_modules/');
const acorn = require('/opt/node-tools/node_modules/acorn');
const [file, repFile, tsFile, dFile] = process.argv.slice(2);
const src = fs.readFileSync(file, 'utf8');
const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module' });
const want = new Set(['Ma', '__haRepId', '__haLhKey', '__haRepFig', '_i']);
const got = {};
function grab(n) {
  if (n.type === 'FunctionDeclaration' && want.has(n.id.name)) got[n.id.name] = src.slice(n.start, n.end);
  if (n.type === 'VariableDeclaration') for (const d of n.declarations)
    if (d.id.type === 'Identifier' && want.has(d.id.name) && d.init) got[d.id.name] = 'var ' + src.slice(d.start, d.end) + ';';
}
for (const n of ast.body) { grab(n); if (n.type === 'ExportNamedDeclaration' && n.declaration) grab(n.declaration); }
let fail = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail++; };
ok(Object.keys(got).length === want.size, 'lifted ' + Object.keys(got).join(' '));
// the cache hook statement sits right after Ma at top level
const mi = src.indexOf(got.Ma) + got.Ma.length; const hook = src.slice(mi, src.indexOf('}}catch{}', mi) + 9);
ok(hook.startsWith('try{if(!window.__haXtHook)'), 'cache hook follows Ma');

// ---- 1. rebuild after deferred sets ----
const listeners = {}; const fired = [];
const window = { addEventListener: (t, f) => (listeners[t] = listeners[t] || []).push(f),
  dispatchEvent: ev => { fired.push(ev.type); (listeners[ev.type] || []).forEach(f => f(ev)); } };
global.CustomEvent = class { constructor(t) { this.type = t; } };
let builds = 0, pool = ['text'];
const N2 = () => { builds++; return pool.slice(); };
const Ma = new Function('window', 'N2', got.Ma + hook + 'return Ma;')(window, N2);
ok(Ma().length === 1 && builds === 1, 'first build before deferred sets: 1 item');
Ma(); ok(builds === 1, 'cached on second call');
pool.push('morph-1', 'morph-2');
for (let i = 0; i < 11; i++) window.dispatchEvent(new CustomEvent('ha-deferred'));
await new Promise(r => setTimeout(r, 400));
ok(fired.filter(t => t === 'ha-pool').length === 1, 'eleven deferred sets -> one ha-pool');
ok(Ma().length === 3 && builds === 2 && window.__xtVer === 1, 'rebuilt once with the deferred questions');

// ---- 2. screens listen ----
ok(src.includes('window.addEventListener("ha-pool",T)') && src.includes('[a,window.__poolExtra?window.__poolExtra().length:0,window.__xtVer|0]'), 'home screen redraws and rebuilds its list');
ok(/function K4\(\{build:a,Card:i\}\)\{let\[__xv,__sxv\][^]{0,200}"ha-pool"/.test(src) && src.includes('ft("morph",-1),[]}},[window.__xtVer|0])'), 'Morphology tab redraws and rebuilds');
ok(src.includes('T.it.q.imgText||""') && src.includes('imgText:(l.t||"")+" "+(l.p||"")'), 'ASH image title and note searchable');

// ---- 3. report coverage ----
const rep = fs.readFileSync(repFile, 'utf8');
const ct = new Function(rep.replace('export{e as Ro};', 'return e;'))();
const D = JSON.parse(zlib.gunzipSync(fs.readFileSync(dFile)));
const _i = new Function(got._i + 'return _i;')();
const Ui = D['data/ch-25-learnhaem-frcpath-morph'].ch25lhMorph, Yn = D['morph/lhmap'].lhMap;
const repId = new Function('ct', 'var __haRepIx=null,__haRepN=-1;' + got.__haRepId + 'return __haRepId;')(ct);
const lhKey = new Function('Yn', 'Ui', '_i', 'var __haLhSet=null;' + got.__haLhKey + 'return __haLhKey;')(Yn, Ui, _i);
// the card's own rule, as spliced
function cardReport(a) {
  let A = a.rk || null;
  if (!A && a.id != null && a.qn != null) A = 'ash:' + a.id + ':' + a.qn;
  if (!A && a.plate && a.n) { const j = String(a.plate), O = j.indexOf('plates/') === 0 ? 'bca:' : j.indexOf('lym/') === 0 ? 'bly:' : j.indexOf('myeloid/') === 0 ? 'bmy:' : ''; O && (A = O + j + ':' + a.n); }
  !A && (A = lhKey(a));
  return A && (ct[A] || repId(A)) || (a.image ? ct[a.image + '#' + a.n] || ct[a.image] : null);
}
const ts = JSON.parse(fs.readFileSync(tsFile, 'utf8')); const tsIds = new Set(ts.map(t => String(t.id)));
const tally = {}; const miss = {};
const count = (src, a) => { tally[src] = tally[src] || [0, 0]; tally[src][1]++; if (cardReport(a)) tally[src][0]++; else (miss[src] = miss[src] || []).push(a.rk || a.image || a.stem.slice(0, 40)); };
for (const [k, v] of Object.entries(D)) if (k.startsWith('data/imgsba')) for (const t of Object.values(v)[0])
  if (tsIds.has(String(t.id))) count('ASH Image Bank questions', { rk: 'ash:' + t.id + ':' + t.qn });
for (const t of D['data/atlassba'].atlasSba) count('Clinical Hematology Atlas', { rk: 'ash:' + t.id + ':' + t.qn });
for (const t of D['data/bcatlas'].bcAtlas) count('Blood Cells Atlas', { rk: 'bca:' + t.plate + ':' + t.n });
for (const t of D['data/bainatlas'].bainLym) count('Bain lymphoid', { rk: 'bly:' + t.plate + ':' + t.n });
for (const t of D['data/bainatlas'].bainMye) count('Bain myeloid', { rk: 'bmy:' + t.plate + ':' + t.n });
for (const t of D['morph/questions'].morphQuestions) count('Morphology questions', t);
for (const t of D['morph/deck'].deckMorphQuestions) count('Morphology deck', t);
for (const t of D['morph/deck2'].deck2Questions) count('Morphology deck 2', t);
for (const t of Ui) if (Yn[t.n]) count('LearnHaem morphology', t);
for (const t of ts) { tally['ASH Image Bank browse'] = tally['ASH Image Bank browse'] || [0, 0]; tally['ASH Image Bank browse'][1]++; if (repId('ash:' + t.id)) tally['ASH Image Bank browse'][0]++; else (miss['ASH Image Bank browse'] = miss['ASH Image Bank browse'] || []).push(t.id); }
for (const [k, [h, n]] of Object.entries(tally)) ok(h === n, `${k}: ${h} of ${n} pictures have a report` + (miss[k] ? ' missing ' + miss[k].slice(0, 5).join(', ') : ''));
// a renumbered question still finds its picture's report
const anyAsh = Object.keys(ct).find(k => /^ash:\d+:\d+$/.test(k)); const id = anyAsh.split(':')[1];
ok(cardReport({ rk: 'ash:' + id + ':999999999' }) === ct[anyAsh], 'renumbered ASH question finds its report by image id');
ok(lhKey({ n: 1, stem: 'not a LearnHaem stem' }) === null, 'non-LearnHaem question with a clashing number gets no LearnHaem report');

// ---- 4. nav ----
ok(src.includes('a.onMorphAtlas?i("Morphology Atlas",a.onMorphAtlas):null') && src.includes('onMorphAtlas:()=>{t(!1),B(null),S(!1),oe(fa.find(K=>K.id==="morph").items[0])'), 'Morphology Atlas pill opens the Morphology module tab');
const fa = src.match(/\{id:"morph",section:"ch",label:"Morphology",items:\[\{label:"Morphology",track:"morph"\}/);
ok(!!fa, 'module list still has Morphology first in its Morphology group');
console.log(fail ? fail + ' FAILED' : 'all passed'); process.exit(fail ? 1 : 0);

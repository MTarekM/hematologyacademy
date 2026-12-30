// node _dev/usmle-exam-route/check.mjs — runs the served chunk's USMLE block view (lh) with a fake
// React and stub helpers: it must not throw, and it must hand the step's questions to the simulator.
import fs from 'fs';
const v = JSON.parse(fs.readFileSync('version.json', 'utf8'));
const chunk = fs.readFileSync('assets/' + fs.readFileSync(v.entry, 'utf8').match(/app-[0-9a-f]{16}\.js/)[0], 'utf8');
let pass = 0, fail = 0; const ok = (c, m) => { c ? pass++ : (fail++, console.log('FAIL', m)); };
const cutFn = name => { const i = chunk.indexOf('function ' + name + '('); let k = chunk.indexOf('){', i) + 1; for (;;) { k = chunk.indexOf('}', k + 1); const src = chunk.slice(i, k + 1); try { new Function('return ' + src); return src; } catch { } } };
const lhSrc = cutFn('lh'), biSrc = cutFn('bi'), naSrc = cutFn('na');
const store = {};
function run({ rows, sim, saved, profile }) {
  const effects = [];
  const se = { useState: x => [typeof x === 'function' ? x() : x, () => { }], useMemo: f => f(), useEffect: f => effects.push(f), useRef: x => ({ current: x }) };
  const win = { __haExamSim: sim };
  const ls = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = v; }, removeItem: k => { delete store[k]; } };
  if (saved) store['ha.ugblock.v1'] = JSON.stringify(saved); else delete store['ha.ugblock.v1'];
  const known = { se, window: win, localStorage: ls, e: { jsx: (t, p) => ({ t, p }), jsxs: (t, p) => ({ t, p }), Fragment: 'F' }, ra: () => profile,
    a5: (M) => ({ status: 'v2', rec: M }), i5: () => { }, e5: () => ({}), Ro: () => false, Xn: (k, n) => Array.from({ length: n }, (_, i) => i), Se: q => String(q.n), D4: 'D4', To: () => 'Clinical case' };
  const scope = new Proxy(known, { has: (t, k) => !(k in globalThis) || k in t, get: (t, k) => (k in t ? t[k] : k === Symbol.unscopables ? undefined : () => ({})) });
  const lh = new Function('scope', 'with(scope){' + biSrc + naSrc + 'return ' + lhSrc + '}')(scope);
  const calls = { exit: 0 };
  const out = lh({ rows, onExit: () => calls.exit++ });
  effects.forEach(f => f());
  return { out, calls };
}
const mkPool = (n, step) => Array.from({ length: n }, (_, i) => ({ q: { n: i, step, stem: 'S' + i, options: ['a', 'b', 'c', 'd'], answer: 1 }, sec: 'ug', grp: 'Cardio' }));
const mkRaw = (n, step) => Array.from({ length: n }, (_, i) => ({ id: 'r' + i, step, stem: 'S' + i, options: ['a', 'b', 'c', 'd', 'e'], answer: String(i % 5), system: 'Renal' }));
const profile = { store: { cur: 'mo', profiles: {} }, rec: () => null, tests: [], addTest(r) { this.tests.push(r); } };
let got = null; const sim = (E, ents, save) => { got = { E, ents, save }; return true; };

let r = run({ rows: mkPool(500, '1'), sim, profile });
ok(!!r.out, 'Step 1 block view renders without throwing (was "_a is not a function")');
ok(got && got.E.track === 'usmle1' && got.ents.length === 280 && got.ents.every(x => x.q && x.sec === 'ug'), 'Step 1: 280 questions to the simulator');
ok(new Set(got.ents.map(x => x.q.n)).size === 280, 'no question twice');
got.save({ total: 20 }); ok(profile.tests.length === 1, 'result saved to the profile');
ok(r.calls.exit === 1, 'block view closes behind the simulator');

got = null; r = run({ rows: mkRaw(400, '2CK'), sim, profile });
ok(got && got.E.track === 'usmle2' && got.ents.length === 316 && got.ents.every(x => x.sec === 'usmle2' && x.grp === 'Renal' && typeof x.q.answer === 'number'), 'Step 2 CK raw rows: 316, answers numeric');
got = null; r = run({ rows: mkRaw(100, '3'), sim, profile });
ok(got && got.E.track === 'usmle3' && got.ents.length === 100, 'Step 3: all 100 available (232 real)');

got = null; r = run({ rows: mkPool(50, '1'), sim, profile, saved: { block: 0, order: ['0'], answers: {}, idx: 0, startedAt: Date.now(), durationMs: 6e4, submitted: false } });
ok(got === null && r.calls.exit === 0, 'a block already in progress keeps the old view');

got = null; r = run({ rows: mkPool(50, '1'), sim: undefined, profile });
ok(!!r.out && r.calls.exit === 0, 'no simulator: old block view, no error');
r = run({ rows: mkPool(50, '1'), sim: () => false, profile });
ok(r.calls.exit === 0, 'simulator refuses: old block view stays');
r = run({ rows: mkPool(50, '1'), sim, profile: null });
ok(!!r.out, 'signed out (no profile): still renders');
console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);

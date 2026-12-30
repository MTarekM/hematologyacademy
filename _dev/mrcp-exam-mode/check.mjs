// node _dev/mrcp-exam-mode/check.mjs — runs the served chunk's MRCP module (Q4) with a fake React and stub
// helpers: Part 1 and Part 2 show an Exam mode button that hands 200 questions of that part to the simulator.
import fs from 'fs';
const v = JSON.parse(fs.readFileSync('version.json', 'utf8'));
const chunk = fs.readFileSync('assets/' + fs.readFileSync(v.entry, 'utf8').match(/app-[0-9a-f]{16}\.js/)[0], 'utf8');
let pass = 0, fail = 0; const ok = (c, m) => { c ? pass++ : (fail++, console.log('FAIL', m)); };
const cutFn = name => { const i = chunk.indexOf('function ' + name + '('); let k = chunk.indexOf('){', i) + 1; for (;;) { k = chunk.indexOf('}', k + 1); const src = chunk.slice(i, k + 1); try { new Function('return ' + src); return src; } catch { } } };
const q4 = cutFn('Q4'), biSrc = cutFn('bi'), naSrc = cutFn('na');
const find = (n, pred, out = []) => { if (!n || typeof n !== 'object') return out; if (Array.isArray(n)) { n.forEach(c => find(c, pred, out)); return out; } if (pred(n)) out.push(n); if (n.p) find(n.p.children, pred, out); return out; };
const text = n => typeof n === 'string' || typeof n === 'number' ? String(n) : Array.isArray(n) ? n.map(text).join('') : n && n.p ? text(n.p.children) : '';
function run({ rows, part, sim, profile }) {
  let si = 0;
  const p = { useState: x => { si++; const val = si === 3 && part !== undefined ? part : (typeof x === 'function' ? x() : x); return [val, () => { }]; }, useMemo: f => f(), useEffect: () => { }, useRef: x => ({ current: x }) };
  const win = { __haExamSim: sim, __bankMemo: { mrcp: rows } };
  const ls = { getItem: () => null, setItem: () => { } };
  const known = { p, window: win, localStorage: ls, e: { jsx: (t, pr) => ({ t, p: pr }), jsxs: (t, pr) => ({ t, p: pr }), Fragment: 'F' }, ra: () => profile,
    Di: () => true, xi: () => true, Qa: () => '', Ra: () => '', qi: [], To: () => 'Clinical case', eo: () => 'all', ao: () => 'all', hh: () => null, dh: () => null };
  const scope = new Proxy(known, { has: (t, k) => !(k in globalThis) || k in t, get: (t, k) => (k in t ? t[k] : k === Symbol.unscopables ? undefined : () => ({})) });
  const Q4 = new Function('scope', 'with(scope){' + biSrc + naSrc + 'return ' + q4 + '}')(scope);
  return Q4();
}
const mk = (n1, n2) => [...Array.from({ length: n1 }, (_, i) => ({ id: 'a' + i, part: 1, system: i % 2 ? 'Cardiology' : 'Renal medicine', stem: 'S' + i, options: ['a', 'b', 'c', 'd', 'e'], answer: i % 5 })),
  ...Array.from({ length: n2 }, (_, i) => ({ id: 'b' + i, part: '2', system: 'Haematology', stem: 'T' + i, options: ['a', 'b', 'c', 'd', 'e'], answer: String(i % 5) }))];
const profile = { store: { cur: 'mo', profiles: {} }, tests: [], addTest(r) { this.tests.push(r); } };
let got = null; const sim = (E, ents, save) => { got = { E, ents, save }; return true; };
const btnOf = out => find(out, n => n.t === 'button' && /^Exam mode/.test(text(n)))[0];

let out = run({ rows: mk(350, 120), part: 1, sim, profile });
let b = btnOf(out);
ok(!!out && !!b, 'Part 1 renders with an Exam mode button');
ok(b && text(b) === 'Exam mode · 200 questions', 'Part 1 label says 200 questions');
const blitz = find(out, n => n.p && /^Blitz/.test(String(n.p.label || ''))); 
b && b.p.onClick();
ok(got && got.E.track === 'mrcp1' && got.ents.length === 200, 'Part 1: 200 questions to the MRCP Part 1 mock');
ok(got && got.ents.every(x => x.sec === 'mrcp1' && typeof x.q.answer === 'number' && x.q.options.length === 5), 'Part 1 items carry section, numeric answer, five options');
ok(got && new Set(got.ents.map(x => x.q.n)).size === 200 && got.ents.every(x => String(x.q.n).startsWith('a')), 'only Part 1 items, none twice');
got.save({ total: 200 }); ok(profile.tests.length === 1, 'result saved to the profile');

got = null; out = run({ rows: mk(350, 120), part: 2, sim, profile }); b = btnOf(out);
ok(b && text(b) === 'Exam mode · 120 questions', 'Part 2 label counts what there is (120)');
b && b.p.onClick();
ok(got && got.E.track === 'mrcp2' && got.ents.length === 120 && got.ents.every(x => x.sec === 'mrcp2' && x.grp === 'Haematology'), 'Part 2: all 120 to the MRCP Part 2 mock, grouped by system');

out = run({ rows: mk(10, 10), part: 'paces', sim, profile });
ok(!!out && !btnOf(out), 'PACES: no Exam mode button');
out = run({ rows: mk(10, 10), part: 1, sim: undefined, profile });
ok(!!out && !btnOf(out), 'no simulator: no button, no error');
got = null; out = run({ rows: mk(30, 0), part: 1, sim, profile: null }); b = btnOf(out); b && b.p.onClick();
ok(got && got.ents.length === 30, 'signed out: mock still opens');
let threw = false; try { got.save({}); } catch { threw = true; } ok(!threw, 'signed out: saving does nothing, no error');
ok(blitz.length === 1, 'Blitz button still there');
console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);

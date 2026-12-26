// node tests/exam-sim.test.mjs — checks the exam simulator's pure core (no DOM, no network).
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const C = require('../_dev/exam-sim/exam-sim.js');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const mk = (n, sec, grp, opts = 5) => Array.from({ length: n }, (_, i) => ({ q: { stem: 'Stem ' + i + '\nline two', ask: 'Which?', options: Array.from({ length: opts }, (_, k) => 'opt' + i + '-' + k), answer: i % opts, rationale: 'Because ' + i, distractors: Array.from({ length: opts }, (_, k) => 'ABCDE'[k] + ': why ' + k).join(' '), source: 'Src' }, sec, grp, morph: false, extra: null }));

// specs: official totals and times
const T = { frcpath: [125, 180], mrcp1: [200, 360], mrcp2: [200, 360], usmle1: [280, 420], usmle2: [316, 480], usmle3: [232, 360], abh: [240, 480], eha: [100, 150], ebmt: [100, 150] };
for (const [k, [n, min]] of Object.entries(T)) { ok(C.totalOf(C.SPECS[k]) === n, k + ' total ' + C.totalOf(C.SPECS[k])); ok(C.minutesOf(C.SPECS[k]) === min, k + ' minutes ' + C.minutesOf(C.SPECS[k])); }
ok(C.SPECS.usmle1.parts.every(p => p.n === 20 && p.min === 30), 'step1 20 per 30-min block');
ok(C.SPECS.usmle2.parts.length === 16 && C.SPECS.usmle3.parts.length === 12 && C.SPECS.abh.parts.length === 4, 'block counts');
for (const k in C.SPECS) for (const s of C.SPECS[k].src) ok(C.SRC[s] && /^https:\/\//.test(C.SRC[s].url), k + ' source ' + s);

// layParts: full, short last part, fewer parts
let lp = C.layParts(C.SPECS.mrcp1, 200); ok(lp.length === 2 && lp[0].label === 'Paper 1' && lp[1].label === 'Paper 2' && lp[1].from === 100 && lp[1].min === 180, 'mrcp two papers');
lp = C.layParts(C.SPECS.mrcp1, 150); ok(lp[1].n === 50 && lp[1].min === 90 && !lp[1].full, 'short paper 2 time in proportion');
lp = C.layParts(C.SPECS.usmle1, 45); ok(lp.length === 3 && lp[2].n === 5 && lp[2].min === 8 && lp[0].label === 'Block 1' && lp[2].label === 'Block 3', 'step1 45 items -> 3 blocks');
lp = C.layParts(C.SPECS.frcpath, 125); ok(lp.length === 1 && lp[0].label === 'Paper 2' && lp[0].min === 180, 'frcpath one paper');

// buildItems: answer survives shuffling; EBMT shows 4 options; fixed order kept
let items = C.buildItems(C.SPECS.frcpath, mk(30, 'ch', 'G'), rnd);
ok(items.every((it, i) => it.opts[it.key] === 'opt' + i + '-' + (i % 5)), 'key follows shuffled options');
ok(items.some((it, i) => it.opts.join() !== Array.from({ length: 5 }, (_, k) => 'opt' + i + '-' + k).join()), 'options shuffled');
items = C.buildItems(C.SPECS.ebmt, mk(30, 'tx', 'G'), rnd);
ok(items.every((it, i) => it.opts.length === 4 && it.opts[it.key] === 'opt' + i + '-' + (i % 5)), 'ebmt 4 options incl. key');
const fx = [{ q: { stem: 's', options: ['A thing', 'B thing', 'All of the above'], answer: 2 }, sec: 'ch', grp: 'G' }];
items = C.buildItems(C.SPECS.frcpath, fx, rnd); ok(items[0].opts[2] === 'All of the above' && items[0].key === 2, 'fixed order kept');

// run through MRCP: two papers, break, scoring, record
let st = C.newRun({ track: 'mrcp1' }, mk(200, 'mrcp1', 'MRCP Part 1'), 1000, rnd);
ok(st.phase === 'intro' && st.parts.length === 2, 'intro');
C.act(st, 'start', {}, 2000); ok(st.phase === 'run' && st.deadline === 2000 + 180 * 60000 && st.idx === 0, 'paper 1 started 3h');
C.act(st, 'pick', { k: st.items[0].key }, 2001); C.act(st, 'next', {}, 2002); C.act(st, 'pick', { k: (st.items[1].key + 1) % 5 }, 2003); C.act(st, 'flag', {}, 2004);
ok(st.flag[1] === 1 && st.ans[1] != null, 'flag and answer');
C.act(st, 'go', { i: 150 }, 2005); ok(st.idx === 1, 'cannot jump to paper 2');
C.act(st, 'review', {}, 2006); ok(st.phase === 'review', 'review screen');
let html = C.renderHTML(st); ok(html.includes('2 answered') && html.includes('98 unanswered') && html.includes('1 flagged'), 'review counts');
C.act(st, 'goflag', {}, 2007); ok(st.phase === 'run' && st.idx === 1, 'review flagged jumps');
C.act(st, 'submit', {}, 3000); ok(st.phase === 'break' && st.part === 1, 'break after paper 1');
C.act(st, 'start', {}, 4000); ok(st.idx === 100 && st.deadline === 4000 + 180 * 60000, 'paper 2 starts at its first question');
C.act(st, 'prev', {}, 4001); ok(st.idx === 100, 'cannot go back into paper 1');
C.act(st, 'pick', { k: st.items[100].key }, 4002);
C.act(st, 'timeup', {}, 9e9); ok(st.phase === 'done' && st.closedBy[1] === 'time', 'time up ends the last paper');
let s = C.score(st); ok(s.right === 2 && s.total === 200 && s.parts.length === 2, 'score 2/200 ' + s.right + '/' + s.total);
let rec = C.record(st, 5); ok(rec.scope === 'mrcp1' && rec.title === 'MRCP(UK) Part 1 mock (2 of 2 papers)' && rec.by['MRCP Part 1'][0] === 2 && rec.sec.mrcp1[1] === 200, 'record');
html = C.renderHTML(st); ok(html.includes('MRCP(UK) Part 1 mock: 2 of 200 (1%)') && html.includes('(time ran out)'), 'result page');
st.ui.filter = 'flag'; html = C.renderHTML(st); ok((html.match(/class="hxs-ri /g) || []).length === 1, 'filter flagged');

// end early after block 1 of USMLE: only block 1 scored; break overrun deducted
st = C.newRun({ track: 'usmle1' }, mk(60, 'ug', 'Step 1'), 0, rnd);
C.act(st, 'start', {}, 0); for (let i = 0; i < 20; i++) { st.idx = i; C.act(st, 'pick', { k: st.items[i].key }, 1); }
C.act(st, 'submit', {}, 10); ok(st.phase === 'break' && st.breakLeft === 55 * 60000, 'step1 break pool 55 min');
C.act(st, 'start', {}, 10 + 60 * 60000); ok(st.breakLeft === 0 && st.deadline === 10 + 60 * 60000 + 25 * 60000, '5 min overrun taken from block 2');
st.phase = 'break'; st.part = 2; st.breakAt = 1; C.act(st, 'endexam', {}, 2);
s = C.score(st); ok(s.total === 40 && s.right === 20, 'ended early: sat blocks only ' + s.right + '/' + s.total);

// rendering per platform
for (const k of Object.keys(C.SPECS)) {
  const r = C.newRun({ track: k }, mk(30, 'ch', 'G'), 0, rnd); C.act(r, 'start', {}, 0);
  const h = C.renderHTML(r);
  ok(h.includes('hxs-' + C.SPECS[k].platform) && h.includes('data-act="pick"') && h.includes('data-clock'), k + ' renders run screen');
  ok(/data-act="strike"/.test(h) === !!C.SPECS[k].tools.strike, k + ' strike tool as specified');
  ok(/data-p="calc"/.test(h) === !!C.SPECS[k].tools.calc, k + ' calculator as specified');
  ok(/data-p="labs"/.test(h) === !!C.SPECS[k].tools.labs, k + ' lab values as specified');
}
let r = C.newRun({ track: 'usmle1' }, mk(5, 'ug', 'G'), 0, rnd); C.act(r, 'start', {}, 0); ok(C.renderHTML(r).includes('Item 1 of 5') && C.renderHTML(r).includes('End Block'), 'nbme wording');
r.ui.panel = 'labs'; ok(C.renderHTML(r).includes('Hemoglobin'), 'lab panel');
r = C.newRun({ track: 'frcpath' }, mk(5, 'ch', 'G'), 0, rnd); C.act(r, 'start', {}, 0); ok(C.renderHTML(r).includes('Submit paper') && C.renderHTML(r).includes('&times;'), 'risr wording');

// escaping and highlights
r.items[0].stem = '<img src=x onerror=alert(1)> Hb 7'; r.hl[0] = [[0, 4]];
html = C.renderHTML(r); ok(!html.includes('<img src=x') && html.includes('&lt;img'), 'stem escaped');
ok(JSON.stringify(C.addRange([[0, 3], [8, 10]], 2, 9)) === '[[0,10]]', 'ranges merge');
ok(C.stemHTML('abcdef', [[1, 3]]) === 'a<mark class="hxs-hl">bc</mark>def', 'stem highlight');

// distractor explanations follow the shuffled letters
r = C.newRun({ track: 'eha' }, mk(3, 'ch', 'G'), 0, rnd); r.sat = [0]; r.phase = 'done';
html = C.renderHTML(r); const it = r.items[0]; const letter = String.fromCharCode(65 + it.map.indexOf(0));
ok(html.includes('<b>' + letter + '.</b> why 0'), 'distractor letter remapped');

// calculator
C.calcState.d = '0'; C.calcState.acc = null; C.calcState.op = null; C.calcState.fresh = true;
['1', '2', '+', '3', '*', '2', '='].forEach(k => C.calcKey(k)); ok(C.calcState.d === '30', 'calc chain (12+3)*2 = ' + C.calcState.d);
['C', '1', '/', '0', '='].forEach(k => C.calcKey(k)); ok(C.calcState.d === 'Error', 'divide by zero');

// hub override: same object back for same input, facts and sources
const base = { id: 'mrcp1', name: 'MRCP Part 1', mock: { count: 100, minutes: 150 }, verified: [n => 'Pool ' + n, 'old'], unverified: ['old'], src: [] };
const o1 = C.trackOverride(base), o2 = C.trackOverride(base);
ok(o1 === o2 && o1.mock.count === 200 && o1.mock.minutes === 360 && o1.sim === 'mrcp1', 'override cached and sized');
ok(typeof o1.verified[0] === 'function' && o1.verified.length === 1 + C.SPECS.mrcp1.facts.length && !o1.verified.includes('old'), 'pool line kept, facts replaced');
ok(o1.src[0].url.includes('thefederation.uk') && o1.simLine.startsWith('. Real format: 2 papers of 100 questions, 3 hours each'), 'sources and line');
ok(C.trackOverride({ id: 'zzz' }).id === 'zzz', 'unknown track untouched');
console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);

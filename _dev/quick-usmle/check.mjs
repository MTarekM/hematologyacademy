// node _dev/quick-usmle/check.mjs — runs the Quick test's spliced pool, filter and label code,
// cut from the served chunk, on made-up items.
import fs from 'fs';
const v = JSON.parse(fs.readFileSync('version.json', 'utf8'));
const entry = fs.readFileSync(v.entry, 'utf8');
const chunk = fs.readFileSync('assets/' + entry.match(/app-[0-9a-f]{16}\.js/)[0], 'utf8');
let pass = 0, fail = 0; const ok = (c, m) => { c ? pass++ : (fail++, console.log('FAIL', m)); };
const cut = (a, b) => { const i = chunk.indexOf(a); const j = chunk.indexOf(b, i); if (i < 0 || j < 0) throw new Error('not found ' + a); return chunk.slice(i, j); };
const mExpr = cut('m=(0,p.useMemo)(()=>__dk?', ',[h,k]=');          // m and __rc memos
const filt = cut('ie=(0,p.useMemo)(()=>m.filter(q=>', '&&(z==="both"'); // section part of the filter
const lab = cut('E=_=>_.title?', ', ${_.orig}');
const labJ = cut('j=y=>y.title?', ',O=(0,p.useMemo)');
const chips = cut('q(L==="ug","USMLE Step 1 only"', 'q(L==="both","Both"');
const mk = (sec, n) => Array.from({ length: n }, (_, i) => ({ sec, q: { stem: sec + i } }));
const r = [...mk('tx', 3), ...mk('ch', 4), ...mk('ug', 5), ...mk('usmle2', 6)];
const c = mk('mrcp1', 2);
const dk = [...mk('usmle2', 9), ...mk('usmle3', 7), ...mk('mrcp1', 8), ...mk('mrcp2', 4)];
const run = (__dk, L) => new Function('p', 'r', 'c', '__dk', 'L', 'let ' + mExpr + ';let ' + filt + '));return {m,__rc,ie};')({ useMemo: f => f() }, r, c, __dk, L);
let o = run(dk, 'usmle3'); ok(o.ie.length === 7 && o.ie.every(x => x.sec === 'usmle3'), 'Step 3 only: 7 deck items');
o = run(dk, 'usmle2'); ok(o.ie.length === 6 && o.ie.every(x => r.includes(x)), 'Step 2 CK only: the 6 pool items, deck copies not added');
o = run(dk, 'mrcp1'); ok(o.ie.length === 10, 'MRCP Part 1: 8 deck + 2 mock items');
o = run(dk, 'both'); ok(o.ie.length === r.length + c.length, 'Both = pool + mock items, as before z1082');
o = run(null, 'usmle3'); ok(o.ie.length === 0, 'Step 3 before the deck loads: none yet');
o = run(dk, 'ug'); ok(o.ie.length === 5, 'Step 1 unchanged');
const E = new Function('return ' + lab.slice(2) + ', ${_.orig}, ${_.morph?"with":"no"} morphology`')();
ok(E({ scope: 'usmle3', orig: 'both', morph: false }).startsWith('USMLE Step 3,'), 'history label Step 3');
ok(E({ scope: 'usmle2', orig: 'both', morph: true }).startsWith('USMLE Step 2 CK,'), 'history label Step 2 CK');
const J = new Function('return ' + labJ.slice(2))();
ok(J({ scope: 'usmle3' }) === 'USMLE Step 3' && J({ scope: 'tx' }) === 'Transplant', 'progress label');
ok(chips.includes('"USMLE Step 2 CK only"') && chips.includes('"USMLE Step 3 only"') && chips.indexOf('Step 2 CK') > chips.indexOf('MRCP Part 2'), 'chips after MRCP Part 2');
ok(chunk.includes('/^(mrcp|usmle[23])/.test(L)&&!__dk?"Loading these questions... "') && chunk.includes('!__dk&&/^(mrcp|usmle[23])/.test(L)&&window.__haLoadDeck'), 'deck loads for Step 2 CK and 3');
const kExpr = cut('k=(0,p.useMemo)(()=>(o?a.concat(', '.filter(H=>');
const hub = (a, o) => new Function('p', 'a', 'o', 'return ' + kExpr.slice(2) + ')')({ useMemo: f => f() }, a, o);
let k = hub([...r, ...dk.filter(x => x.sec !== 'usmle2')], dk); ok(k.length === r.length + 7 + 8 + 4, 'hub pool: no doubles when the Quick test already added deck items');
k = hub(r, dk); ok(k.filter(x => x.sec === 'usmle2').length === 6 && k.filter(x => x.sec === 'usmle3').length === 7, 'hub pool: Step 2 CK from the bank once, Step 3 from the deck');
k = hub(r, null); ok(k.length === r.length, 'hub pool before the deck loads');
console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);

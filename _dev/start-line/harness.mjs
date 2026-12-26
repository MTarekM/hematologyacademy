// node _dev/start-line/harness.mjs assets/app-<hash>.js
// Parses the chunk as a module, lifts __haNoDate and __haStartLine, and checks the Start Here
// line and the undated MD tab names.
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire('/opt/node22/lib/node_modules/');
const acorn = require('/opt/node-tools/node_modules/acorn');
const src = fs.readFileSync(process.argv[2], 'utf8');
const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module' });
const got = {};
const store = {}; globalThis.localStorage = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } };
for (const n of ast.body) if (n.type === 'FunctionDeclaration' && /^__ha(NoDate|StartLine)$/.test(n.id.name)) got[n.id.name] = src.slice(n.start, n.end);
const { __haNoDate, __haStartLine } = new Function(got.__haNoDate + got.__haStartLine + 'return{__haNoDate,__haStartLine}')();
let bad = 0; const eq = (a, b, m) => { if (a !== b) { bad++; console.log('FAIL', m, JSON.stringify(a)); } else console.log('ok  ', m, '->', JSON.stringify(a)); };
eq(__haNoDate('MD2 questions, 12,000, as of 19 December'), 'MD2 questions, 12,000', 'MD2 tile');
eq(__haNoDate('MD1 questions, 11,146, as of 19 December'), 'MD1 questions, 11,146', 'MD1 tile');
eq(__haNoDate('My own tab'), 'My own tab', 'plain tab untouched');
eq(__haNoDate('Notes as of today'), 'Notes as of today', 'non-date tail untouched');
const pool = []; const add = (sec, n) => { for (let i = 0; i < n; i++) pool.push({ sec }); };
add('ch', 30000); add('tx', 6000); add('ug', 6079);
eq(__haStartLine(pool, 0, 0), '… questions. Answers show right away.', 'before the pool counts');
eq(__haStartLine(pool, 42079, 0), (42079 + 8779 + 2996 + 1925).toLocaleString() + ' questions across clinical hematology, transplant, MRCP and all three USMLE Steps, morphology included. Answers show right away.', 'MRCP not loaded yet: served count');
eq(__haStartLine(pool, 42079, 8779), (42079 + 8779 + 2996 + 1925).toLocaleString() + ' questions across clinical hematology, transplant, MRCP and all three USMLE Steps, morphology included. Answers show right away.', 'MRCP loaded');
eq(store['ha.mrcpN'], '8779', 'loaded MRCP count remembered');
eq(__haStartLine(pool, 42079, 0), (42079 + 8779 + 2996 + 1925).toLocaleString() + ' questions across clinical hematology, transplant, MRCP and all three USMLE Steps, morphology included. Answers show right away.', 'next open uses remembered count');
store['ha.mrcpN'] = '9100';
eq(__haStartLine(pool, 42079, 0).startsWith((42079 + 9100 + 2996 + 1925).toLocaleString()), true, 'remembered larger count after new batches');
add('usmle2', 2996);
eq(__haStartLine(pool, 45075, 8779), (45075 + 8779 + 1925).toLocaleString() + ' questions across clinical hematology, transplant, MRCP and all three USMLE Steps, morphology included. Answers show right away.', 'Step 2 CK already in pool not double counted');
for (const k of ['children:[__haStartLine(f,Z,__mrv)]', '[__mrv,__smrv]=(0,p.useState)(0)', 'label:__haNoDate(T.name)', 'label:__haNoDate(R.name)'])
  eq(src.split(k).length - 1, 1, 'wired once: ' + k.slice(0, 40));
eq(src.includes('", as of "+P'), false, 'push no longer adds a date');
process.exit(bad ? 1 : 0);

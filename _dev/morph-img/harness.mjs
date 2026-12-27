// node _dev/morph-img/harness.mjs assets/app-<hash>.js : the picture is found when the store arrives after start-up
import fs from 'fs'; import { createRequire } from 'module';
const require = createRequire('/opt/node22/lib/node_modules/'); const acorn = require('/opt/node-tools/node_modules/acorn');
const src = fs.readFileSync(process.argv[2], 'utf8'); const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'module' });
const got = {}; for (const n of ast.body) if (n.type === 'FunctionDeclaration' && ['__haMorphSrc', '__HaMorphImg'].includes(n.id.name)) got[n.id.name] = src.slice(n.start, n.end);
let fail = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail++; };
ok(Object.keys(got).length === 2, 'helpers present');
ok(src.includes('o(B2(),"ch","Morphology",!0,l=>(0,e.jsx)(__HaMorphImg,{k:l.image}))'), 'Morphology source uses the draw-time picture');
const window = { __D: { 'morph/images': { morphImages: {} }, 'morph/deck': { deckMorphImages: {} }, 'morph/deck2': { deck2Images: {} } } };
const T2 = { ...window.__D['morph/images'].morphImages };   // the start-up copy, empty
const f = new Function('window', 'T2', got.__haMorphSrc + 'return __haMorphSrc;')(window, T2);
ok(f('tear') === null, 'no picture before the store arrives');
window.__D['morph/images'] = { morphImages: { tear: { src: 'data:image/jpeg;base64,AAA' } } };
window.__D['morph/deck2'] = { deck2Images: { deck991: { src: 'data:image/jpeg;base64,BBB' } } };
ok(f('tear') === 'data:image/jpeg;base64,AAA' && f('deck991') === 'data:image/jpeg;base64,BBB', 'picture found once the store arrives later');
const g = new Function('window', 'T2', got.__haMorphSrc + 'return __haMorphSrc;')({ __D: {} }, { sickle: { src: 'x' } });
ok(g('sickle') === 'x', 'start-up copy still used when present');
ok(/__HaMorphImg[^]{0,400}addEventListener\("qb-packs"/.test(got.__HaMorphImg), 'card redraws when packs arrive');
console.log(fail ? fail + ' FAILED' : 'all passed'); process.exit(fail ? 1 : 0);

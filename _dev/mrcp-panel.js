#!/usr/bin/env node
/**
 * mrcp-panel.js - assertions for the MRCP panel's three subtabs (Part 1, Part 2,
 * PACES) after PACES stopped being rendered unconditionally at the top.
 *
 * A10  exactly one PacesPanel render in the chunk, and it sits behind the
 *      `part==='paces'` ternary (no unconditional render left)
 * A11  the subtab row caption is 'MRCP' and no 'MRCP parts' caption remains
 * A12  the part filter and the p1/p2 counts are untouched, and a third count p3
 *      for the PACES pages exists
 * A13  the MrcpPanel body extracts cleanly by brace matching
 * B1   default subtab renders the bank flow and no PacesPanel
 * B2   three subtab buttons read Part 1, Part 2, PACES
 * B3   the PACES subtab renders PacesPanel and not the bank flow
 * B4   switching back to Part 2 drops PacesPanel and restores the bank flow
 * B5   the PACES subtab label carries the real page count from the payload
 *
 * The behavioural half runs the chunk's own MrcpPanel function in a stub React
 * runtime (useState/useEffect only) against the real payload, so it exercises
 * the real branch, not a copy.
 *
 * Usage: node mrcp-panel.js --chunk App-*.js --lectures payload.json
 */
const fs = require('fs');
const a = process.argv.slice(2);
let chunk = null, lec = null;
for (let i = 0; i < a.length; i++) {
  if (a[i] === '--chunk') chunk = a[++i];
  else if (a[i] === '--lectures') lec = a[++i];
}
if (!chunk || !lec) { console.error('need --chunk and --lectures'); process.exit(2); }
const src = fs.readFileSync(chunk, 'utf8');
const L = JSON.parse(fs.readFileSync(lec, 'utf8'));
let fail = 0;
const say = (ok, id, msg) => { console.log((ok ? 'PASS ' : 'FAIL ') + id + '  ' + msg); if (!ok) fail++; };

// ---------- A10 ----------
const renders = src.split('(0,L.jsx)(PacesPanel,{})').length - 1;
const guarded = src.split("part==='paces'?(0,L.jsx)(PacesPanel,{})").length - 1;
say(renders === 1 && guarded === 1, 'A10',
  'PacesPanel renders ' + renders + ', behind the paces ternary ' + guarded);

// ---------- A11 ----------
const cap = /children:'MRCP'\}/.test(src);
const oldCap = src.split("'MRCP parts'").length - 1;
say(cap && oldCap === 0, 'A11',
  "subtab caption 'MRCP' " + (cap ? 'present' : 'MISSING') + ", 'MRCP parts' occurrences " + oldCap);

// ---------- A12 ----------
const filt = src.split('Number(x.part)===part').length - 1;
const counts = /let p1=all\.filter\(x=>Number\(x\.part\)===1\)\.length,p2=all\.filter\(x=>Number\(x\.part\)===2\)\.length,p3=/.test(src);
say(filt === 1 && counts, 'A12',
  'part filter ' + filt + ', p1/p2/p3 counts ' + (counts ? 'present' : 'MISSING'));

// ---------- A13 ----------
const start = src.indexOf('function MrcpPanel(){');
if (start < 0) { console.log('FAIL A13  MrcpPanel not found'); process.exit(1); }
let i = src.indexOf('{', start), depth = 0, end = -1;
for (let j = i; j < src.length; j++) {
  const c = src[j];
  if (c === '{') depth++;
  else if (c === '}') { depth--; if (depth === 0) { end = j + 1; break; } }
}
const fnSrc = src.slice(start, end);
say(fnSrc.length > 500 && fnSrc.trimEnd().endsWith('}'), 'A13',
  'MrcpPanel body extracted by brace matching, ' + fnSrc.length + ' chars');

// ---------- A14 ----------
const navNew = src.split('label:`MRCP Parts 1, 2 and PACES`').length - 1;
const navOld = src.split('MRCP Parts 1 and 2').length - 1;
say(navNew === 1 && navOld === 0, 'A14',
  'sidebar MRCP source label names the same three tabs: new ' + navNew + ', old ' + navOld);

// ---------- behavioural harness ----------
const factory = new Function('w', 'L', 'is', 'nr', 'or', 'lr', 'sr', 'cr', 'xn', 'PkQ', 'HCard', 'Il', 'PacesPanel', 'js',
  fnSrc + '; return MrcpPanel;');
const store = [];
let idx = 0, effects = [], ranEffects = false;
const w = {
  useState(init) { const k = idx++; if (!(k in store)) store[k] = init; return [store[k], v => { store[k] = v; }]; },
  useEffect(fn) { effects.push(fn); },
};
const mk = (type, props) => ({ type, props: props || {} });
const Lstub = { jsx: mk, jsxs: mk, Fragment: 'Fragment' };
const items = [
  { id: 'q1', part: 1, style: 'pastest', system: 'A' },
  { id: 'q2', part: 1, style: 'pastest', system: 'B' },
  { id: 'q3', part: 2, style: 'pastest', system: 'C' },
];
const PacesStub = props => mk('PacesPanel', props);
const MrcpPanel = factory(w, Lstub, () => Promise.resolve(items), () => ({}), () => ({}),
  () => true, () => true, () => '', () => '', it => it, props => mk('HCard', props),
  props => mk('Il', props), PacesStub, L);

const text = n => {
  if (n == null) return '';
  if (typeof n === 'string' || typeof n === 'number') return String(n);
  if (Array.isArray(n)) return n.map(text).join('');
  if (n.props) return text(n.props.children);
  return '';
};
const walk = (n, out = []) => {
  if (n == null) return out;
  if (Array.isArray(n)) { n.forEach(x => walk(x, out)); return out; }
  if (typeof n !== 'object') return out;
  out.push(n);
  if (n.props) walk(n.props.children, out);
  return out;
};
const count = (tree, type) => walk(tree).filter(x => x.type === type).length;
const pacesIn = tree => walk(tree).filter(x => x.type === PacesStub).length;
const buttons = tree => walk(tree).filter(x => x.type === 'button');
const byLabel = (tree, label) => buttons(tree).find(b => text(b).startsWith(label));
const render = () => { idx = 0; effects = []; return MrcpPanel(); };
const BANK = /Pick a part, then a bank type/;

(async () => {
  render();
  if (!ranEffects) { ranEffects = true; effects.forEach(f => f()); }
  await new Promise(r => setTimeout(r, 0));
  const tree = render();

  const h3 = walk(tree).find(x => x.type === 'h3');
  say(pacesIn(tree) === 0 && BANK.test(text(tree)), 'B1',
    'default subtab: bank flow present, PacesPanel ' + pacesIn(tree) +
    ', heading ' + JSON.stringify(text(h3)));

  const labels = buttons(tree).map(b => text(b).replace(/\s+/g, ' ').trim());
  const subs = ['Part 1', 'Part 2', 'PACES'].filter(l => labels.some(x => x.startsWith(l)));
  say(subs.length === 3, 'B2', 'subtab row: ' + JSON.stringify(labels));

  const pBtn = byLabel(tree, 'PACES');
  if (pBtn && pBtn.props.onClick) pBtn.props.onClick();
  const paced = render();
  say(pacesIn(paced) === 1 && !BANK.test(text(paced)), 'B3',
    'PACES subtab: PacesPanel ' + pacesIn(paced) + ', bank flow ' +
    (BANK.test(text(paced)) ? 'STILL SHOWN' : 'hidden'));

  const p2Btn = byLabel(paced, 'Part 2');
  if (p2Btn && p2Btn.props.onClick) p2Btn.props.onClick();
  const back = render();
  const h3b = walk(back).find(x => x.type === 'h3');
  say(pacesIn(back) === 0 && /Part 2: 1 questions/.test(text(h3b)), 'B4',
    'back to Part 2: PacesPanel ' + pacesIn(back) +
    ', heading ' + JSON.stringify(text(h3b)));

  const pacesPages = L.filter(x => x && x.grp === 'PACES').length;
  const p3Btn = byLabel(render(), 'PACES');
  const p3Text = p3Btn ? text(p3Btn) : '';
  say(p3Text.includes(pacesPages + ' pages'), 'B5',
    'PACES label ' + JSON.stringify(p3Text) + ' vs payload pages ' + pacesPages);

  console.log(fail === 0 ? 'MRCP PANEL PASS' : 'MRCP PANEL FAIL (' + fail + ')');
  process.exit(fail === 0 ? 0 : 1);
})();

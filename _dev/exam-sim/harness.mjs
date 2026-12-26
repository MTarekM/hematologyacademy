// node _dev/exam-sim/harness.mjs — runs exam-sim.js's browser glue against a tiny fake DOM
// (no network, no real browser): open, start, answer, flag, review, submit, save, resume.
import fs from 'fs';
import vm from 'vm';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };

// ---- tiny DOM ----
const VOID = new Set(['input', 'br', 'img', 'hr', 'meta', 'link']);
const decode = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&times;/g, '×').replace(/&#9776;/g, '☰').replace(/&#9664;/g, '◀').replace(/&#9654;/g, '▶').replace(/&amp;/g, '&');
class Node_ { constructor() { this.parentNode = null; this.children = []; } }
class Text_ extends Node_ { constructor(t) { super(); this.nodeValue = t; this.nodeType = 3; } get textContent() { return this.nodeValue; } }
class El extends Node_ {
  constructor(tag) { super(); this.tagName = tag.toUpperCase(); this.attrs = {}; this.nodeType = 1; this.style = {}; this.listeners = {}; this.value = ''; this.scrollTop = 0; }
  get type() { return this.attrs.type; } set type(v) { this.attrs.type = v; } get checked() { return 'checked' in this.attrs; } get disabled() { return 'disabled' in this.attrs; }
  get id() { return this.attrs.id || ''; } set id(v) { this.attrs.id = v; }
  get className() { return this.attrs.class || ''; } set className(v) { this.attrs.class = v; }
  get classList() { const el = this; return { contains: c => el.className.split(/\s+/).includes(c), toggle: (c, on) => { const s = new Set(el.className.split(/\s+/).filter(Boolean)); (on === undefined ? !s.has(c) : on) ? s.add(c) : s.delete(c); el.className = [...s].join(' '); } }; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; } setAttribute(k, v) { this.attrs[k] = String(v); } hasAttribute(k) { return k in this.attrs; }
  appendChild(c) { if (c.parentNode) c.parentNode.children.splice(c.parentNode.children.indexOf(c), 1); c.parentNode = this; this.children.push(c); return c; }
  remove() { if (this.parentNode) { this.parentNode.children.splice(this.parentNode.children.indexOf(this), 1); this.parentNode = null; } }
  get textContent() { return this.children.map(c => c.textContent).join(''); }
  set textContent(t) { this.children = []; this.appendChild(new Text_(String(t))); }
  set innerHTML(h) { this.children = []; parseInto(this, h); if (this.tagName === 'TEXTAREA') this.value = this.textContent; }
  get innerHTML() { return ''; }
  addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); }
  removeEventListener() { }
  contains(n) { while (n) { if (n === this) return true; n = n.parentNode; } return false; }
  matches(sel) { return sel.split(',').some(s => matchOne(this, s.trim())); }
  closest(sel) { let n = this; while (n && n.nodeType === 1) { if (n.matches(sel)) return n; n = n.parentNode; } return null; }
  querySelectorAll(sel) { const out = []; const walk = n => { for (const c of n.children) if (c.nodeType === 1) { if (c.matches(sel)) out.push(c); walk(c); } }; walk(this); return out; }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}
function matchOne(el, s) {
  let m; if (/^(\[[^\]]+\])+$/.test(s)) return s.match(/\[[^\]]+\]/g).every(p => { const q = p.match(/^\[([\w-]+)(?:="([^"]*)")?\]$/); return q[2] === undefined ? el.hasAttribute(q[1]) : el.getAttribute(q[1]) === q[2]; });
  if ((m = s.match(/^([a-z]*)\.([\w-]+)(\[([\w-]+)\])?$/))) return (!m[1] || el.tagName === m[1].toUpperCase()) && el.classList.contains(m[2]) && (!m[4] || el.hasAttribute(m[4]));
  if ((m = s.match(/^\.([\w-]+)$/))) return el.classList.contains(m[1]);
  return el.tagName === s.toUpperCase();
}
function parseInto(root, h) {
  const re = /<\/?([a-zA-Z0-9]+)((?:\s+[\w-]+(?:="[^"]*")?)*)\s*\/?>|([^<]+)/g; let m, cur = root;
  while ((m = re.exec(h))) {
    if (m[3] !== undefined) { cur.appendChild(new Text_(decode(m[3]))); continue; }
    const tag = m[1].toLowerCase();
    if (m[0].startsWith('</')) { if (cur.tagName === tag.toUpperCase()) cur = cur.parentNode; else throw new Error('bad nesting: </' + tag + '> in ' + cur.tagName); continue; }
    const el = new El(tag); const ar = /([\w-]+)(?:="([^"]*)")?/g; let a;
    while ((a = ar.exec(m[2]))) el.attrs[a[1]] = a[2] === undefined ? '' : decode(a[2]);
    cur.appendChild(el); if (!VOID.has(tag)) cur = el;
  }
  if (cur !== root) throw new Error('unclosed ' + cur.tagName);
}
function fire(el, type, extra) { const ev = Object.assign({ type, target: el, preventDefault() { }, stopPropagation() { this.stopped = true; } }, extra || {}); let n = el; while (n) { for (const f of (n.listeners && n.listeners[type]) || []) f(ev); if (ev.stopped) break; n = n.parentNode; } if (type !== 'keydown') for (const f of doc.listeners[type] || []) if (!el.contains || true) { } return ev; }

const store = {};
const localStorage = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } };
const body = new El('body'), head = new El('head'), html = new El('html'); html.style.overflow = '';
const doc = { readyState: 'complete', body, head, documentElement: html, listeners: {}, createElement: t => new El(t), addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); }, removeEventListener(t, f) { this.listeners[t] = (this.listeners[t] || []).filter(x => x !== f); }, querySelector: s => body.querySelector(s) };
let confirms = [];
const win = { document: doc, localStorage, performance: { getEntriesByType: () => [] }, confirm: m => { confirms.push(m); return true; }, console, setInterval: () => 1, clearInterval: () => { }, setTimeout: f => 0, getSelection: () => null, location: { href: 'https://x/' }, URL };
win.window = win;
const ctx = vm.createContext(Object.assign(win, { Date, Math, JSON, Promise, Object, Array, String, Number, Error, isFinite, parseFloat }));
vm.runInContext(fs.readFileSync(new URL('./exam-sim.js', import.meta.url), 'utf8'), ctx);

ok(typeof win.__haExamSim === 'function' && typeof win.__haExamTrack === 'function' && typeof win.__haLoadDeck === 'function', 'hooks installed');
ok(head.children.some(c => c.tagName === 'STYLE'), 'style added');
ok(win.__haExamSim({ track: 'nope' }, [{}], () => { }) === false, 'unknown track falls back to the app runner');
ok(win.__haExamSim({ track: 'frcpath' }, [], () => { }) === false, 'empty selection falls back');

const mk = (n, sec, grp, img) => Array.from({ length: n }, (_, i) => ({ q: { stem: 'Stem ' + i, ask: 'Best answer?', options: ['a' + i, 'b' + i, 'c' + i, 'd' + i, 'e' + i], answer: 1, rationale: 'R' + i, distractors: '', source: 'S' }, sec, grp, morph: !!img, extra: img && i === 0 ? { fake: 'react element' } : null }));
const saved = [];
const host = () => body.querySelector('[id="ha-exam-sim"]');
const click = sel => { const el = host().querySelector(sel); if (!el) throw new Error('no ' + sel); fire(el, 'click'); };

// ---- MRCP Part 1, two papers of 3 items each (short pool) ----
ok(win.__haExamSim({ track: 'mrcp1' }, mk(200, 'mrcp1', 'MRCP Part 1', true), r => saved.push(r)) === true, 'mrcp1 opens in the simulator');
ok(!!host() && html.style.overflow === 'hidden', 'overlay mounted, page scroll locked');
ok(host().textContent.includes('MRCP(UK) Part 1') && host().textContent.includes('200 questions in 2 papers'), 'intro');
click('[data-act="start"]');
ok(host().textContent.includes('Question 1 of 100') && host().querySelector('.hxs-surpass'), 'surpass run screen');
ok(host().querySelector('[data-img="0"]') && host().textContent.includes('image'), 'image slot for an item with a figure');
fire(host().querySelectorAll('[data-act="pick"]')[2], 'click');
let st = JSON.parse(store['ha-exam-sim-v1']); ok(st.ans['0'] === 2, 'answer saved to device');
click('[data-act="flag"]'); click('[data-act="next"]');
ok(host().textContent.includes('Question 2 of 100'), 'next');
click('[data-act="review"]'); ok(host().textContent.includes('1 answered') && host().textContent.includes('99 unanswered') && host().textContent.includes('1 flagged'), 'review screen counts');
click('[data-act="submit"]'); ok(confirms.pop().includes('99 question(s) are unanswered'), 'submit asks, naming unanswered');
ok(host().textContent.includes('Paper 1 submitted') && host().textContent.includes('Next: Paper 2'), 'between papers');
click('[data-act="start"]'); ok(host().textContent.includes('Question 1 of 100') && host().textContent.includes('Paper 2 of 2'), 'paper 2');
const it3 = JSON.parse(store['ha-exam-sim-v1']).items[100];
fire(host().querySelectorAll('[data-act="pick"]')[it3.key], 'click');
click('[data-act="review"]'); click('[data-act="submit"]');
ok(saved.length === 1 && saved[0].total === 200 && saved[0].scope === 'mrcp1' && saved[0].title.startsWith('MRCP(UK) Part 1 mock'), 'result saved through the app callback');
ok(!('ha-exam-sim-v1' in store), 'finished mock cleared from the device');
ok(host().textContent.includes('MRCP(UK) Part 1 mock: '), 'result page');
click('[data-act="filter"][data-f="wrong"]');
click('[data-act="quit"]'); ok(!host() && html.style.overflow === '', 'closed, scroll restored');

// ---- USMLE: keyboard, mark checkbox, calculator, labs, notes; leave and resume ----
win.__haExamSim({ track: 'usmle1' }, mk(25, 'ug', 'Step 1'), r => saved.push(r));
click('[data-act="start"]');
ok(host().textContent.includes('Item 1 of 20') && host().textContent.includes('Block 1 of 2'), 'nbme block header');
for (const f of doc.listeners.keydown) f({ key: 'c', target: body, preventDefault() { } });
ok(JSON.parse(store['ha-exam-sim-v1']).ans['0'] === 2, 'letter key answers');
for (const f of doc.listeners.keydown) f({ key: 'ArrowRight', target: body, preventDefault() { } });
ok(host().textContent.includes('Item 2 of 20'), 'arrow key moves');
const mark = host().querySelector('input'); fire(mark, 'change'); ok(JSON.parse(store['ha-exam-sim-v1']).flag['1'] === 1, 'Mark checkbox flags');
click('[data-act="panel"][data-p="calc"]'); ['7', '*', '6', '='].forEach(k => fire(host().querySelector('[data-act="calc"][data-k="' + k + '"]'), 'click'));
ok(host().querySelector('[data-calc-display]').textContent === '42', 'calculator 7x6');
click('[data-act="panel"][data-p="labs"]'); ok(host().textContent.includes('Platelet count'), 'lab values');
click('[data-act="panel"][data-p="notes"]'); const ta = host().querySelector('textarea'); ta.value = 'think TTP'; fire(ta, 'input');
ok(JSON.parse(store['ha-exam-sim-v1']).notes['1'] === 'think TTP', 'notes kept');
click('[data-act="review"]'); click('[data-act="quit"]');
ok(confirms.pop().includes('stays saved') && !host(), 'leave keeps the mock');
const pill = body.querySelector('.hxs-pill'); ok(pill && pill.textContent.includes('USMLE Step 1'), 'resume button shown');
fire(pill, 'click'); ok(host() && host().textContent.includes('Review: Block 1'), 'resumed where left');
click('[data-act="back"]'); click('[data-act="endpart"]'); click('[data-act="submit"]');
ok(host().textContent.includes('Break time remaining') && host().textContent.includes('55-minute'), 'break pool shown');
click('[data-act="endexam"]'); ok(confirms.pop().includes('Only the 1'), 'end exam asks');
ok(saved.length === 2 && saved[1].total === 20, 'early end saves the sat block only (20)');
click('[data-act="quit"]');

// ---- resumed after a reload (no app callback): result waits, then is handed over ----
win.__haExamSim({ track: 'eha' }, mk(2, 'ch', 'G'), r => saved.push(r)); click('[data-act="start"]');
const snap = store['ha-exam-sim-v1'];
click('[data-act="review"]'); click('[data-act="quit"]');
// simulate a fresh page: drop in-memory state by re-running the script in a new context
const store2 = { 'ha-exam-sim-v1': snap }; const body2 = new El('body'); const doc2 = Object.assign({}, doc, { body: body2, head: new El('head'), listeners: {} });
const win2 = Object.assign({}, win, { document: doc2, localStorage: { getItem: k => (k in store2 ? store2[k] : null), setItem: (k, v) => { store2[k] = String(v); }, removeItem: k => { delete store2[k]; } } }); win2.window = win2; delete win2.__haExamSimLoaded;
const ctx2 = vm.createContext(win2); vm.runInContext(fs.readFileSync(new URL('./exam-sim.js', import.meta.url), 'utf8'), ctx2);
const pill2 = body2.querySelector('.hxs-pill'); ok(!!pill2, 'resume button after reload');
fire(pill2, 'click'); const h2 = body2.querySelector('[id="ha-exam-sim"]');
fire(h2.querySelector('[data-act="review"]'), 'click'); fire(h2.querySelector('[data-act="submit"]'), 'click');
const pend = JSON.parse(store2['ha-exam-pending-v1'] || '[]'); ok(pend.length === 1 && pend[0].scope === 'eha', 'result kept as pending without the app callback');
const got = []; fire(h2.querySelector('[data-act="quit"]'), 'click');
win2.__haExamSim({ track: 'eha' }, mk(2, 'ch', 'G'), r => got.push(r));
ok(got.length === 1 && !store2['ha-exam-pending-v1'], 'pending result handed to the app on the next mock');

// ---- hub override ----
const t = win.__haExamTrack({ id: 'frcpath', name: 'FRCPath', mock: { count: 125, minutes: 180 }, verified: [], unverified: [], src: [] });
ok(t.sim === 'frcpath' && t.src.some(s => s.url.includes('rcpath.org')) && t.simLine.includes('125 questions in 3 hours'), 'frcpath hub line');
console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);

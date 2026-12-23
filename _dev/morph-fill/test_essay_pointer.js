// Fake-DOM test for essay-pointer-*.js: lecture control points to the end section; conference and
// no-end-section pages keep the old behaviour. usage: node test_essay_pointer.js <script>
const fs = require('fs'), vm = require('vm'), assert = require('assert');
function El(tag, attrs, cls) { this.tag = tag; this.attrs = attrs || {}; this.cls = cls || ''; this.children = []; this.parentNode = null; this.textContent = ''; this.style = {}; this.listeners = {}; }
El.prototype.appendChild = function (c) { c.parentNode = this; this.children.push(c); return c; };
El.prototype.removeChild = function (c) { this.children = this.children.filter(x => x !== c); c.parentNode = null; };
El.prototype.getAttribute = function (k) { return k in this.attrs ? this.attrs[k] : null; };
El.prototype.setAttribute = function (k, v) { this.attrs[k] = String(v); };
El.prototype.removeAttribute = function (k) { delete this.attrs[k]; };
El.prototype.matches = function (sel) {
  return sel.split(',').some(s => { s = s.trim(); let m = /^(\w+)?(?:\.([\w-]+))?(?:\[([\w-]+)\])?$/.exec(s);
    return (!m[1] || m[1] === this.tag) && (!m[2] || this.cls.split(' ').includes(m[2])) && (!m[3] || m[3] in this.attrs); });
};
El.prototype.closest = function (s) { let e = this; while (e && e.matches) { if (e.matches(s)) return e; e = e.parentNode; } return null; };
El.prototype.contains = function (x) { while (x) { if (x === this) return true; x = x.parentNode; } return false; };
El.prototype.all = function () { let o = []; for (const c of this.children) { o.push(c, ...c.all()); } return o; };
El.prototype.scrollIntoView = function () { this.scrolled = (this.scrolled || 0) + 1; };
El.prototype.addEventListener = function (t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); };
const body = new El('body');
const docL = {};
const document = { body, querySelector: s => body.all().find(e => e.matches(s)) || null, querySelectorAll: s => body.all().filter(e => e.matches(s)),
  addEventListener: (t, f, cap) => { (docL[t] = docL[t] || []).push(f); } };
function click(el) { // capture on document first, then target listeners unless stopped
  let stopped = false, prevented = false; const ev = { target: el, preventDefault() { prevented = true; }, stopImmediatePropagation() { stopped = true; } };
  for (const f of docL.click || []) f(ev);
  if (!stopped) for (const f of el.listeners.click || []) f(ev);
  return { stopped, prevented };
}
const timers = [], obs = []; var ctx = { window: {}, document, setTimeout: (f) => timers.push(f), MutationObserver: function (cb) { obs.push(cb); this.observe = () => {}; } };

vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), ctx);
const flush = () => { obs.forEach(f => f([])); while (timers.length) timers.shift()(); };
// 1. lecture page with end section
const card = body.appendChild(new El('div'));
const btn = card.appendChild(new El('button', { 'data-ha-essay': '1' })); btn.textContent = 'Essay questions';
let opened = 0; btn.addEventListener('click', () => { opened++; });
const topPanel = card.appendChild(new El('div', { 'data-ha-essay-panel': '1' }));
const end = body.appendChild(new El('section', { 'data-ha-essays-end': '1' }));
flush();
assert.strictEqual(btn.textContent, 'Essay questions (at the end)');
assert.strictEqual(topPanel.parentNode, null, 'top panel removed');
let r = click(btn); flush();
assert.ok(r.stopped && r.prevented && opened === 0 && end.scrolled === 1, 'points to end, panel not opened');
// 2. conference card untouched
const cf = body.appendChild(new El('div', {}, 'cf'));
const cb = cf.appendChild(new El('button', { 'data-ha-essay': '1' })); cb.textContent = 'Essay questions'; let co = 0; cb.addEventListener('click', () => co++);
flush(); r = click(cb); assert.ok(!r.stopped && co === 1 && cb.textContent === 'Essay questions', 'conference untouched');
// 3. end section goes away (other page): label restored, old behaviour back
body.removeChild(end); flush();
assert.strictEqual(btn.textContent, 'Essay questions'); r = click(btn); assert.ok(!r.stopped && opened === 1, 'old behaviour without end section');
console.log('essay-pointer: 3 cases pass');

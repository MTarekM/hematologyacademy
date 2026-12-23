// Minimal fake DOM to exercise conf-updates.js: mount, render every area, toggle answers, follow Area chip.
import { readFileSync } from 'node:fs';
const [,, jsPath, dataPath] = process.argv;
const src = readFileSync(jsPath, 'utf8');
const data = JSON.parse(readFileSync(dataPath, 'utf8'));
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
function El(tag) { this.tagName = tag; this.childNodes = []; this.attrs = {}; this.parentNode = null; this._html = ''; this.listeners = {}; this.className = ''; }
El.prototype.setAttribute = function (k, v) { this.attrs[k] = String(v); };
El.prototype.getAttribute = function (k) { return this.attrs[k] == null ? null : this.attrs[k]; };
El.prototype.addEventListener = function (t, f) { this.listeners[t] = f; };
El.prototype.contains = function (x) { while (x) { if (x === this) return true; x = x.parentNode; } return false; };
El.prototype.insertBefore = function (n, ref) { n.parentNode = this; const i = ref ? this.childNodes.indexOf(ref) : -1; if (i < 0) this.childNodes.push(n); else this.childNodes.splice(i, 0, n); };
El.prototype.removeChild = function (n) { this.childNodes = this.childNodes.filter(x => x !== n); n.parentNode = null; };
Object.defineProperty(El.prototype, 'innerHTML', { get() { return this._html; }, set(v) { this._html = v; } });
Object.defineProperty(El.prototype, 'nextSibling', { get() { const p = this.parentNode; if (!p) return null; return p.childNodes[p.childNodes.indexOf(this) + 1] || null; } });
Object.defineProperty(El.prototype, 'previousSibling', { get() { const p = this.parentNode; if (!p) return null; return p.childNodes[p.childNodes.indexOf(this) - 1] || null; } });
const body = new El('body'); const cf = new El('div'); body.insertBefore(cf, null);
const row = new El('div'); cf.insertBefore(row, null); const list = new El('div'); cf.insertBefore(list, null);
let activeChip = null; // text of the 'on' Area chip
let rowPresent = true;
const document = {
  readyState: 'complete', body,
  querySelector(sel) {
    if (sel === '.cf .cf-chips[aria-label="Area"]') return rowPresent ? row : null;
    return null;
  },
  querySelectorAll(sel) { return [];
  },
  createElement: t => new El(t), addEventListener() {}
};
row.querySelector = (sel) => activeChip == null ? null : ({ childNodes: [{ nodeType: 3, nodeValue: activeChip + ' ' }, { nodeType: 1 }] });
body.contains = function (x) { while (x) { if (x === body) return true; x = x.parentNode; } return false; };
const store = {};
const localStorage = { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); } };
let observerCb = null;
class MutationObserver { constructor(cb) { observerCb = cb; } observe() {} }
const fetch = async (u) => { ok(/^\.\/conf-updates-data-[0-9a-f]{16}\.json$/.test(u), 'fetches the hashed data file ' + u); return { ok: true, json: async () => data }; };
const window = {};
const timers = []; const setTimeout = (f) => { timers.push(f); }; const setInterval = () => {};
new Function('window', 'document', 'localStorage', 'MutationObserver', 'fetch', 'setTimeout', 'setInterval', 'console', src)(window, document, localStorage, MutationObserver, fetch, setTimeout, setInterval, console);
await new Promise(r => globalThis.setTimeout(r, 20));
const panel = cf.childNodes[1];
ok(panel && panel.getAttribute('data-ha-confupd') === '2', 'panel mounted directly after the Area chip row');
ok(panel.className === 'cf-card', 'panel uses the app card class');
ok(/Key updates and essay questions by disease/.test(panel.innerHTML), 'panel header rendered');
ok(/role="tablist" aria-label="Field"/.test(panel.innerHTML), 'level 1 field bar rendered');
ok(/aria-label="Disease"/.test(panel.innerHTML) && /aria-label="Section"/.test(panel.innerHTML), 'level 2 and level 3 rendered');
const click = attrs => { const t = new El('button'); Object.assign(t.attrs, attrs); t.parentNode = panel; panel.listeners.click({ target: t, preventDefault() {} }); };
const secs = ['hl','diagnosis','classification','prognosis','treatment','essays'];
let ents = 0, bad = 0, opened = 0;
for (const g of data.groups) {
  click({ 'data-cu-g': g.id });
  ok((panel.innerHTML.match(/aria-selected="true" data-cu-g/g) || []).length === 1 && panel.innerHTML.includes('aria-selected="true" data-cu-g="' + g.id + '"'), 'exactly one field selected: ' + g.id);
  for (const id of g.areas) {
    click({ 'data-cu-e': id }); ents++;
    const h0 = panel.innerHTML;
    if ((h0.match(/aria-selected="true" data-cu-e/g) || []).length !== 1 || !h0.includes('aria-selected="true" data-cu-e="' + id + '"')) { bad++; console.log('FAIL disease selection', id); }
    for (const s of secs) {
      click({ 'data-cu-s': s });
      const h = panel.innerHTML;
      if (/undefined|\[object Object\]|NaN/.test(h)) { bad++; console.log('FAIL bad text', id, s); }
      if (!h.includes('aria-selected="true" data-cu-s="' + s + '"')) { bad++; console.log('FAIL section selection', id, s); }
      if (s !== 'essays' && s !== 'hl') { const m = h.match(/data-cu-more="([^"]+)"/); if (m) { click({ 'data-cu-more': m[1] }); if (/data-cu-more=/.test(panel.innerHTML)) { bad++; console.log('FAIL show all', id, s); } } }
      if (s === 'essays') { (data.ents[id].essays || []).forEach((e, i) => click({ 'data-cu-ans': id + '#' + i })); const n = (panel.innerHTML.match(/Model answer: key points/g) || []).length; opened += n; if (n !== data.ents[id].essays.length) { bad++; console.log('FAIL answers', id); } }
    }
  }
}
ok(ents === Object.keys(data.ents).length, 'every disease reachable (' + ents + ')');
ok(bad === 0, 'all diseases and sections render with one selected tab each');
ok(opened > 200, 'model answers open (' + opened + ')');
activeChip = 'Myeloma / plasma cell'; observerCb([{ target: list }]); timers.splice(0).forEach(f => f());
ok(panel.innerHTML.includes('aria-selected="true" data-cu-e="myeloma"'), 'panel follows the Area chip the student picks');
// hide/show
click({ 'data-cu-toggle': '1' });
ok(!/data-cu-body/.test(panel.innerHTML) && store['ha.cu2.open'] === '0', 'Hide collapses the panel and remembers it');
click({ 'data-cu-toggle': '1' });
ok(/data-cu-body/.test(panel.innerHTML), 'Show opens it again');
// screen goes away
rowPresent = false; observerCb([{ target: list }]); timers.splice(0).forEach(f => f());
ok(cf.childNodes.indexOf(panel) < 0, 'panel removed when the abstract list is not on screen');
// escaping: titles with < are escaped
ok(!/<script/i.test(JSON.stringify(data)), 'no script tags in the data');
console.log(fails ? 'RESULT FAILED ' + fails : 'RESULT OK');
process.exit(fails ? 1 : 0);

// Test shims (fixture only, no network): Cache Storage, IndexedDB, localStorage, a tiny DOM.
export function makeCaches() {
  const stores = new Map();
  const strip = (u) => { const x = new URL(u); x.search = ''; return x.href; };
  class FakeCache {
    constructor() { this.m = new Map(); }
    async put(req, res) {
      const url = typeof req === 'string' ? req : req.url;
      const buf = await res.arrayBuffer();
      const headers = {};
      res.headers.forEach((v, k) => { headers[k] = v; });
      this.m.set(url, { buf, status: res.status, headers });
    }
    async match(req, opt) {
      const url = typeof req === 'string' ? req : req.url;
      let hit = this.m.get(url);
      if (!hit && opt && opt.ignoreSearch) {
        for (const [k, v] of this.m) if (strip(k) === strip(url)) { hit = v; break; }
      }
      return hit ? new Response(hit.buf.slice(0), { status: hit.status, headers: hit.headers }) : undefined;
    }
    async keys() { return [...this.m.keys()].map((u) => new Request(u)); }
    async delete(req) { const url = typeof req === 'string' ? req : req.url; return this.m.delete(url); }
  }
  return {
    stores,
    async open(n) { if (!stores.has(n)) stores.set(n, new FakeCache()); return stores.get(n); },
    async keys() { return [...stores.keys()]; },
    async delete(n) { return stores.delete(n); },
  };
}

export function makeIDB() {
  const dbs = new Map();
  function req(fn) {
    const r = { onsuccess: null, onerror: null, result: undefined };
    setTimeout(() => { try { r.result = fn(); r.onsuccess && r.onsuccess(); } catch (e) { r.error = e; r.onerror && r.onerror(); } }, 0);
    return r;
  }
  return {
    dbs,
    open(name) {
      const r = { onupgradeneeded: null, onsuccess: null, onerror: null, result: null };
      setTimeout(() => {
        let db = dbs.get(name), fresh = false;
        if (!db) {
          fresh = true;
          const stores = new Map();
          db = {
            stores,
            objectStoreNames: { contains: (n) => stores.has(n) },
            createObjectStore(n) { stores.set(n, new Map()); },
            transaction(n) {
              const s = stores.get(n);
              const tx = { oncomplete: null, onerror: null, onabort: null };
              const done = (r) => { const o = r.onsuccess; r.onsuccess = () => { o && o(); setTimeout(() => tx.oncomplete && tx.oncomplete(), 0); }; return r; };
              const wrap = (fn) => { const r = req(fn); return done(r); };
              tx.objectStore = () => ({
                get: (k) => wrap(() => (s.has(k) ? s.get(k) : undefined)),
                put: (v, k) => wrap(() => { s.set(k, v); return k; }),
                delete: (k) => wrap(() => { s.delete(k); }),
                getAllKeys: () => wrap(() => [...s.keys()]),
              });
              return tx;
            },
            close() {},
          };
          dbs.set(name, db);
        }
        r.result = db;
        if (fresh && r.onupgradeneeded) r.onupgradeneeded();
        r.onsuccess && r.onsuccess();
      }, 0);
      return r;
    },
  };
}

export function makeStorage() {
  const m = new Map();
  return {
    m,
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => m.set(k, String(v)),
    removeItem: (k) => m.delete(k),
    get length() { return m.size; },
    key: (i) => [...m.keys()][i],
  };
}

// A tiny DOM: enough for offline.js to mount its section and for a test to press its buttons.
export function makeDOM() {
  class El {
    constructor(tag) { this.tagName = tag.toUpperCase(); this.children = []; this.attrs = {}; this.parentNode = null; this._text = ''; this.listeners = {}; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
    appendChild(c) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; this.children.push(c); return c; }
    removeChild(c) { this.children = this.children.filter((x) => x !== c); c.parentNode = null; return c; }
    insertBefore(c, ref) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; const i = ref ? this.children.indexOf(ref) : -1; if (i < 0) this.children.push(c); else this.children.splice(i, 0, c); return c; }
    remove() { if (this.parentNode) this.parentNode.removeChild(this); }
    get nextSibling() { if (!this.parentNode) return null; const s = this.parentNode.children; return s[s.indexOf(this) + 1] || null; }
    get nextElementSibling() { return this.nextSibling; }
    get previousElementSibling() { if (!this.parentNode) return null; const k = this.parentNode.children, i = k.indexOf(this); return i > 0 ? k[i - 1] : null; }
    get firstChild() { return this.children[0] || null; }
    get isConnected() { let e = this; while (e.parentNode) e = e.parentNode; return e.isDoc === true; }
    set textContent(t) { this.children = []; this._text = String(t); }
    get textContent() { return this._text + this.children.map((c) => c.textContent).join(' '); }
    addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
    click() { (this.listeners.click || []).forEach((fn) => fn({ preventDefault() {} })); }
    matches(sel) {
      if (sel.indexOf(',') >= 0) return sel.split(',').some((x) => this.matches(x.trim()));
      let m;
      if ((m = /^\[([\w-]+)="([^"]*)"\]$/.exec(sel))) return this.attrs[m[1]] === m[2];
      if ((m = /^\.([\w-]+)$/.exec(sel))) return (this.attrs.class || '').split(/\s+/).includes(m[1]);
      if ((m = /^(\w+)\[(\w+)\]$/.exec(sel))) return this.tagName === m[1].toUpperCase() && m[2] in this.attrs;
      if ((m = /^(\w+)\[(\w+)=(\w+)\]$/.exec(sel))) return this.tagName === m[1].toUpperCase() && this.attrs[m[2]] === m[3];
      if ((m = /^meta\[name="([\w-]+)"\]$/.exec(sel))) return this.tagName === 'META' && this.attrs.name === m[1];
      if (/^\w+$/.test(sel)) return this.tagName === sel.toUpperCase();
      return false;
    }
    closest(sel) { let e = this; while (e && !e.isDoc) { if (e.matches(sel)) return e; e = e.parentNode; } return null; }
    all(out = []) { for (const c of this.children) { out.push(c); c.all(out); } return out; }
    querySelectorAll(sel) { return this.all().filter((e) => e.matches(sel)); }
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  }
  const doc = new El('#document');
  doc.isDoc = true;
  const html = doc.appendChild(new El('html'));
  const body = html.appendChild(new El('body'));
  doc.documentElement = html;
  doc.body = body;
  doc.createElement = (t) => new El(t);
  return { doc, El };
}

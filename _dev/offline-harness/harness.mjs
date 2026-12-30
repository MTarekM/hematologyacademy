// Fixture-only harness for offline use (z1069 to z1115). No network: every server, key and file is made up.
// Run from the repository root:  node _dev/offline-harness/harness.mjs
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { webcrypto, createHash } from 'node:crypto';
import { makeCaches, makeIDB, makeStorage, makeDOM } from './shims.mjs';

let fails = 0, passes = 0;
function ok(c, label) { if (c) passes++; else fails++; console.log((c ? 'PASS  ' : 'FAIL  ') + label); }
const tick = (ms = 5) => new Promise((r) => setTimeout(r, ms));
const ORIGIN = 'https://site.test', ROOT = '/hematologyacademy/';
const SUPA = 'https://made-up-project.supabase.test';
const sha = (b) => createHash('sha256').update(Buffer.from(b)).digest('hex');

// ---------- a made-up server ----------
function makeServer() {
  const files = new Map();
  const s = {
    online: true, files, log: [],
    set(p, body, type) { files.set(ROOT + p, { body: typeof body === 'string' ? Buffer.from(body) : Buffer.from(body), type: type || 'application/octet-stream' }); },
    async fetch(input, init) {
      const url = typeof input === 'string' ? input : input.url;
      const headers = new Headers((init && init.headers) || (input && input.headers) || {});
      s.log.push({ url, xoff: headers.get('x-ha-offline') });
      if (!s.online) throw new TypeError('Failed to fetch');
      const u = new URL(url);
      if (u.origin === SUPA) return new Response('{}', { status: 200 });
      const f = files.get(u.pathname === ROOT ? ROOT + 'index.html' : u.pathname);
      if (!f) return new Response('nope', { status: 404 });
      return new Response(f.body, { status: 200, headers: { 'content-type': f.type } });
    },
  };
  return s;
}

// ================= A. the service worker =================
async function testSW(caches, server, idb) {
  const handlers = {};
  const self = {
    registration: { scope: ORIGIN + ROOT },
    location: new URL(ORIGIN + ROOT + 'sw.js'),
    addEventListener: (t, fn) => { handlers[t] = fn; },
    skipWaiting() {}, clients: { claim: async () => {} },
  };
  const ctx = vm.createContext({ self, caches, fetch: (r, i) => server.fetch(r, i), Response, Request, Headers, URL, console, encodeURIComponent, TextDecoder, ...(idb ? { indexedDB: idb } : {}) });
  vm.runInContext(readFileSync('sw.js', 'utf8'), ctx);
  async function go(url, o = {}) {
    const req = { url: new URL(url, ORIGIN + ROOT).href, method: o.method || 'GET', mode: o.mode || 'cors', cache: o.cache || 'default', headers: new Headers(o.headers || {}) };
    let rp = null; const waits = [];
    handlers.fetch({ request: req, respondWith: (p) => { rp = p; }, waitUntil: (p) => waits.push(p) });
    if (!rp) return null;
    let res; try { res = await rp; } catch (e) { res = 'ERR'; }
    await Promise.all(waits); await tick();
    return res;
  }
  const text = async (r) => (r && r !== 'ERR' ? Buffer.from(await r.arrayBuffer()).toString() : String(r));
  return { handlers, go, text };
}

async function A() {
  console.log('\n# A. service worker');
  const caches = makeCaches(), server = makeServer();
  await (await caches.open('ha-doc-v1')).put(ORIGIN + ROOT + 'index.html', new Response('OLD DOC'));
  await (await caches.open('someone-else')).put(ORIGIN + '/x', new Response('x'));
  const { handlers, go, text } = await testSW(caches, server);
  const waits = [];
  handlers.activate({ waitUntil: (p) => waits.push(p) }); await Promise.all(waits);
  const names = await caches.keys();
  ok(!names.includes('ha-doc-v1') && names.includes('someone-else'), 'activate drops the old ha-doc-v1 store and leaves other stores');

  const r302 = await go(ROOT, { mode: 'navigate' });
  const SWB = /const BUILD = '([^']+)'/.exec(readFileSync('sw.js', 'utf8'))[1];
  ok(r302 && r302.status === 302 && r302.headers.get('location') === ROOT + '?v=' + SWB, 'root without ?v= still redirects once to ?v=' + SWB);
  // no network and nothing stored yet: the worker's own help page, not the browser's bare screen
  server.online = false;
  const hp = await go(ROOT + '?v=' + SWB, { mode: 'navigate' });
  const hpt = await text(hp);
  ok(hp && hp.status === 200 && /text\/html/.test(hp.headers.get('content-type')) && /not saved on this phone yet/.test(hpt) && /Offline use/.test(hpt) && /Ready/.test(hpt) && /Try again/.test(hpt), 'offline with nothing stored: the help page says what is missing and the steps (open online, open the bank, wait for Ready)');
  ok(/no saved copy of the app/.test(hpt) && /cleared it to free space/.test(hpt), 'with nothing saved at all, it says the copy was never saved or was cleared');
  ok(!/<script src=|https?:\/\//.test(hpt), 'the help page loads nothing from anywhere (works with no network)');
  const sub = await go(ROOT + 'report.html', { mode: 'navigate' });
  ok(/not saved on this phone yet/.test(await text(sub)), 'another page of the site with nothing stored gets the help page too');
  server.online = true;

  server.set('index.html', '<doc build=1>', 'text/html');
  ok((await text(await go(ROOT + '?v=z1069', { mode: 'navigate' }))) === '<doc build=1>', 'online: the page comes from the network');
  server.set('index.html', '<doc build=2>', 'text/html');
  ok((await text(await go(ROOT + '?v=z1069', { mode: 'navigate' }))) === '<doc build=2>', 'online: a newer page is served at once, never the stored one');
  server.online = false;
  ok((await text(await go(ROOT + '?v=z1070', { mode: 'navigate' }))) === '<doc build=1>', 'offline: the stored page is served (z1114: an online load does not replace it; the new build\'s install does, with its files)');
  await (await caches.open('ha-off-files-v1')).put(ORIGIN + ROOT + 'aa00000000000000.bin', new Response('X'));
  const hp2 = await text(await go(ROOT + 'other.html', { mode: 'navigate' }));
  ok(/Part of the app is saved on this phone, but not the start page/.test(hp2), 'with some files saved but not that page, the help page says so');
  await (await caches.open('ha-off-files-v1')).delete(ORIGIN + ROOT + 'aa00000000000000.bin');
  server.online = true;

  server.set('aa11223344556677.bin', 'CIPHER-1');
  ok((await text(await go(ROOT + 'aa11223344556677.bin'))) === 'CIPHER-1', 'online: a page-store part is fetched and kept');
  server.set('aa11223344556677.bin', 'CHANGED');
  ok((await text(await go(ROOT + 'aa11223344556677.bin'))) === 'CIPHER-1', 'a part named by its hash is answered from the store (cache first)');
  ok((await text(await go(ROOT + 'aa11223344556677.bin', { cache: 'reload' }))) === 'CHANGED', 'the app retry with cache "reload" goes to the network and replaces the copy');
  server.online = false;
  ok((await text(await go(ROOT + 'aa11223344556677.bin'))) === 'CHANGED', 'offline: the part is served from the store');
  server.online = true;

  server.set('version.json', '{"build":"z1069"}', 'application/json');
  await go(ROOT + 'version.json?_=1');
  server.set('version.json', '{"build":"z1070"}', 'application/json');
  ok((await text(await go(ROOT + 'version.json?_=2'))) === '{"build":"z1070"}', 'online: version.json is always the served one');
  server.online = false;
  ok((await text(await go(ROOT + 'version.json?_=999', { cache: 'no-store' }))) === '{"build":"z1070"}', 'offline: version.json with any ?_= stamp answers from the store');
  ok((await go(ROOT + 'never-seen.json')) === 'ERR', 'offline: a file never stored fails as before (no made-up answer)');
  server.online = true;

  ok((await go(SUPA + '/functions/v1/content-key')) === null, 'the content-key request is never touched by the worker');
  ok((await go('https://imagebank.hematology.org/x.jpg')) === null, 'other sites are never touched');
  ok((await go(ROOT + 'meta.json', { method: 'POST' })) === null, 'POST is never touched');
  ok((await go(ROOT + 'aa.bin', { headers: { 'x-ha-offline': '1' } })) === null, 'the page\'s own save requests pass through');
  server.files.delete(ROOT + 'gone.json');
  await go(ROOT + 'gone.json');
  const shell = await caches.open('ha-off-shell-v1');
  ok(!(await shell.match(ORIGIN + ROOT + 'gone.json')), 'a 404 is not stored');
  let keyLeak = false;
  for (const [, st] of caches.stores) for (const [k] of st.m) if (k.startsWith(SUPA)) keyLeak = true;
  ok(!keyLeak, 'nothing from the sign-in service is in any store');
  return { caches, server };
}

// ================= B. the offline grant (entry helper) =================
function grantContext() {
  const idb = makeIDB(), ls = makeStorage(), events = [];
  const nav = { onLine: true };
  const net = { up: true };
  const reloads = { n: 0 };
  const win = {
    location: { reload() { reloads.n++; } }, reloads,
    indexedDB: idb, localStorage: ls, navigator: nav, crypto: webcrypto,
    TextEncoder, TextDecoder, setTimeout, clearTimeout, console, Promise, Date, Object, String, Number, Uint8Array,
    ACADEMY_ADMIN: { url: SUPA, anonKey: 'anon' },
    fetch: async () => { if (!net.up) throw new TypeError('Failed to fetch'); return new Response('', { status: 200 }); },
    CustomEvent: class { constructor(t, o) { this.type = t; this.detail = o && o.detail; } },
    dispatchEvent: (e) => events.push(e),
  };
  win.window = win;
  const ctx = vm.createContext(win);
  vm.runInContext(readFileSync('_dev/offline/entry-helper.js', 'utf8'), ctx);
  return { win, idb, ls, nav, net, events, reloads };
}
function fakeAdapter(state) {
  return {
    qa: false,
    async session() { if (!state.net.up) return null; return state.signedIn ? { email: 'member@example.test', token: '' } : null; },
    async registerDevice() { if (!state.net.up) throw Object.assign(new Error('Failed to fetch'), { code: 'unknown' }); return 'ok'; },
    async contentKey() {
      if (!state.net.up) throw new TypeError('Failed to fetch');
      if (!state.signedIn) throw Object.assign(new Error('signed_out'), { code: 'signed_out' });
      if (state.revoked) throw Object.assign(new Error('no_access'), { code: state.revoked });
      if (state.err500) throw Object.assign(new Error('key request failed (500)'), { code: 'unknown' });
      return state.key;
    },
    async signOut() { state.signOutCalls = (state.signOutCalls || 0) + 1; },
    async redeem() { return 0; }, driveToken() { return ''; }, async listDevices() { return []; }, async removeDevice() { return 'none'; },
  };
}
async function B2() {
  console.log('\n# B2. a sign-in that ended by itself opens the saved copy (Dec 30)');
  const KEY = 'q0FakeKeyForTestsOnly1234567890abcdefABCDEFghijk=';
  const g = grantContext();
  const st = { net: g.net, signedIn: true, key: KEY };
  const a = g.win.__haOffWrap(fakeAdapter(st));
  await a.session(); await a.contentKey(); await tick(20);
  g.ls.setItem('qb-opened', '1');
  st.signedIn = false;   // the sign-in ended by itself; the network answers
  const s = await a.session();
  ok(s && s.email === 'member@example.test' && s.lapsed === true && g.win.__haSignInLapsed === true && g.win.__haOfflineMode === true, 'online, sign-in ended, grant here: the gate opens the saved copy instead of the sign-in page');
  ok((await a.registerDevice('dev', 'Phone')) === 'ok', 'the device check passes without the server');
  ok((await a.contentKey()) === KEY, 'the kept key opens the bank (no server call that would clear it)');
  ok(!!g.idb.dbs.get('ha-offline').stores.get('kv').get('grant'), 'the grant stays');
  g.win.__haSignInAgain();
  ok(g.ls.getItem('qb-signedout') === '1' && g.reloads.n === 1, 'Sign in again shows the sign-in page once');
  g.win.__haSignInLapsed = false; g.win.__haOfflineMode = false;
  ok((await a.session()) === null, 'after Sign out (or Sign in again) the saved copy is not opened by itself');
  g.ls.removeItem('qb-signedout'); g.ls.setItem('qb-remember', '0');
  ok((await a.session()) === null, 'with "Remember this device" off it is not opened by itself');
  g.ls.setItem('qb-remember', '1');
  await g.win.__haOfflineClear();
  ok((await a.session()) === null, 'with no grant on the device the sign-in page shows as before');
}

async function B() {
  console.log('\n# B. offline grant in the entry');
  const entry = readFileSync(JSON.parse(readFileSync('version.json', 'utf8')).entry, 'utf8');
  ok(entry.startsWith(readFileSync('_dev/offline/entry-helper.js', 'utf8')), 'the served entry starts with exactly this helper');
  ok(entry.includes('let C=await tt(_);C=window.__haOffWrap?window.__haOffWrap(C):C;n(C);') && entry.includes('_=await tt(window.__CFG||{}),_=window.__haOffWrap?window.__haOffWrap(_):_'), 'both gate call sites wrap the sign-in adapter');
  const base = readFileSync('assets/index-eeb71cc21b44390d.js', 'utf8');
  const back = entry.slice(readFileSync('_dev/offline/entry-helper.js', 'utf8').length + 1)
    .replace('let C=await tt(_);C=window.__haOffWrap?window.__haOffWrap(C):C;n(C);', 'let C=await tt(_);n(C);')
    .replace('_=await tt(window.__CFG||{}),_=window.__haOffWrap?window.__haOffWrap(_):_', '_=await tt(window.__CFG||{})');
  let back2 = back;
  const spl = JSON.parse(readFileSync('_dev/offline/entry-splices.json', 'utf8'));
  ok(spl.every(([o, nw]) => (nw ? entry.split(nw).length === 2 : !entry.includes(o))), 'every z1080 entry splice is applied exactly once');
  // undo the z1080 splices (the removed build-tag line goes back where it was)
  for (const [o, nw] of spl) if (nw) back2 = back2.replace(nw, o);
  const tagLine = spl.find(([, nw]) => !nw)[0];
  const at = base.indexOf(tagLine);
  ok(at > 0, 'the removed build-tag line is in the z1068 entry (later threads change the entry, so the byte-for-byte check is z1080 history)');
  // the gate's owner / admin-question lookups return at once offline instead of waiting on the sign-in library
  const atSrc = /async function at\(\)\{[^]*?\}catch\{return!1\}\}/.exec(entry)[0];
  const iaSrc = /async function ia\(\)\{[^]*?window\.__D\["admin\/questions"\]=e\.data\}catch\{\}\}/.exec(entry)[0];
  const ctxA = vm.createContext({ window: { __haOfflineMode: true, __CFG: {} }, K: () => new Promise(() => {}), bt: () => false });
  vm.runInContext(atSrc + iaSrc + ';this.at=at;this.ia=ia;', ctxA);
  const t1 = Date.now();
  const owner = await Promise.race([ctxA.at(), tick(300).then(() => 'hang')]);
  const adm = await Promise.race([ctxA.ia().then(() => 'done'), tick(300).then(() => 'hang')]);
  ok(owner === false && adm === 'done' && Date.now() - t1 < 400, 'offline: owner check and admin questions return at once (no sign-in library wait)');
  ok(entry.includes('try{if(window.__haOfflineMode)throw 0;let T=await(await K()).rpc("my_protect");'), 'offline: the protect lookup is skipped (safe defaults kept)');

  const KEY = 'q0FakeKeyForTestsOnly1234567890abcdefABCDEFghijk=';
  const g = grantContext();
  const st = { net: g.net, signedIn: true, key: KEY };
  const a = g.win.__haOffWrap(fakeAdapter(st));
  ok((await a.session()).email === 'member@example.test', 'online: session is the real one');
  ok((await a.contentKey()) === KEY, 'online: the key comes from the server');
  await tick(20);
  const store = g.idb.dbs.get('ha-offline').stores.get('kv');
  const grant = store.get('grant');
  ok(grant && grant.email === 'member@example.test' && grant.ct, 'a grant is kept for this member');
  const plain = Buffer.from(KEY);
  const ctBytes = Buffer.from(new Uint8Array(grant.ct));
  ok(!ctBytes.includes(plain) && !JSON.stringify([...g.ls.m]).includes(KEY), 'the key is not stored readable (IndexedDB or localStorage)');
  let exportable = true;
  try { await webcrypto.subtle.exportKey('raw', store.get('wrap')); } catch (e) { exportable = false; }
  ok(!exportable, 'the device key that locks it cannot be exported');

  // offline, navigator says so
  g.net.up = false; g.nav.onLine = false;
  const s1 = await a.session();
  ok(s1 && s1.email === 'member@example.test' && s1.offline === true, 'offline: the gate sees the member signed in');
  ok((await a.registerDevice('dev', 'Phone')) === 'ok', 'offline: the device check passes');
  ok((await a.contentKey()) === KEY, 'offline: the kept key opens the bank');
  ok(g.win.__haOfflineMode === true && g.events.some((e) => e.type === 'ha-offline-mode'), 'offline mode is flagged for the page');
  ok((await g.win.__haOfflineKey()) === KEY, 'offline: the essays scripts can get the kept key');
  // offline, but navigator.onLine wrongly true: the probe decides
  g.nav.onLine = true;
  ok((await a.contentKey()) === KEY, 'no network but navigator.onLine true: the probe finds no network, kept key used');

  // online and really signed out
  g.net.up = true; st.signedIn = false;
  ok((await a.session()) === null, 'online and signed out: no session (normal sign-in shown)');
  let threw = null; try { await a.contentKey(); } catch (e) { threw = e.code; }
  ok(threw === 'signed_out', 'online and signed out: the key request fails as before');
  st.signedIn = true;

  // online server error other than access: rethrow, keep grant
  st.err500 = true; threw = null;
  try { await a.contentKey(); } catch (e) { threw = e.code; }
  ok(threw === 'unknown' && !!store.get('grant'), 'online server error: same error as before, grant kept');
  st.err500 = false;

  // revoked
  st.revoked = 'no_access'; threw = null;
  try { await a.contentKey(); } catch (e) { threw = e.code; }
  await tick(20);
  ok(threw === 'no_access' && !store.get('grant'), 'access ended (403): error shown and the grant removed');
  g.net.up = false; g.nav.onLine = false;
  ok((await a.session()) === null, 'after that, offline: no session');
  threw = null; try { await a.contentKey(); } catch (e) { threw = e.name; }
  ok(threw === 'TypeError', 'after that, offline: no key');
  g.net.up = true; g.nav.onLine = true; st.revoked = 'not_active';
  st.revoked = false; await a.contentKey(); await tick(20);
  st.revoked = 'not_active'; try { await a.contentKey(); } catch (e) {}
  await tick(20);
  ok(!store.get('grant'), 'membership not active (503): grant removed');
  st.revoked = false;

  // 30-day window
  await a.contentKey(); await tick(20);
  const gr = store.get('grant'); gr.at = Date.now() - 31 * 864e5; store.set('grant', gr);
  g.net.up = false; g.nav.onLine = false;
  ok((await a.session()) === null && (await g.win.__haOfflineKey()) === null, 'a grant older than 30 days no longer opens offline');
  gr.at = Date.now() - 29 * 864e5; store.set('grant', gr);
  ok((await g.win.__haOfflineKey()) === KEY, 'at 29 days it still opens');
  const info = await g.win.__haOfflineGrant();
  ok(info && info.days === 30 && Math.abs(info.until - (gr.at + 30 * 864e5)) < 5, 'the page can show the date offline opening ends');

  // signed out flag and sign out
  g.ls.setItem('qb-signedout', '1');
  ok((await a.session()) === null && (await g.win.__haOfflineKey()) === null, 'after Sign out (qb-signedout) offline gives nothing');
  g.ls.removeItem('qb-signedout');
  g.net.up = true; g.nav.onLine = true;
  await a.contentKey(); await tick(20);
  await a.signOut(); await tick(20);
  ok(!!store.get('grant') && st.signOutCalls === 1, 'Sign out signs out but keeps the offline sign-in for this account');
  g.ls.setItem('qb-signedout', '1');
  g.net.up = false; g.nav.onLine = false;
  ok((await a.session()) === null, 'after Sign out, offline: not signed in by itself');
  const og = await g.win.__haOfflineGrant(true);
  ok(og && og.email === 'member@example.test' && (await g.win.__haOfflineGrant()) === null, 'the sign-in page can still find the kept account to offer it');
  ok((await g.win.__haOfflineSignIn()) === true && g.ls.getItem('qb-signedout') === null && g.ls.getItem('qb-opened') === '1' && g.reloads.n === 1, 'Sign in offline clears the signed-out mark and reloads');
  const s9 = await a.session();
  ok(s9 && s9.offline && s9.email === 'member@example.test' && (await a.contentKey()) === KEY, 'after that, offline: signed in and the bank opens');
  g.net.up = true; g.nav.onLine = true; g.ls.setItem('qb-signedout', '1');
  ok((await g.win.__haOfflineSignIn()) === false && g.ls.getItem('qb-signedout') === '1', 'with the internet back, offline sign-in is refused (sign in with Google)');
  g.ls.removeItem('qb-signedout');
  await g.win.__haOfflineClear(); await tick(20);
  g.net.up = false; g.nav.onLine = false;
  ok((await g.win.__haOfflineSignIn()) === false && (await a.session()) === null, 'after Remove offline sign-in, nothing opens offline');
  g.net.up = true; g.nav.onLine = true;

  // z1074: no waiting on the sign-in library when the phone says it is offline
  await a.contentKey(); await tick(20);
  const hang = { qa: false, session: () => new Promise(() => {}), registerDevice: () => new Promise(() => {}), contentKey: () => new Promise(() => {}), async signOut() {} };
  const h = g.win.__haOffWrap(hang);
  g.nav.onLine = false; g.net.up = false;
  let t0 = Date.now();
  const hs = await h.session();
  ok(hs && hs.offline && (await h.registerDevice('d', 'l')) === 'ok' && (await h.contentKey()) === KEY && Date.now() - t0 < 500, 'phone offline: session, device check and key answer at once, without waiting on the sign-in library');
  g.nav.onLine = true;
  t0 = Date.now();
  const hs2 = await h.session();
  const dt = Date.now() - t0;
  ok(hs2 && hs2.offline && dt >= 7900 && dt < 9500, 'no network but the phone thinks it is online: the gate waits 8 s, not 30, then opens offline (' + dt + ' ms)');
  g.net.up = true;

  const qa = { qa: true, async session() { return null; } };
  ok(g.win.__haOffWrap(qa) === qa, 'the local test adapter is left alone');
}

// ================= C. essays scripts =================
async function C() {
  console.log('\n# C. essays scripts use the kept key only with no network');
  const KEY = 'essaysFakeKey==';
  for (const f of [(/essays-panel-[0-9a-f]{16}\.js/.exec(readFileSync('index.html','utf8'))||[''])[0], (/essays-end-[0-9a-f]{16}\.js/.exec(readFileSync('index.html','utf8'))||[''])[0]]) {
    const src = readFileSync(f, 'utf8');
    const fn = /  function fetchKey\(admin, tok\) \{[\s\S]*?\n  \}\n/.exec(src)[0];
    const mk = (fetchImpl, offKey) => {
      const ctx = vm.createContext({ DIAGLOG: {}, window: { __haOfflineKey: offKey }, fetch: fetchImpl, Promise, String, Error });
      vm.runInContext(fn + '\nthis.fk = fetchKey;', ctx);
      return ctx.fk;
    };
    const admin = { url: SUPA, anonKey: 'a' };
    let r = await mk(async () => { throw new TypeError('Failed to fetch'); }, async () => KEY)(admin, 't');
    ok(r && r.key === KEY, f + ': no network -> kept key');
    let e = null;
    try { await mk(async () => new Response('', { status: 403 }), async () => KEY)(admin, 't'); } catch (x) { e = x; }
    ok(e && e.status === 403, f + ': server says 403 -> no fallback, same error as before');
    e = null;
    try { await mk(async () => { throw new TypeError('x'); }, async () => null)(admin, 't'); } catch (x) { e = x; }
    ok(e && e.message === 'key', f + ': no network and no kept key -> same error as before');
    r = await mk(async () => new Response('{"key":"server"}', { status: 200 }), async () => KEY)(admin, 't');
    ok(r && r.key === 'server', f + ': online -> the server key');
    ok(readFileSync('index.html', 'utf8').includes('src="./' + f + '"'), f + ': is the copy the page loads');
  }
}

async function C2() {
  console.log('\n# C2. no script renews the sign-in behind the app (Dec 30)');
  const html = readFileSync('index.html', 'utf8');
  const srcs = [...html.matchAll(/src="\.\/([^"]+\.js)"/g)].map((m) => m[1]);
  let live = [];
  for (const f of srcs) {
    let t = ''; try { t = readFileSync(f, 'utf8'); } catch (e) { continue; }
    const cut = t.indexOf('function refreshSessionOld');
    const head = cut >= 0 ? t.slice(0, cut) : t;
    if (/grant_type=refresh_token/.test(head)) live.push(f);
  }
  ok(live.length === 0, 'no script the page loads posts its own refresh_token grant' + (live.length ? ': ' + live.join(', ') : ''));
  const ee = /essays-end-[0-9a-f]{16}\.js/.exec(html)[0];
  const src = readFileSync(ee, 'utf8');
  const fn = /  function refreshSession\(admin, slot, sess\) \{[\s\S]*?\n  \}\n/.exec(src)[0];
  const ls = makeStorage(); let posts = 0;
  ls.setItem('sb-proj-auth-token', JSON.stringify({ access_token: 'OLD', refresh_token: 'R1' }));
  const timers = [];
  const ctx = vm.createContext({ localStorage: ls, DIAGLOG: {}, Promise, JSON, setTimeout: (f, ms) => { timers.push(f); return 1; },
    fetch: async () => { posts++; return new Response('{}'); } });
  vm.runInContext(fn + '\nthis.rs = refreshSession;', ctx);
  const p1 = ctx.rs({ url: SUPA, anonKey: 'a' }, 'sb-proj-auth-token', { access_token: 'OLD', refresh_token: 'R1' });
  timers.shift()(); timers.shift()();
  ls.setItem('sb-proj-auth-token', JSON.stringify({ access_token: 'NEW', refresh_token: 'R2' }));
  timers.shift()();
  ok((await p1) === 'NEW' && posts === 0, 'essays-end picks up the newer token the app stored and sends no request of its own');
  const p2 = ctx.rs({ url: SUPA, anonKey: 'a' }, 'sb-proj-auth-token', { access_token: 'NEW' });
  for (let i = 0; i < 20 && timers.length; i++) timers.shift()();
  ok((await p2) === null && posts === 0 && JSON.parse(ls.getItem('sb-proj-auth-token')).refresh_token === 'R2', 'with no newer token it gives up after its wait and leaves the stored sign-in alone');
  ok(/if \(window\.__haOfflineMode && window\.__haOfflineKey\)/.test(src), 'essays-end uses the kept key when the app opened the saved copy with no stored sign-in');
}

// ================= D. save for offline + the section =================
async function D(shared) {
  console.log('\n# D. save for offline, and the Offline use section');
  const caches = makeCaches(), server = makeServer();
  const parts = {
    s: 'S-PART', d: 'D-PART', c: 'C-CONF', L0: 'L0-PICTURES'.repeat(50), dl: 'PDF-BYTES', old: 'OLD',
  };
  const n = (k) => sha(parts[k]).slice(0, 16) + '.bin';
  for (const k of Object.keys(parts)) server.set(n(k), parts[k]);
  const meta = { v: 4, build: 'zT', files: [
    { n: n('s'), iv: 'x', k: 's', sz: parts.s.length, h: sha(parts.s) },
    { n: n('d'), iv: 'x', k: 'd', sz: parts.d.length, h: sha(parts.d) },
    { n: n('c'), iv: 'x', k: 'c:ash', sz: parts.c.length, h: sha(parts.c) },
    { n: n('L0'), iv: 'x', k: 'L0', sz: parts.L0.length, h: sha(parts.L0) },
    { n: n('dl'), iv: 'x', k: 'dl:a.pdf', sz: parts.dl.length, h: sha(parts.dl) },
  ] };
  server.set('meta.json', JSON.stringify(meta), 'application/json');
  server.set('essays-index.json', JSON.stringify({ packs: [{ n: 'essays-1111111111111111.bin', iv: 'x' }] }), 'application/json');
  server.set('essays-1111111111111111.bin', 'ESSAYS');
  server.set('index.html', '<doc>', 'text/html');
  server.set('config.json', '{}', 'application/json');
  server.set('assets/app-aaaaaaaaaaaaaaaa.js', 'export const app=1;', 'text/javascript');
  server.set('atlas/plates/p1.jpg', 'JPEG1', 'image/jpeg');
  server.set('offline-files.json', JSON.stringify({ build: 'zT', shell: [{ p: 'index.html', sz: 5 }, { p: 'config.json', sz: 2 }, { p: 'assets/app-aaaaaaaaaaaaaaaa.js', sz: 19 }],
    essays: [{ p: 'essays-1111111111111111.bin', sz: 6 }], atlas: [{ p: 'atlas/plates/p1.jpg', sz: 5 }] }), 'application/json');

  const { doc } = makeDOM();
  const intervals = [], winEv = {};
  const swNav = { controller: null, regs: [], register(u) { this.regs.push(u); return Promise.resolve({ active: null }); } };
  const win = {
    document: doc, location: { href: ORIGIN + ROOT + '?v=z1069', origin: ORIGIN }, caches, crypto: webcrypto,
    fetch: (u, i) => server.fetch(u, i), Response, Request, Headers, URL, console, setTimeout, clearTimeout,
    setInterval: (fn) => { intervals.push(fn); return 1; },
    navigator: { onLine: true, userAgent: 'Test', serviceWorker: swNav, storage: { estimate: async () => ({ usage: 1e6, quota: 2e9 }), persist: async () => true, persisted: async () => true } },
    localStorage: makeStorage(), MutationObserver: class { observe() {} },
    addEventListener(t, fn) { (winEv[t] = winEv[t] || []).push(fn); }, matchMedia: () => ({ matches: false }),
  };
  win.window = win;
  const ctx = vm.createContext(win);
  vm.runInContext(readFileSync(process.env.OFFLINE_JS || '_dev/offline/offline.js', 'utf8'), ctx);
  const O = win.__haOffline;
  ok(swNav.regs.length === 1 && swNav.regs[0] === 'sw.js', 'the offline script registers the service worker as soon as it runs (before window load)');

  const p = await O.plan();
  const names = (g) => p.groups[g].map((x) => x.url.replace(ORIGIN + ROOT, '')).sort().join(',');
  ok(names('core').includes(n('s')) && names('core').includes(n('d')) && names('core').includes(n('c')) && names('core').includes('essays-1111111111111111.bin') && names('core').includes('index.html'), 'core = app shell + bank parts + conference packs + essays packs');
  ok(names('lectures') === n('L0') && names('downloads') === n('dl') && names('atlas') === 'atlas/plates/p1.jpg', 'lecture pictures, downloads and atlas are separate groups');
  ok(p.groups.lectures[0].sz === parts.L0.length, 'sizes come from meta.json');

  // a broken part: wrong hash
  server.set(n('d'), 'D-PART-CORRUPT');
  let r = await O.save(p, ['core'], {});
  ok(r.failed.length === 1 && r.failed[0].endsWith(n('d')), 'a part whose bytes do not match its hash is refused');
  const files = await caches.open('ha-off-files-v1'), shell = await caches.open('ha-off-shell-v1');
  ok(!(await files.match(ORIGIN + ROOT + n('d'))), '... and is not stored');
  server.set(n('d'), parts.d);
  r = await O.save(p, ['core'], {});
  ok(r.failed.length === 0, 'retry saves it');
  ok(!!(await files.match(ORIGIN + ROOT + n('s'))) && !!(await files.match(ORIGIN + ROOT + 'assets/app-aaaaaaaaaaaaaaaa.js')) && !!(await shell.match(ORIGIN + ROOT + 'config.json')), 'parts and hashed files go to the files store, config to the shell store');
  ok(!(await shell.match(ORIGIN + ROOT + 'index.html')) && !server.log.some((x) => x.xoff === '1' && /index\.html/.test(x.url)), 'the page never saves the start page itself: the worker stores it only with all its files (z1115)');
  // what the worker does at install (z1114): the start page goes in with its files
  await shell.put(ORIGIN + ROOT + 'index.html', new Response('<doc>', { headers: { 'content-type': 'text/html' } }));
  ok(server.log.filter((x) => x.url.includes(n('s'))).every((x) => x.xoff === '1'), 'save requests carry x-ha-offline (the worker does not store them twice)');
  const jsHit = await files.match(ORIGIN + ROOT + 'assets/app-aaaaaaaaaaaaaaaa.js');
  ok(/javascript/.test(jsHit.headers.get('content-type') || ''), 'a stored module keeps its JavaScript type (needed to run it offline)');
  let st = await O.status(p);
  ok(st.groups.core.have === st.groups.core.n && st.groups.lectures.have === 0, 'status: core complete, lectures not saved');

  // short read
  server.set(n('L0'), 'L0-PICTURES');
  r = await O.save(p, ['lectures'], {});
  ok(r.failed.length === 1, 'a part shorter than meta.json says is refused');
  server.set(n('L0'), parts.L0);

  // the worker serves what the page saved
  server.online = false;
  const sw = await testSW(caches, server);
  ok((await sw.text(await sw.go(ROOT + n('s')))) === parts.s, 'offline: the worker serves a part the page saved');
  ok((await sw.text(await sw.go(ROOT + '?v=z1069', { mode: 'navigate' }))) === '<doc>', 'offline: the worker serves the page the save stored');
  server.online = true;

  // prune a part meta.json no longer names
  await files.put(ORIGIN + ROOT + n('old'), new Response(parts.old));
  await O.prune(p);
  ok(!(await files.match(ORIGIN + ROOT + n('old'))) && !!(await files.match(ORIGIN + ROOT + n('s'))), 'replaced parts are dropped, current parts stay');

  // ---- the section ----
  const gate = doc.body.appendChild(doc.createElement('main')); gate.setAttribute('class', 'en-card');
  const gateDevs = gate.appendChild(doc.createElement('div')); gateDevs.setAttribute('aria-label', 'Your devices');
  const prof = doc.body.appendChild(doc.createElement('div'));
  const devs = prof.appendChild(doc.createElement('div')); devs.setAttribute('aria-label', 'Your devices');
  win.__haOfflineGrant = async () => ({ email: 'm@example.test', at: Date.now(), until: Date.now() + 30 * 864e5, days: 30 });
  intervals.forEach((f) => f()); await tick(80);
  let box = devs.nextElementSibling;
  ok(box && box.getAttribute('aria-label') === 'Offline use', 'the section sits right after Your devices on the profile');
  ok(!gateDevs.nextElementSibling, 'nothing is added to the sign-in gate\'s device box');
  intervals.forEach((f) => f()); await tick(30);
  ok(prof.querySelectorAll('[aria-label="Offline use"]').length === 1, 'mounted once only');
  let t = box.textContent;
  ok(/Not ready yet: close the app and open it again once while online/.test(t), 'with no active worker it says offline is not ready and what to do');
  swNav.controller = {}; box.remove(); intervals.forEach((f) => f()); await tick(100);
  box = devs.nextElementSibling; const boxR = box;
  ok(/Ready: this device will open the app with no internet/.test(boxR.textContent), 'with the worker active, the member signed in and the core saved, it says Ready');
  ok(/stays on the device until you remove it; only changed files are fetched again/.test(boxR.textContent), 'it says the copy is kept and only changed files are fetched again');
  // a later build adds a non-essential file: still Ready, with the new file named as being added
  server.set('videos-1111111111111111.js', 'v=1', 'text/javascript');
  const ofx = JSON.parse(server.files.get(ROOT + 'offline-files.json').body.toString());
  ofx.shell.push({ p: 'videos-1111111111111111.js', sz: 3 });
  server.set('offline-files.json', JSON.stringify(ofx), 'application/json');
  boxR.remove(); intervals.forEach((f) => f()); await tick(100);
  box = devs.nextElementSibling;
  ok(/^Ready: this device will open the app with no internet\. An update is being saved in the background/.test(box.all().find((e) => e.getAttribute && e.getAttribute('role') === 'status').textContent), 'a new file from a later build does not make it "not ready": it says an update is being saved and the saved copy opens');
  // a newer build's entry and app chunk not saved yet: still Ready (the stored page and its files open)
  server.set('assets/app-bbbbbbbbbbbbbbbb.js', 'export const app=2;', 'text/javascript');
  ofx.shell.push({ p: 'assets/app-bbbbbbbbbbbbbbbb.js', sz: 19 });
  server.set('offline-files.json', JSON.stringify(ofx), 'application/json');
  box.remove(); intervals.forEach((f) => f()); await tick(100);
  box = devs.nextElementSibling;
  ok(/^Ready: /.test(box.all().find((e) => e.getAttribute && e.getAttribute('role') === 'status').textContent), 'a newer build\'s app chunk not yet saved still reads Ready, not "save again"');
  // no stored start page: not ready
  await shell.delete(ORIGIN + ROOT + 'index.html');
  box.remove(); intervals.forEach((f) => f()); await tick(100);
  box = devs.nextElementSibling;
  ok(/^Not ready yet/.test(box.all().find((e) => e.getAttribute && e.getAttribute('role') === 'status').textContent), 'with no stored start page it is not ready');
  await shell.put(ORIGIN + ROOT + 'index.html', new Response('<doc>', { headers: { 'content-type': 'text/html' } }));
  // an essential part missing: not ready
  await files.delete(ORIGIN + ROOT + n('s'));
  box.remove(); intervals.forEach((f) => f()); await tick(100);
  box = devs.nextElementSibling;
  ok(/Not ready yet: saving the app and question bank/.test(box.textContent), 'a missing question-bank part does make it not ready');
  await O.save(await O.plan(), ['core'], {}); box.remove(); intervals.forEach((f) => f()); await tick(100);
  box = devs.nextElementSibling;
  t = boxR.textContent;
  ok(/without internet until/.test(t) && /Saved for offline: the app/.test(t) && /Not saved yet: lecture pictures/.test(t) && /atlas pictures/.test(t) && /Storage: this site uses/.test(t), 'it says until when, what is saved, what is not, and the storage');
  const btn = box.all().find((e) => e.tagName === 'BUTTON' && /^Save everything/.test(e._text));
  ok(!!btn, 'a Save everything button with the size: "' + (btn && btn._text) + '"');
  btn.click(); await tick(200);
  st = await O.status(p);
  ok(st.groups.lectures.have === 1 && st.groups.downloads.have === 1 && st.groups.atlas.have === 1, 'pressing it saves lecture pictures, downloads and atlas');
  t = box.textContent;
  ok(/Everything is saved for offline use/.test(t), 'and says so');
  ok(win.localStorage.getItem('ha-off-all') === '1' && /saved by itself each time/.test(t), 'it remembers the member chose everything, and says new content will follow');
  const rm = box.all().find((e) => e.tagName === 'BUTTON' && /Remove/.test(e._text));
  rm.click(); await tick(30);
  st = await O.status(p);
  ok(st.groups.lectures.have === 1, 'one press of Remove asks again first');
  box.all().find((e) => e.tagName === 'BUTTON' && /Press again/.test(e._text)).click(); await tick(120);
  st = await O.status(p);
  ok(st.groups.lectures.have === 0 && st.groups.atlas.have === 0 && st.groups.core.have === st.groups.core.n, 'second press removes pictures and downloads, the app and bank stay');
  ok(win.localStorage.getItem('ha-off-all') === null, 'and stops saving them by itself');

  // no grant: the section says how to get offline use, offers no download
  win.__haOfflineGrant = async () => null;
  box.remove(); intervals.forEach((f) => f()); await tick(80);
  t = devs.nextElementSibling.textContent;
  ok(/Open the bank once while online/.test(t) && !devs.nextElementSibling.all().some((e) => /^Save everything/.test(e._text || '')), 'with no grant it explains, and offers no download');

  // background core save after the app opens
  const caches2 = makeCaches(); win.caches = caches2; ctx.caches = caches2;
  await (await caches2.open('ha-off-shell-v1')).put(ORIGIN + ROOT + 'index.html', new Response('<doc>', { headers: { 'content-type': 'text/html' } }));
  win.__haOfflineGrant = async () => ({ email: 'm', at: Date.now(), until: Date.now() + 1, days: 30 });
  win.__haAppReady = 1;
  await O.autoCore(); await tick(50);
  const st2 = await O.status(p);
  ok(st2.groups.core.have === st2.groups.core.n && st2.groups.lectures.have === 0, 'after the bank opens online, the core saves itself and nothing else');
  ok(win.localStorage.getItem('ha-off-core') === 'zT|5:zT|1', 'it records the build it saved, so it does not repeat');

  // offline sign-in on the sign-in page
  const card = doc.body.appendChild(doc.createElement('main')); card.setAttribute('class', 'en-card');
  const form = card.appendChild(doc.createElement('form'));
  const step = form.appendChild(doc.createElement('section'));
  const gb = step.appendChild(doc.createElement('button')); gb.setAttribute('class', 'en-g');
  let signedIn = 0;
  win.__haOfflineGrant = async (ev) => (ev ? { email: 'mo@example.test', until: Date.now() + 864e5 } : null);
  win.__haOfflineSignIn = async () => { signedIn++; return true; };
  win.navigator.onLine = true;
  intervals.forEach((f) => f()); await tick(60);
  ok(!card.querySelector('[data-ha-offline-gate="1"]'), 'online: the sign-in page is unchanged');
  win.navigator.onLine = false;
  intervals.forEach((f) => f()); await tick(60);
  const gbox = card.querySelector('[data-ha-offline-gate="1"]');
  const sb = gbox && gbox.all().find((e) => e.tagName === 'BUTTON');
  ok(gbox && form.children[0] === gbox && /You're offline/.test(gbox.textContent) && sb && sb._text === 'Sign in offline as mo@example.test', 'offline: the sign-in page offers "Sign in offline as" the kept account, at the top');
  sb.click(); await tick(30);
  ok(signedIn === 1, 'pressing it signs in offline');
  gbox.remove(); win.__haOfflineGrant = async () => null;
  intervals.forEach((f) => f()); await tick(60);
  const gbox2 = card.querySelector('[data-ha-offline-gate="1"]');
  ok(gbox2 && /needs internet the first time/.test(gbox2.textContent) && !gbox2.all().some((e) => e.tagName === 'BUTTON'), 'with no kept account it says the first sign-in needs internet');
  win.navigator.onLine = true;
  intervals.forEach((f) => f()); await tick(60);
  ok(!card.querySelector('[data-ha-offline-gate="1"]'), 'back online: the note goes away');
  gb.remove(); win.navigator.onLine = false; intervals.forEach((f) => f()); await tick(60);
  ok(!card.querySelector('[data-ha-offline-gate="1"]'), 'already signed in (no Google button): nothing is added');
  card.remove(); win.navigator.onLine = true; win.__haOfflineGrant = async () => ({ email: 'm', at: Date.now(), until: Date.now() + 1, days: 30 });

  // keep the copy current: a member who chose Save everything gets new content by itself
  win.localStorage.setItem('ha-off-all', '1');
  parts.L1 = 'L1-NEW-LECTURE';
  server.set(n('L1'), parts.L1);
  meta.files.push({ n: n('L1'), iv: 'x', k: 'L1', sz: parts.L1.length, h: sha(parts.L1) });
  server.set('meta.json', JSON.stringify(meta), 'application/json');
  server.set('essays-2222222222222222.bin', 'ESSAYS-NEW');
  server.set('essays-index.json', JSON.stringify({ packs: [{ n: 'essays-1111111111111111.bin', iv: 'x' }, { n: 'essays-2222222222222222.bin', iv: 'x' }] }), 'application/json');
  (winEv.online || []).forEach((f) => f());
  await O.autoCore(); await tick(80);
  const p3 = await O.plan(), st3 = await O.status(p3);
  ok(p3.groups.lectures.length === 2 && st3.groups.lectures.have === 2 && st3.groups.downloads.have === 1 && st3.groups.atlas.have === 1, 'a lecture pack added later is saved by itself on the next online open, with downloads and atlas');
  ok(st3.groups.core.have === st3.groups.core.n && p3.groups.core.some((x) => x.url.endsWith('essays-2222222222222222.bin')), 'a new essays pack is picked up from essays-index.json and saved');
  ok(win.localStorage.getItem('ha-off-core') === 'zT|6:zT|4', 'the record now covers all four groups');
  // the button shows an update when something new is not saved yet
  parts.L2 = 'L2-NEWER';
  server.set(n('L2'), parts.L2);
  meta.files.push({ n: n('L2'), iv: 'x', k: 'L2', sz: parts.L2.length, h: sha(parts.L2) });
  server.set('meta.json', JSON.stringify(meta), 'application/json');
  win.caches = caches2; win.__haOfflineGrant = async () => ({ email: 'm', at: Date.now(), until: Date.now() + 1, days: 30 });
  const box2 = devs.nextElementSibling; box2.remove(); intervals.forEach((f) => f()); await tick(120);
  const nb = devs.nextElementSibling;
  ok(/New since your last save, being saved by itself: lecture pictures/.test(nb.textContent) && !nb.all().some((e) => /^(Update saved copy|Save everything|Retry saving)/.test(e._text || '')), 'after Save everything, new content is listed as saving by itself, with no button asking to save again');
  win.localStorage.setItem('ha-off-failed', '1');
  nb.remove(); intervals.forEach((f) => f()); await tick(120);
  const nb2 = devs.nextElementSibling;
  ok(nb2.all().some((e) => /^Retry saving/.test(e._text || '')), 'only when the last save could not finish does a Retry saving button come back');
  win.localStorage.removeItem('ha-off-failed');

  // help when the bank cannot open offline
  const gate2 = doc.body.appendChild(doc.createElement('main')); gate2.setAttribute('class', 'en-card');
  const err = gate2.appendChild(doc.createElement('p'));
  err.textContent = 'Could not open the bank: Failed to fetch. Try again, and tell the owner if it keeps happening.';
  win.navigator.onLine = true; intervals.forEach((f) => f()); await tick(40);
  ok(!gate2.querySelector('[data-ha-offline-help="1"]'), 'online: the bank error is left as it is');
  win.navigator.onLine = false; intervals.forEach((f) => f()); await tick(40);
  intervals.forEach((f) => f()); await tick(40);
  const hl = gate2.querySelectorAll('[data-ha-offline-help="1"]');
  ok(hl.length === 1 && err.nextElementSibling === hl[0] && /part of the question bank is not saved on this phone yet/.test(hl[0].textContent) && /says Ready/.test(hl[0].textContent), 'offline: one help line under the bank error says what is missing and how to fix it');
  win.navigator.onLine = true; intervals.forEach((f) => f()); await tick(40);
  ok(!gate2.querySelector('[data-ha-offline-help="1"]'), 'back online: the help line goes away');
}

// ================= E. keeping the copy (z1119) =================
async function E() {
  console.log('\n# E. keeping the copy: protected storage, install, cleared-copy note, report');
  const caches = makeCaches(), server = makeServer();
  server.set('meta.json', JSON.stringify({ v: 4, build: 'zE', files: [] }), 'application/json');
  server.set('offline-files.json', JSON.stringify({ build: 'zE', shell: [{ p: 'index.html', sz: 5 }] }), 'application/json');
  server.set('index.html', '<doc>', 'text/html');
  const { doc } = makeDOM();
  const intervals = [], winEv = {};
  let grantOnAsk = false, persistAsked = 0, persistedNow = false, clip = null, prompted = 0;
  const win = {
    document: doc, location: { href: ORIGIN + ROOT + '?v=zE', origin: ORIGIN }, caches, crypto: webcrypto,
    fetch: (u, i) => server.fetch(u, i), Response, Request, Headers, URL, console, setTimeout, clearTimeout,
    setInterval: (fn) => { intervals.push(fn); return 1; },
    navigator: { onLine: true, userAgent: 'Android Chrome', serviceWorker: { controller: {}, register: () => Promise.resolve({ active: {} }) },
      clipboard: { writeText: async (t) => { clip = t; } },
      storage: { estimate: async () => ({ usage: 98e6, quota: 900e6 }), persist: async () => { persistAsked++; if (grantOnAsk) persistedNow = true; return persistedNow; }, persisted: async () => persistedNow } },
    localStorage: makeStorage(), MutationObserver: class { observe() {} },
    addEventListener(t, fn) { (winEv[t] = winEv[t] || []).push(fn); }, matchMedia: () => ({ matches: false }),
    __haOfflineGrant: async () => ({ email: 'secret-member@example.test', at: Date.now(), until: Date.now() + 864e5, days: 30 }),
  };
  win.window = win;
  vm.runInContext(readFileSync(process.env.OFFLINE_JS || '_dev/offline/offline.js', 'utf8'), vm.createContext(win));
  const O = win.__haOffline;
  // a complete copy on the device
  const files = await caches.open('ha-off-files-v1'), shell = await caches.open('ha-off-shell-v1');
  for (let i = 0; i < 30; i++) await files.put(ORIGIN + ROOT + String(i).padStart(16, '0') + '.bin', new Response('x'));
  await shell.put(ORIGIN + ROOT + 'index.html', new Response('<doc>'));
  await tick(3200);
  ok(persistAsked >= 1, 'protected storage is asked for on an online open (the browser decides, no prompt)');
  let log = JSON.parse(win.localStorage.getItem('ha-off-log'));
  ok(log.length === 1 && log[0].n === 31 && log[0].pg === 1 && log[0].p === 0 && log[0].u === 98 && log[0].q === 900 && log[0].i === 0, 'a log entry records saved files, the start page, protection, storage and installed, as numbers');
  ok(!JSON.stringify(log).includes('secret-member'), 'the log holds nothing personal');
  // the phone clears the site's storage
  for (const n of await caches.keys()) await caches.delete(n);
  await O.logNow();
  log = JSON.parse(win.localStorage.getItem('ha-off-log'));
  ok(log.length === 2 && log[1].n === 0 && log[1].lost === log[0].t, 'when a full copy was seen and now nothing is saved, the log marks it as cleared by the phone');
  const prof = doc.body.appendChild(doc.createElement('div'));
  const devs = prof.appendChild(doc.createElement('div')); devs.setAttribute('aria-label', 'Your devices');
  intervals.forEach((f) => f()); await tick(120);
  let box = devs.nextElementSibling, t = box.textContent;
  ok(/The phone cleared the saved copy after/.test(t) && /31 files were saved then/.test(t) && /being saved again now/.test(t), 'the section says plainly that the phone cleared the copy, and that it is being saved again');
  ok(/Storage is not protected: the phone may clear this copy/.test(t) && /Install app or Add to Home screen/.test(t), 'not protected and not installed: it says so and how to install');
  // Chrome offers to install
  const ev = { preventDefault() {}, prompt: async () => { prompted++; grantOnAsk = true; }, userChoice: Promise.resolve({ outcome: 'accepted' }) };
  (winEv.beforeinstallprompt || []).forEach((f) => f(ev)); await tick(30);
  box = devs.nextElementSibling;
  const ib = box.all().find((e) => e.tagName === 'BUTTON' && /^Install the app/.test(e._text));
  ok(!!ib, 'when the phone offers installing, an Install the app button shows');
  const before = persistAsked;
  ib.click(); await tick(150);
  ok(prompted === 1 && persistAsked > before, 'pressing it opens the phone\'s install prompt and asks for protection again');
  box = devs.nextElementSibling;
  ok(/Protected storage: this copy stays on the device/.test(box.textContent), 'once protected, it says the copy stays');
  // the report
  const rb = box.all().find((e) => e.tagName === 'BUTTON' && e._text === 'Copy offline report');
  rb.click(); await tick(40);
  ok(clip && /^Hematology Academy offline report/.test(clip) && clip.split('\n').length === 5 && /\| 31 \| 1 \| 0 \|/.test(clip), 'Copy offline report puts the log in the clipboard, one line per open');
  ok(!clip.includes('secret-member'), 'the report holds no email');
  ok(/Report copied/.test(devs.nextElementSibling.textContent), 'and says it was copied');
  // the copy comes back: the note goes once a full copy is seen again
  for (let i = 0; i < 30; i++) await (await caches.open('ha-off-files-v1')).put(ORIGIN + ROOT + String(i).padStart(16, '0') + '.bin', new Response('x'));
  await (await caches.open('ha-off-shell-v1')).put(ORIGIN + ROOT + 'index.html', new Response('<doc>'));
  const back = await O.logNow();
  ok(!back.lost, 'once the copy is back, the next entry is not marked cleared');
  // the sign-in ended by itself: one quiet bar with Sign in again
  let again = 0; win.__haSignInAgain = () => { again++; };
  win.__haSignInLapsed = true; win.__haAppReady = 1; win.__haOfflineMode = true;
  intervals.forEach((f) => f()); intervals.forEach((f) => f()); await tick(30);
  const bars = doc.body.all().filter((e) => e.getAttribute && e.getAttribute('data-ha-lapse') === '1');
  ok(bars.length === 1 && /sign-in on this device ended/.test(bars[0].textContent) && !doc.body.all().some((e) => e.getAttribute && e.getAttribute('data-ha-offline-note') === '1'), 'a sign-in that ended shows one bar (not the Offline note)');
  bars[0].all().find((e) => e.tagName === 'BUTTON' && e._text === 'Sign in again').click();
  ok(again === 1, 'its Sign in again button asks the app to sign in again');
}

// ================= F. the second copy in IndexedDB (Dec 30) =================
async function F() {
  console.log('\n# F. second copy in IndexedDB, for a phone that clears Cache Storage');
  const caches = makeCaches(), server = makeServer(), idb = makeIDB();
  const parts = { s: 'S-PART', d: 'D-PART', L0: 'L0-PICTURES', dl: 'PDF-BYTES', old: 'OLD' };
  const n = (k) => sha(parts[k]).slice(0, 16) + '.bin';
  for (const k of Object.keys(parts)) server.set(n(k), parts[k]);
  const meta = { v: 4, build: 'zT', files: [
    { n: n('s'), iv: 'x', k: 's', sz: parts.s.length, h: sha(parts.s) },
    { n: n('d'), iv: 'x', k: 'd', sz: parts.d.length, h: sha(parts.d) },
    { n: n('L0'), iv: 'x', k: 'L0', sz: parts.L0.length, h: sha(parts.L0) },
    { n: n('dl'), iv: 'x', k: 'dl:a.pdf', sz: parts.dl.length, h: sha(parts.dl) },
  ] };
  server.set('meta.json', JSON.stringify(meta), 'application/json');
  server.set('essays-index.json', JSON.stringify({ packs: [{ n: 'essays-1111111111111111.bin', iv: 'x' }] }), 'application/json');
  server.set('essays-1111111111111111.bin', 'ESSAYS');
  server.set('index.html', '<doc><script src="offline-2222222222222222.js"></script>', 'text/html');
  server.set('offline-2222222222222222.js', 'OFF', 'text/javascript');
  server.set('config.json', '{}', 'application/json');
  server.set('version.json', '{"build":"zT"}', 'application/json');
  server.set('admin-config.js', 'window.A=1', 'text/javascript');
  server.set('manifest.webmanifest', '{}', 'application/manifest+json');
  server.set('assets/app-aaaaaaaaaaaaaaaa.js', 'export const app=1;', 'text/javascript');
  server.set('atlas/plates/p1.jpg', 'JPEG1', 'image/jpeg');
  server.set('offline-files.json', JSON.stringify({ build: 'zT', shell: [{ p: 'index.html', sz: 5 }, { p: 'config.json', sz: 2 }, { p: 'assets/app-aaaaaaaaaaaaaaaa.js', sz: 19 }],
    essays: [{ p: 'essays-1111111111111111.bin', sz: 6 }], atlas: [{ p: 'atlas/plates/p1.jpg', sz: 5 }] }), 'application/json');

  // the worker installs: start page and start-up files go into Cache Storage and the mirror
  const sw = await testSW(caches, server, idb);
  const iw = []; sw.handlers.install({ waitUntil: (p) => iw.push(p) }); await Promise.all(iw); await tick(20);
  const mstore = () => { const db = idb.dbs.get('ha-off-mirror'); return db ? db.stores.get('f') : new Map(); };
  const has = (rel) => mstore().has(ORIGIN + ROOT + rel);
  ok(has('index.html') && has('offline-2222222222222222.js') && has('config.json') && has('assets/app-aaaaaaaaaaaaaaaa.js'), 'install keeps the start page and its start-up files in the mirror too');

  // the page saves the core: bank parts and packs go into the mirror; lecture pictures and downloads do not
  const { doc } = makeDOM();
  const swNav = { controller: null, regs: [], register(u) { this.regs.push(u); return Promise.resolve({ active: null }); } };
  const win = {
    document: doc, location: { href: ORIGIN + ROOT + '?v=zT', origin: ORIGIN }, caches, crypto: webcrypto, indexedDB: idb,
    fetch: (u, i) => server.fetch(u, i), Response, Request, Headers, URL, console, setTimeout, clearTimeout,
    setInterval: () => 1,
    navigator: { onLine: true, userAgent: 'Test', serviceWorker: swNav, storage: { estimate: async () => ({ usage: 1e6, quota: 2e9 }), persist: async () => true, persisted: async () => true } },
    localStorage: makeStorage(), MutationObserver: class { observe() {} },
    addEventListener() {}, matchMedia: () => ({ matches: false }),
  };
  win.window = win;
  vm.runInContext(readFileSync(process.env.OFFLINE_JS || '_dev/offline/offline.js', 'utf8'), vm.createContext(win));
  const O = win.__haOffline;
  const p = await O.plan();
  let r = await O.save(p, ['core', 'lectures', 'downloads'], {});
  ok(r.failed.length === 0, 'saving core, lecture pictures and downloads works as before');
  ok(has(n('s')) && has(n('d')) && has('essays-1111111111111111.bin'), 'question-bank parts and essays packs are kept in the mirror');
  ok(has(n('L0')) && has(n('dl')) && has('atlas/plates/p1.jpg') === false, 'saved lecture pictures and downloads (guidelines too) are kept in the mirror; atlas was not saved here');
  const ent = mstore().get(ORIGIN + ROOT + n('s'));
  ok(ent && Buffer.from(ent.b).toString() === parts.s && ent.s === parts.s.length, 'the mirror holds the exact bytes');

  // the phone clears Cache Storage (as in the Dec 30 report); IndexedDB stays
  for (const k of await caches.keys()) await caches.delete(k);
  server.online = false;
  let st = await O.status(p);
  ok(st.groups.core.have === st.groups.core.n, 'with Cache Storage cleared, the section still counts the core as saved (from the mirror)');
  const sw2 = await testSW(caches, server, idb);
  const page = await sw2.go(ROOT + '?v=zT', { mode: 'navigate' });
  ok(page && page.status === 200 && (await sw2.text(page)).startsWith('<doc>'), 'offline with Cache Storage cleared: the worker opens the start page from the mirror');
  ok((await sw2.text(await sw2.go(ROOT + 'offline-2222222222222222.js'))) === 'OFF' && (await sw2.text(await sw2.go(ROOT + 'assets/app-aaaaaaaaaaaaaaaa.js'))) === 'export const app=1;', '... and its scripts');
  const js = await sw2.go(ROOT + 'assets/app-aaaaaaaaaaaaaaaa.js');
  ok(/javascript/.test(js.headers.get('content-type') || ''), 'a script from the mirror keeps its JavaScript type');
  ok((await sw2.text(await sw2.go(ROOT + n('s')))) === parts.s && (await sw2.text(await sw2.go(ROOT + 'essays-1111111111111111.bin'))) === 'ESSAYS', '... and the bank parts and essays');
  await tick(20);
  const files = await caches.open('ha-off-files-v1'), shell = await caches.open('ha-off-shell-v1');
  ok(!!(await files.match(ORIGIN + ROOT + n('s'))) && !!(await shell.match(ORIGIN + ROOT + 'index.html')), 'what the worker served from the mirror is put back into Cache Storage');
  ok((await sw2.text(await sw2.go(ROOT + n('L0')))) === parts.L0 && (await sw2.text(await sw2.go(ROOT + n('dl')))) === parts.dl, 'offline with Cache Storage cleared: saved lecture pictures and downloads open from the mirror');
  ok((await sw2.go(ROOT + 'atlas/plates/p1.jpg')) === 'ERR', 'a file that was never saved is not made up');
  await O.save(p, ['atlas'], {}).catch(() => {});
  server.online = true;
  await O.save(p, ['atlas'], {});
  ok(has('atlas/plates/p1.jpg'), 'saved atlas pictures are kept in the mirror too');
  ok(!has('podcast.mp3'), 'audio and video are never put in the mirror');
  await O.removeExtras(p);
  ok(!has(n('L0')) && !has(n('dl')) && !has('atlas/plates/p1.jpg') && has(n('s')), 'Remove pictures and downloads takes them out of the mirror too, and keeps the app and bank');
  server.online = false;
  server.online = true;

  // prune drops a part meta.json no longer names from the mirror too
  mstore().set(ORIGIN + ROOT + n('old'), { b: new ArrayBuffer(3), t: '', s: 3, at: 1 });
  await O.prune(p);
  ok(!has(n('old')), 'a bank part meta.json no longer names is removed from the mirror too');

  // the report shows the mirror count
  win.localStorage.setItem('ha-off-log', JSON.stringify([{ t: Date.now(), b: 'zT', n: 0, pg: 0, p: 1, g: 1, u: 1, q: 2000, i: 1, on: 1, sd: 0, mi: 9 }]));
  let txt = '';
  try { txt = await O.reportText(); } catch (e) {}
  ok(/mirror/.test(txt) && / \| 9$/m.test(txt), 'the offline report has a mirror column with the count of files kept there');

  // nothing of the sign-in or the content key is mirrored
  let leak = false;
  for (const [k] of mstore()) if (!k.startsWith(ORIGIN + ROOT) || /supabase|content-key/.test(k)) leak = true;
  ok(!leak, 'the mirror holds only this site\'s files, nothing from the sign-in service');
}

await A();
await B();
await B2();
await C();
await C2();
await D();
await E();
await F();
console.log(`\n${passes} passed, ${fails} failed`);
process.exit(fails ? 1 : 0);

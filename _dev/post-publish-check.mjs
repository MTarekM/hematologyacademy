#!/usr/bin/env node
// Post-publish check: open the LIVE page in a browser and look at it.
//
// Why this exists: on 2026-12-20 a file-fetch check reported the site healthy while the page was
// booting unstyled - assets/index-90b32409.css, the stylesheet index.html links, had been deleted
// and answered 404. Fetching the files the entry imports cannot see a <link rel=stylesheet> that
// never loaded. This loads the page the way a student does and fails on what it sees.
//
// Usage:  node _dev/post-publish-check.mjs [--url URL] [--allow path1,path2]
// Default URL is the live origin. --allow lists same-origin paths whose 4xx is expected.
//
// Fails, loudly, when:
//   - the page parses no stylesheet, or any same-origin stylesheet/icon/manifest answers >= 400
//   - the entry named by ha-entry does not answer 200
//   - the page's ha-build disagrees with version.json on the origin
//   - the page throws, or the body renders empty
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const TARGET = arg('url', 'https://mtarekm.github.io/hematologyacademy/');
// config.json is deliberately not published: the page fetches it and handles its absence, and it
// must never carry keys into the repository. Anything else answering 4xx is a defect.
const DEFAULT_ALLOW = ['config.json'];
const ALLOW = new Set(DEFAULT_ALLOW.concat((arg('allow', '') || '').split(',').map((s) => s.trim()).filter(Boolean)));
const U = new URL(TARGET);
const ORIGIN = U.origin + U.pathname.replace(/[^/]*$/, '');

const fails = [];
const fail = (m) => { fails.push(m); console.log('FAIL  ' + m); };
const pass = (m) => console.log('PASS  ' + m);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const port = 9330 + Math.floor(Math.random() * 200);
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'ppcheck-'));
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--disable-gpu',
  '--disable-dev-shm-usage', '--remote-debugging-port=' + port, '--user-data-dir=' + prof,
  '--window-size=980,1600', 'about:blank'], { stdio: 'ignore' });

let list = null;
for (let i = 0; i < 80; i++) { try { const r = await fetch('http://127.0.0.1:' + port + '/json/list'); list = await r.json(); if (list && list.length) break; } catch {} await sleep(300); }
if (!list) { console.log('FAIL  the browser did not start'); console.log('RESULT FAILED'); process.exit(1); }
const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));
let id = 0; const pending = new Map(); const responses = []; const errors = [];
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === 'Network.responseReceived') {
    const r = m.params.response;
    if (r.url.startsWith(ORIGIN)) responses.push({ status: r.status, url: r.url.replace(ORIGIN, ''), type: m.params.type });
  }
  if (m.method === 'Runtime.exceptionThrown') {
    const d = m.params.exceptionDetails;
    errors.push(String((d.exception && (d.exception.description || d.exception.value)) || d.text || '').slice(0, 200));
  }
});
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => {
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
  return r.result && r.result.result ? r.result.result.value : null;
};

await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 980, height: 1600, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url: TARGET });
await sleep(9000);

const page = JSON.parse(await ev(`JSON.stringify({
  title: document.title,
  build: (document.querySelector('meta[name=ha-build]')||{}).content || '',
  entry: (document.querySelector('meta[name=ha-entry]')||{}).content || '',
  bodyChars: document.body.innerText.trim().length,
  styleSheets: [...document.styleSheets].map(s => { try { return s.cssRules.length } catch (e) { return -1 } }),
  font: getComputedStyle(document.body).fontFamily,
  links: [...document.querySelectorAll('link[rel~=stylesheet],link[rel~=icon],link[rel=manifest],link[rel=apple-touch-icon]')].map(l => l.getAttribute('href'))
})`));

if (!page.bodyChars) fail('the body renders empty'); else pass(`the body renders ${page.bodyChars} chars`);

const parsed = page.styleSheets.filter((n) => n > 0).length;
if (!page.styleSheets.length) fail('the page parsed no stylesheet at all');
else if (!parsed) fail(`none of the ${page.styleSheets.length} stylesheets parsed any rules`);
else pass(`${parsed} of ${page.styleSheets.length} stylesheets parsed rules; body font ${page.font}`);

const bad = responses.filter((r) => r.status >= 400 && !ALLOW.has(r.url));
for (const b of bad) fail(`${b.status} ${b.url} (${b.type})`);
if (!bad.length) pass(`no 4xx on any same-origin request (${responses.length} responses)`);
const cssLinked = (page.links || []).filter((h) => h && /\.css(\?|$)/.test(h));
if (cssLinked.length && !responses.some((r) => r.status === 200 && /\.css(\?|$)/.test(r.url))) {
  fail('the page links a stylesheet but no stylesheet answered 200');
}

if (!page.entry) fail('the page carries no ha-entry meta');
else {
  const entryPath = page.entry.replace(/^\.\//, '');
  const r = await fetch(ORIGIN + entryPath, { cache: 'no-store' });
  const buf = Buffer.from(await r.arrayBuffer());
  if (r.status !== 200) fail(`the served entry ${entryPath} answers ${r.status}`);
  else pass(`the served entry ${entryPath} answers 200 at ${buf.length} B`);
}

try {
  const v = await (await fetch(ORIGIN + 'version.json', { cache: 'no-store' })).json();
  if (v.build !== page.build) fail(`page ha-build ${page.build} != version.json ${v.build}`);
  else pass(`page ha-build ${page.build} == version.json ${v.build}`);
} catch (e) { fail('version.json is unreadable on the origin'); }

if (errors.length) errors.slice(0, 3).forEach((e) => fail('page threw: ' + e));
else pass('the page threw nothing');

const shot = await send('Page.captureScreenshot', { format: 'png' });
const out = '/downloads/post-publish-' + new Date().toISOString().replace(/[:.]/g, '-') + '.png';
if (shot.result && shot.result.data) { fs.writeFileSync(out, Buffer.from(shot.result.data, 'base64')); console.log('shot  ' + out); }

console.log('RESULT ' + (fails.length ? 'FAILED' : 'OK'));
chrome.kill();
process.exit(fails.length ? 1 : 0);

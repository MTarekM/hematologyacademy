// ---- Report bank (z1062) ----
// Two uses of the site's own morphology report bank, both in this browser and neither sending anything:
// 1. Bank match. The shrunk image is fingerprinted here and compared with the fingerprints of the bank's
//    own images (morph-match-*.json, built by _dev/morph-match/build_index.py with the same steps). A
//    match shows the bank's report at once and uses none of the daily allowance.
// 2. Similar bank reports. Once the AI report arrives, the three bank reports whose wording is closest
//    to it are listed under it, so the reader can check the AI against reports written for the bank.
const MATCH_INDEX = './__MATCH__';
const REPORTS_MODULE = './assets/__REPORTS__';
const MATCH_MAX = 24, MATCH_GAP = 5;
let matchRows = null, bankReports = null, bankDocs = null;
const hexBytes = (h) => { const a = new Uint8Array(h.length / 2); for (let i = 0; i < a.length; i++) a[i] = parseInt(h.substr(i * 2, 2), 16); return a; };
async function loadMatch() {
  if (!matchRows) {
    const j = await (await fetch(MATCH_INDEX)).json();
    matchRows = j.rows.map(([k, b, c]) => ({ k, b: hexBytes(b), c: hexBytes(c) }));
  }
  return matchRows;
}
async function loadReports() {
  if (!bankReports) {
    const m = await import(REPORTS_MODULE);
    bankReports = Object.values(m).find((v) => v && typeof v === 'object');
  }
  return bankReports;
}
function boxgrid(g, w, h, W, H) {
  const out = new Float64Array(W * H);
  for (let y = 0; y < H; y++) {
    const y0 = Math.floor(y * h / H), y1 = Math.max(y0 + 1, Math.floor((y + 1) * h / H));
    for (let x = 0; x < W; x++) {
      const x0 = Math.floor(x * w / W), x1 = Math.max(x0 + 1, Math.floor((x + 1) * w / W));
      let s = 0;
      for (let yy = y0; yy < y1; yy++) for (let xx = x0; xx < x1; xx++) s += g[yy * w + xx];
      out[y * W + x] = s / ((y1 - y0) * (x1 - x0));
    }
  }
  return out;
}
// data: RGBA bytes, w x h. Same steps as fingerprint.py: trim flat borders, then a 17x16 grey gradient
// hash (256 bits) and a 4x4 mean colour grid per channel.
function fingerprint(data, w, h) {
  const m = new Float64Array(w * h);
  for (let i = 0; i < w * h; i++) m[i] = (data[i * 4] + data[i * 4 + 1] + data[i * 4 + 2]) / 3;
  const tol = 12;
  const rowFlat = (y, l, r, ref) => { for (let x = l; x < r; x++) if (Math.abs(m[y * w + x] - ref) >= tol) return false; return true; };
  const colFlat = (x, t, b, ref) => { for (let y = t; y < b; y++) if (Math.abs(m[y * w + x] - ref) >= tol) return false; return true; };
  let t = 0, b = h, l = 0, r = w, ref = m[0];
  while (t < b - 8 && rowFlat(t, l, r, ref)) t++;
  ref = m[(b - 1) * w];
  while (b > t + 8 && rowFlat(b - 1, l, r, ref)) b--;
  ref = m[t * w];
  while (l < r - 8 && colFlat(l, t, b, ref)) l++;
  ref = m[t * w + r - 1];
  while (r > l + 8 && colFlat(r - 1, t, b, ref)) r--;
  const cw = r - l, ch = b - t;
  const gy = new Float64Array(cw * ch), R = new Float64Array(cw * ch), G = new Float64Array(cw * ch), B = new Float64Array(cw * ch);
  for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
    const i = ((y + t) * w + (x + l)) * 4, j = y * cw + x;
    R[j] = data[i]; G[j] = data[i + 1]; B[j] = data[i + 2];
    gy[j] = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
  }
  const g = boxgrid(gy, cw, ch, 17, 16);
  const bits = new Uint8Array(32);
  let n = 0;
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++, n++) if (g[y * 17 + x + 1] > g[y * 17 + x]) bits[n >> 3] |= 128 >> (n & 7);
  const col = new Uint8Array(48);
  [R, G, B].forEach((ch_, c) => { const q = boxgrid(ch_, cw, ch, 4, 4); for (let i = 0; i < 16; i++) col[c * 16 + i] = Math.max(0, Math.min(255, Math.round(q[i]))); });
  return { b: bits, c: col };
}
const POP = new Uint8Array(256).map((_, i) => { let c = 0, v = i; while (v) { c += v & 1; v >>= 1; } return c; });
// Best bank image for a fingerprint, accepted only when it is close and clearly closer than any image
// that carries a different report. Returns {key, score} or null.
function bestMatch(fp, rows, reports) {
  const s = rows.map((r) => {
    let h = 0; for (let i = 0; i < 32; i++) h += POP[fp.b[i] ^ r.b[i]];
    let c = 0; for (let i = 0; i < 48; i++) c += Math.abs(fp.c[i] - r.c[i]);
    return h + c / 48;
  });
  let bi = 0; for (let i = 1; i < s.length; i++) if (s[i] < s[bi]) bi = i;
  const text = reports[rows[bi].k];
  let second = Infinity;
  for (let i = 0; i < s.length; i++) if (i !== bi && reports[rows[i].k] !== text && s[i] < second) second = s[i];
  if (s[bi] <= MATCH_MAX && second - s[bi] >= MATCH_GAP) return { key: rows[bi].k, score: s[bi] };
  return null;
}
function sourceOf(key) {
  const p = key.split(':')[0];
  if (p === 'bca' || p === 'bly' || p === 'bmy') return 'Atlas plate';
  if (p === 'ash') return 'ASH Image Bank';
  if (p === 'a') return 'Clinical Hematology Atlas';
  return 'Morphology bank';
}
const imgOf = (key) => { const p = key.split(':'); return (p[0] === 'bca' || p[0] === 'bly' || p[0] === 'bmy') ? './atlas/' + p[1] : ''; };
function interpretation(text) {
  const m = String(text).match(/Interpretation:\s*(.+?\.)(?=\s+[A-Z]|\s*$)/);
  return m ? m[1] : String(text).slice(0, 160) + '...';
}
async function tryBankMatch(canvas) {
  $('bank').hidden = true;
  try {
    const [rows, reports] = await Promise.all([loadMatch(), loadReports()]);
    const fp = fingerprint(canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height);
    const hit = bestMatch(fp, rows, reports);
    if (!hit) return;
    $('bankSrc').textContent = sourceOf(hit.key);
    $('bankReport').textContent = reports[hit.key];
    $('bank').hidden = false;
  } catch (e) { try { console.warn('bank match', e); } catch (_) {} }
}
const STOP = new Set('with that this from which there their these those than then into onto over under between within without would could should about above below other another while where whose being been have were also only more most many much such each both either neither cells cell field image teaching diagnosis interpretation confirmation argues against rather finding shows show seen sits lies small large'.split(' '));
const words = (s) => (String(s).toLowerCase().match(/[a-z\u00e0-\u00ff][a-z\u00e0-\u00ff-]{3,}/g) || []).filter((w) => !STOP.has(w));
async function showSimilar(text) {
  $('similar').hidden = true; $('simList').textContent = '';
  try {
    const reports = await loadReports();
    if (!bankDocs) {
      const df = new Map(); const docs = [];
      for (const [k, v] of Object.entries(reports)) {
        const tf = new Map(); for (const w of words(v)) tf.set(w, (tf.get(w) || 0) + 1);
        docs.push({ k, tf, len: [...tf.values()].reduce((a, b) => a + b, 0) });
        for (const w of tf.keys()) df.set(w, (df.get(w) || 0) + 1);
      }
      const avg = docs.reduce((a, d) => a + d.len, 0) / docs.length;
      bankDocs = { docs, df, avg, N: docs.length };
    }
    const q = [...new Set(words(text))];
    const { docs, df, avg, N } = bankDocs;
    const idf = new Map(q.map((w) => [w, Math.log(1 + (N - (df.get(w) || 0) + 0.5) / ((df.get(w) || 0) + 0.5))]));
    const top = docs.map((d) => {
      let s = 0;
      for (const w of q) { const f = d.tf.get(w); if (f) s += idf.get(w) * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * d.len / avg)); }
      return [s, d.k];
    }).sort((a, b) => b[0] - a[0]);
    const seen = new Set(), pickd = [];
    for (const [s, k] of top) { if (s <= 0 || seen.has(reports[k])) continue; seen.add(reports[k]); pickd.push(k); if (pickd.length === 3) break; }
    if (!pickd.length) return;
    for (const k of pickd) {
      const li = document.createElement('details'); li.className = 'sim';
      const sm = document.createElement('summary');
      const tg = document.createElement('span'); tg.className = 'tag'; tg.textContent = sourceOf(k);
      sm.appendChild(tg); sm.appendChild(document.createTextNode(interpretation(reports[k])));
      li.appendChild(sm);
      const src = imgOf(k);
      if (src) { const im = document.createElement('img'); im.className = 'prev'; im.loading = 'lazy'; im.alt = ''; im.src = src; li.appendChild(im); }
      const body = document.createElement('div'); body.className = 'report'; body.textContent = reports[k];
      li.appendChild(body);
      $('simList').appendChild(li);
    }
    $('similar').hidden = false;
  } catch (e) { try { console.warn('similar reports', e); } catch (_) {} }
}
// ---- end report bank ----

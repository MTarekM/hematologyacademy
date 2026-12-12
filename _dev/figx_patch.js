// Replace the figure SVGs inside the app chunk's Gb object.
// usage: node figx_patch.js APP BUNDLE OUT
// Proof: re-serialising the SERVED figure object with this serialiser reproduces the served
// literal byte for byte, so rebuilding it from the bundle is a controlled change.
const fs = require('fs');
const [app, bundle, out] = process.argv.slice(2);
const s = fs.readFileSync(app, 'utf8');
const B = JSON.parse(fs.readFileSync(bundle, 'utf8'));
const start = s.indexOf('Gb={');
if (start < 0) throw new Error('STOP: Gb={ not found');
const litStart = start + 3;
let j = litStart, depth = 0, q = null, key = null, spans = {}, last = null;
for (; j < s.length; j++) {
  const c = s[j];
  if (q) {
    if (c === '\\') { j++; continue; }
    if (c === q) {
      q = null;
      if (depth === 1) {
        if (key === null) key = s.slice(last + 1, j);
        else { spans[key] = { a: last, b: j + 1, q: s[last] }; key = null; }
      }
    }
    continue;
  }
  if (c === '"' || c === "'" || c === '`') { q = c; last = j; continue; }
  if (c === '{') depth++;
  else if (c === '}') { depth--; if (depth === 0) { j++; break; } }
}
const lit = s.slice(litStart, j);
const obj = eval('(' + lit + ')');
const keys = Object.keys(obj);
if (keys.length !== Object.keys(B).length || keys.some(k => !(k in B)))
  throw new Error('STOP: the chunk figure keys and the bundle keys differ');
function quote(v, qc) {
  let o = v.replace(/\\/g, '\\\\');
  if (qc === "'") o = o.replace(/'/g, "\\'");
  else if (qc === '"') o = o.replace(/"/g, '\\"');
  else o = o.replace(/`/g, '\\`').replace(/\$\{/g, '\\${');
  return qc + o + qc;
}
const ser = o => '{' + keys.map(k => JSON.stringify(k) + ':' + quote(o[k], spans[k].q)).join(',') + '}';
if (ser(obj) !== lit) throw new Error('STOP: the serialiser does not reproduce the served literal');
const changed = keys.filter(k => obj[k] !== B[k]).sort();
const nObj = {};
for (const k of keys) nObj[k] = B[k];
const newLit = ser(nObj);
const restored = {};
for (const k of keys) restored[k] = changed.includes(k) ? obj[k] : B[k];
if (ser(restored) !== lit) throw new Error('STOP: restoring the served figures does not reproduce the served literal');
const ns = s.slice(0, litStart) + newLit + s.slice(j);
const check = eval('(' + ns.slice(litStart, litStart + newLit.length) + ')');
const mismatch = keys.filter(k => check[k] !== B[k]);
if (mismatch.length) throw new Error('STOP: new object mismatches the bundle: ' + mismatch.join(','));
if (ns.length !== s.length - lit.length + newLit.length) throw new Error('STOP: length bookkeeping');
fs.writeFileSync(out, ns);
console.log(JSON.stringify({ keys: keys.length, changed, before: s.length, after: ns.length,
  literal_before: lit.length, literal_after: newLit.length, mismatches: mismatch.length,
  containment: ser(restored) === lit }));

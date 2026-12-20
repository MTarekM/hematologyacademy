#!/usr/bin/env node
// Splice the report map increment into the served app chunk and nothing else.
//
//   node _dev/splice_report_map_2026-12-17.mjs --chunk assets/app-d922b90b.js \
//        --increment /downloads/reports-merged-increment1-nodrop-2026-12-17-d0626037.json \
//        --out assets/app-<newsha8>.js [--apply]
//
// Without --apply it only measures and prints. With --apply it writes the new chunk and asserts:
//   every key outside the map literal is byte-identical
//   every served member text other than the seven replaced values is byte-identical
//   the new object equals: served non-ash keys unchanged, served ash keys with the increment's
//   value, plus the increment's new keys appended in sorted order
import fs from 'fs';
import crypto from 'crypto';

const argv = process.argv.slice(2);
const arg = (n, d) => { const i = argv.indexOf('--' + n); return i < 0 ? d : argv[i + 1]; };
const has = (n) => argv.includes('--' + n);

const chunkPath = arg('chunk', 'assets/app-d922b90b.js');
const incPath = arg('increment');
const outPath = arg('out');
const apply = has('apply');

const s = fs.readFileSync(chunkPath, 'utf8');
const inc = JSON.parse(fs.readFileSync(incPath, 'utf8'));

function spanBrace(str, start) {
  let depth = 0, instr = null, esc = false;
  for (let j = start; j < str.length; j++) {
    const c = str[j];
    if (instr) { if (esc) esc = false; else if (c === '\\') esc = true; else if (c === instr) instr = null; }
    else if (c === '"' || c === "'" || c === '`') instr = c;
    else if (c === '{') depth++;
    else if (c === '}') { depth--; if (depth === 0) return j + 1; }
  }
  throw new Error('unterminated object');
}

const declAt = s.indexOf('var Ro={');
if (declAt < 0) throw new Error('no "var Ro={" in the chunk');
const t0 = s.indexOf('{', declAt);
const end = spanBrace(s, t0);
const lit = s.slice(t0, end);
const old = new Function('return (' + lit + ')')();
const oldKeys = Object.keys(old);

// every member's value text must be JSON.stringify of the parsed value, or the serialisation differs
const problems = [];
let pos = 0, checked = 0;
for (const k of oldKeys) {
  const quoted = '"' + k.replace(/"/g, '\\"') + '":';
  let at = lit.indexOf(quoted, pos);
  if (at < 0) at = lit.indexOf(k + ':', pos);
  if (at < 0) { problems.push('member not found: ' + k); continue; }
  const vAt = at + (lit.slice(at).startsWith('"') ? quoted.length : k.length + 1);
  const want = JSON.stringify(old[k]);
  if (!lit.startsWith(want, vAt)) { problems.push('value text is not JSON.stringify: ' + k); continue; }
  const after = lit[vAt + want.length];
  if (after !== ',' && after !== '}') { problems.push('member does not end at a separator: ' + k); continue; }
  pos = vAt + want.length;
  checked++;
}
if (problems.length) {
  console.log('REFUSED: ' + problems.length + ' member(s) do not match the JSON convention');
  console.log(problems.slice(0, 5).join('\n'));
  process.exit(1);
}
console.log('members checked %d of %d; every value is JSON.stringify of its parsed value', checked, oldKeys.length);

const oldAsh = oldKeys.filter((k) => k.startsWith('ash:'));
const changed = oldAsh.filter((k) => inc[k] !== undefined && old[k] !== inc[k]);
const lost = oldAsh.filter((k) => inc[k] === undefined);
const added = Object.keys(inc).filter((k) => old[k] === undefined).sort();
const identical = oldAsh.filter((k) => inc[k] !== undefined && old[k] === inc[k]);
console.log('served ash keys %d | identical %d | changed %d | new %d | lost %d', oldAsh.length, identical.length, changed.length, added.length, lost.length);
if (lost.length) { console.log('REFUSED: the increment drops served keys:', lost.slice(0, 5)); process.exit(1); }
const nonAsh = Object.keys(inc).filter((k) => !k.startsWith('ash:'));
if (nonAsh.length) { console.log('REFUSED: the increment carries non-ash keys:', nonAsh.slice(0, 5)); process.exit(1); }
const badInc = Object.entries(inc).filter(([, v]) => typeof v !== 'string' || v.length === 0);
if (badInc.length) { console.log('REFUSED: increment has non-string or empty values:', badInc.slice(0, 5)); process.exit(1); }

// build the new literal: replace the seven values in place, append the new keys, keep every other byte
let newLit = lit;
for (const k of changed) {
  const quoted = '"' + k + '":';
  const at = newLit.indexOf(quoted);
  if (at < 0) throw new Error('changed key not found: ' + k);
  const vAt = at + quoted.length;
  const oldText = JSON.stringify(old[k]);
  if (!newLit.startsWith(oldText, vAt)) throw new Error('value text mismatch for ' + k);
  newLit = newLit.slice(0, vAt) + JSON.stringify(inc[k]) + newLit.slice(vAt + oldText.length);
}
const tail = newLit.length - 1; // the closing brace
if (newLit[tail] !== '}') throw new Error('literal does not end with a brace');
const appended = added.map((k) => JSON.stringify(k) + ':' + JSON.stringify(inc[k])).join(',');
newLit = newLit.slice(0, tail) + ',' + appended + '}';

const fresh = new Function('return (' + newLit + ')')();
const freshKeys = Object.keys(fresh);
const want = oldKeys.concat(added);
if (freshKeys.length !== want.length) throw new Error('key count ' + freshKeys.length + ' != ' + want.length);
for (let i = 0; i < want.length; i++) if (freshKeys[i] !== want[i]) throw new Error('key order differs at ' + i + ': ' + freshKeys[i]);
for (const k of want) {
  const expect = old[k] === undefined ? inc[k] : (k.startsWith('ash:') ? inc[k] : old[k]);
  if (fresh[k] !== expect) throw new Error('value mismatch for ' + k);
}
console.log('new object: %d keys (served %d + new %d), every value as intended, order preserved', freshKeys.length, oldKeys.length, added.length);

const outBytes = Buffer.from(s.slice(0, t0) + newLit + s.slice(end), 'utf8');
const sha = crypto.createHash('sha256').update(outBytes).digest('hex');
console.log('outside the literal: prefix %d B and suffix %d B copied verbatim', t0, s.length - end);
console.log('old chunk %d B sha %s', Buffer.byteLength(s, 'utf8'), crypto.createHash('sha256').update(Buffer.from(s, 'utf8')).digest('hex').slice(0, 16));
console.log('new chunk %d B sha %s (name app-%s.js)', outBytes.length, sha.slice(0, 16), sha.slice(0, 16));
console.log('map literal: %d B -> %d B', Buffer.byteLength(lit, 'utf8'), Buffer.byteLength(newLit, 'utf8'));

if (apply) {
  if (!outPath) throw new Error('--out is required with --apply');
  if (!outPath.includes(sha.slice(0, 8))) throw new Error('--out must be named from the new sha: app-' + sha.slice(0, 8) + '.js');
  if (fs.existsSync(outPath)) throw new Error('refusing to overwrite ' + outPath);
  fs.writeFileSync(outPath, outBytes);
  const back = fs.readFileSync(outPath);
  if (crypto.createHash('sha256').update(back).digest('hex') !== sha) throw new Error('written file does not hash to its name');
  console.log('WROTE ' + outPath);
}

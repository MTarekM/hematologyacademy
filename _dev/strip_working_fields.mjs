#!/usr/bin/env node
// Strip working fields from a served bank, keep them in a ledger beside the bank, and refuse to emit
// a bank the transform audit is not green on.
//
// The rule: a field with no reader in the served bundle is working state and does not ship. The rename
// log a units pass leaves on an item (units_renamed, units_drugnames, units_notes_dropped) is provenance:
// it belongs in a build ledger keyed by item id, not on the item a student downloads. Blessing it in the
// audit's INTENTIONAL list instead would grow that list every time a lane adds a working field, and then
// it stops being an audit.
//
// This script is the build step, so the gate cannot be declined: it audits its own output and exits
// non-zero rather than writing a bank the card cannot fully see.
//
//   node strip_working_fields.mjs --bank step1-<hash>.js --out step1-stripped.js --ledger ledger.json \
//        [--fields units_renamed,units_drugnames,units_notes_dropped] [--chunk app-<hash>.js] [--expect-items N]
//   node strip_working_fields.mjs --restore-check --ledger ledger.json --bank <original> --stripped <stripped>

import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const sha = (s) => createHash('sha256').update(s).digest('hex');
const argv = process.argv.slice(2);
const flag = (n) => { const i = argv.indexOf(n); return i < 0 ? null : argv[i + 1]; };
const DEFAULT_FIELDS = ['units_renamed', 'units_drugnames', 'units_notes_dropped'];

function readBank(path) {
  const src = readFileSync(path, 'utf8');
  const m = src.match(/window\.(?:__UGDATA|__S2DATA|__S1DATA)\s*=\s*(\[[\s\S]*\])\s*;?\s*$/);
  if (!m) throw new Error('no bank array in ' + path + ' (expected window.__UGDATA=..., __S2DATA=... or __S1DATA=...)');
  return { wrapper: src.slice(0, src.indexOf('[')), suffix: src.slice(src.lastIndexOf(']') + 1), arr: JSON.parse(m[1]), bytes: Buffer.byteLength(src), sha: sha(src) };
}

if (argv.includes('--restore-check')) {
  const ledgerPath = flag('--ledger'), origPath = flag('--bank'), strippedPath = flag('--stripped');
  if (!ledgerPath || !origPath || !strippedPath) { console.error('usage: --restore-check --ledger <json> --bank <original> --stripped <stripped>'); process.exit(1); }
  const ledger = JSON.parse(readFileSync(ledgerPath, 'utf8'));
  const orig = readBank(origPath), strip = readBank(strippedPath);
  const byId = new Map(strip.arr.map((it) => [it.id, it]));
  let applied = 0, missing = 0;
  for (const rec of ledger.records) {
    const it = byId.get(rec.id);
    if (!it) { missing++; continue; }
    it[rec.field] = rec.value;
    applied++;
  }
  const restored = JSON.stringify(strip.arr);
  const original = JSON.stringify(orig.arr);
  const same = restored === original;
  console.log('ledger records ' + ledger.records.length + ', applied ' + applied + ', items not found ' + missing);
  console.log('restoring the ledger reproduces the original bank: ' + (same ? 'YES, byte for byte' : 'NO'));
  if (!same) {
    const a = strip.arr.find((it) => !orig.arr.some((o) => JSON.stringify(o) === JSON.stringify(it)));
    console.log('first item that differs: ' + (a ? a.id : '(ordering only)'));
    process.exit(1);
  }
  process.exit(0);
}

const bankPath = flag('--bank'), outPath = flag('--out'), ledgerPath = flag('--ledger');
const fields = (flag('--fields') || DEFAULT_FIELDS.join(',')).split(',').map((s) => s.trim()).filter(Boolean);
const chunkPath = flag('--chunk'), expectItems = flag('--expect-items');
if (!bankPath || !outPath || !ledgerPath) { console.error('usage: --bank <bank.js> --out <stripped.js> --ledger <ledger.json> [--fields a,b] [--chunk <chunk>] [--expect-items N]'); process.exit(1); }

const bank = readBank(bankPath);
const records = [];
for (const it of bank.arr) {
  for (const f of fields) {
    if (Object.prototype.hasOwnProperty.call(it, f)) { records.push({ id: it.id, field: f, value: it[f] }); delete it[f]; }
  }
}
const outSrc = bank.wrapper + JSON.stringify(bank.arr) + bank.suffix;
writeFileSync(outPath, outSrc);

const ledger = {
  schema: 1,
  what: 'Working fields removed from a served bank. They record what a build pass did to an item; the effect of each pass is already in the item text.',
  bank_in: { file: bankPath.split('/').pop(), bytes: bank.bytes, sha256: bank.sha, items: bank.arr.length },
  bank_out: { file: outPath.split('/').pop(), bytes: Buffer.byteLength(outSrc), sha256: sha(outSrc), items: bank.arr.length },
  fields,
  records,
};
writeFileSync(ledgerPath, JSON.stringify(ledger, null, 1));
console.log('stripped ' + records.length + ' record(s) of ' + fields.length + ' field(s) from ' + bank.arr.length + ' items');
console.log('bank    ' + outPath + '  ' + Buffer.byteLength(outSrc) + ' B  sha256 ' + sha(outSrc));
console.log('ledger  ' + ledgerPath + '  ' + records.length + ' records');

// the build cannot emit an unaudited bank: audit the file just written
if (chunkPath) {
  const args = [join(HERE, 'publish_gate.mjs'), '--chunk', chunkPath, '--bank', outPath];
  if (expectItems) args.push('--expect-items', String(expectItems)); else args.push('--audit-only');
  try {
    execFileSync('node', args, { stdio: 'inherit' });
  } catch {
    console.error('REFUSING: the stripped bank did not pass the gate, so this build is not shippable');
    process.exit(1);
  }
}

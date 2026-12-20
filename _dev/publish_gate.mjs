#!/usr/bin/env node
// The build's gate, not the checklist's. Run this on the exact files about to be published,
// before publishing them, and let it be what fails.
//
// Why it exists: audit_to_fields.mjs is a checklist step today. It runs after a publish, from a
// different lane, and only if somebody remembers. The transform it guards fails silently by
// construction - to() rebuilds each item from an allow-list, so a new field simply never reaches
// the card and nothing errors.
//
// What this adds on top of the audit:
//   1. it runs against the files being published, so the build is what fails;
//   2. it pins the item count per bank, so a swap that stays green still fails;
//   3. it names one reason on the first line, which is what a build log needs.
//
//   node publish_gate.mjs --chunk <chunk.js> --bank <bank.js> --expect-items <n> [--bank ... --expect-items ...]
//   node publish_gate.mjs --self-test
//
// Exit 0 only when every bank passes and every count matches. Exit 1 otherwise.

import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const AUDIT = join(HERE, 'audit_to_fields.mjs');

const argv = process.argv.slice(2);
const pairs = [];
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--bank') pairs.push({ bank: argv[i + 1], expect: null });
  else if (argv[i] === '--expect-items') { if (!pairs.length) fail('--expect-items before any --bank'); pairs[pairs.length - 1].expect = Number(argv[i + 1]); }
}
const chunk = argv.includes('--chunk') ? argv[argv.indexOf('--chunk') + 1] : null;
const auditOnly = argv.includes('--audit-only');

function fail(reason) { console.error('GATE FAILED: ' + reason); process.exit(1); }

function audit(chunkPath, bankPaths) {
  try {
    const out = execFileSync('node', [AUDIT, '--chunk', chunkPath, ...bankPaths.flatMap((b) => ['--bank', b])], { encoding: 'utf8' });
    return { ok: true, out };
  } catch (e) {
    return { ok: false, out: String(e.stdout || '') + String(e.stderr || '') };
  }
}
function count(bankPath) {
  const src = readFileSync(bankPath, 'utf8');
  const arr = JSON.parse(src.slice(src.indexOf('['), src.lastIndexOf(']') + 1));
  return arr.length;
}

if (argv.includes('--self-test')) {
  const dir = mkdtempSync(join(tmpdir(), 'gate-'));
  const item = (extra = {}) => ({ id: 'x1', n: '1', stem: 's', options: ['a', 'b'], answer: 0, explanation: 'e', topic: 't', source: 's', ...extra });
  const bankOk = join(dir, 'bank-ok.js'), bankBad = join(dir, 'bank-bad.js'), chunkF = join(dir, 'chunk.js');
  writeFileSync(bankOk, 'window.__B=' + JSON.stringify([item(), item({ id: 'x2' })]) + ';');
  writeFileSync(bankBad, 'window.__B=' + JSON.stringify([item(), item({ id: 'x2', brand_new_field: 'v' })]) + ';');
  writeFileSync(chunkF, 'function to(t){let a=String(t.topic||"");return{n:t.id,stem:t.stem,ask:t.ask||"",options:t.options,answer:t.answer,rationale:t.explanation,source:t.source,topic:a}}');
  const clean = audit(chunkF, [bankOk]);
  const dirty = audit(chunkF, [bankBad]);
  const rows = [
    ['a clean bank passes the audit', clean.ok === true],
    ['a bank with one unaccounted field fails the audit', dirty.ok === false],
    ['and the failure names the field', /UNACCOUNTED brand_new_field/.test(dirty.out)],
    ['the item count is read from the bank, not from the file name', count(bankOk) === 2],
  ];
  let bad = 0;
  for (const [what, okv] of rows) { console.log((okv ? '  PASS ' : '  FAIL ') + what); if (!okv) bad++; }
  console.log(bad ? 'SELF-TEST FAILED' : 'SELF-TEST OK: the gate fails on an unaccounted field and passes on a clean bank');
  process.exit(bad ? 1 : 0);
}

if (!chunk) fail('no --chunk given');
if (!pairs.length) fail('no --bank given');
if (!auditOnly) for (const p of pairs) if (!Number.isFinite(p.expect)) fail('--bank ' + p.bank + ' has no --expect-items');

const res = audit(chunk, pairs.map((p) => p.bank));
if (!res.ok) {
  const named = (res.out.match(/UNACCOUNTED \w+/g) || []).slice(0, 3).join(', ');
  fail('a field on the served items is invisible to the card' + (named ? ' (' + named + ')' : ''));
}
for (const p of pairs) {
  if (auditOnly) { console.log('  ' + p.bank + ': ' + count(p.bank) + ' items, every field accounted for (count not pinned)'); continue; }
  const got = count(p.bank);
  if (got !== p.expect) fail(p.bank + ' has ' + got + ' items, expected ' + p.expect + ' - a bank changed shape, so its transform was not checked');
  console.log('  ' + p.bank + ': ' + got + ' items, every field accounted for');
}
console.log('GATE OK: ' + pairs.length + ' bank(s) audited against ' + chunk);

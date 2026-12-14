#!/usr/bin/env node
// Publish check: nothing on an item may be invisible to the card without a reason.
//
// to() rebuilds every item with an allow-list and silently drops what it does
// not name, so a field added to the data is invisible until somebody remembers
// to() as well. This makes that silence loud: every field on the served items
// must be either read or written by to(), or listed in INTENTIONAL with a
// reason. Anything else fails the check and names the field and an example id.
//
//   node audit_to_fields.mjs --chunk <served chunk.js> --bank <items.js> [--bank ...]
//
// Exit 1 on any unaccounted field. Exit 0 otherwise.

import { readFileSync } from 'node:fs';

// Deliberately dropped, each with the reason it never reaches the card.
// A new field cannot join this set without somebody writing down why.
const INTENTIONAL = {
  ak: 'internal key',
  ch: 'chapter code',
  sec: 'section code',
  grp: 'grouping',
  qaKey: 'qa only',
  reviewer: 'provenance',
  status: 'editorial state',
  source_book: 'provenance',
  source_page: 'provenance',
  source_url: 'provenance',
  fact_source: 'provenance',
  supersedes: 'editorial history',
  reissue_of: 'editorial history',
  unverified: 'editorial flag',
  verified_in: 'editorial flag',
  exclude_from_cut: 'editorial flag',
  drug_coverage: 'coverage flag',
  page_pin: 'print layout',
  page: 'print layout',
  pdf_page: 'print layout',
  part: 'mrcp part',
  faK: 'field-to-page mapping key, not content (ruled 14 Dec)',
  objective: 'states what the item tests in the imperative and names the discriminator the answer turns on, so it is scaffolding for whoever maintains the item and printing it above the stem would cue the answer (ruled 14 Dec)',
  option_notes: 'duplicate of the lettered distractors string, which the card renders; verified on the served step1 bank, 866 of 866 items with notes carry the same text inside their distractors string (14 Dec)',
  faC: 'first-aid column',
  faH: 'first-aid heading',
  faL: 'first-aid line',
  faS: 'first-aid section',
};

const argv = process.argv.slice(2);
const get = (n) => { const i = argv.indexOf(n); return i < 0 ? null : argv[i + 1]; };
const banks = [];
for (let i = 0; i < argv.length; i++) if (argv[i] === '--bank') banks.push(argv[i + 1]);
const chunkPath = get('--chunk');
if (!chunkPath || !banks.length) {
  console.error('usage: --chunk <served chunk.js> --bank <items.js> [--bank ...]');
  process.exit(1);
}

const chunk = readFileSync(chunkPath, 'utf8');
const m = chunk.match(/function to\(t\)\{[\s\S]{0,1200}?\}\}/);
if (!m) { console.error('FAILED: to() not found in the chunk'); process.exit(1); }
const toSrc = m[0];
const consumed = new Set([
  ...[...toSrc.matchAll(/\bt\.([A-Za-z_$][\w$]*)/g)].map((x) => x[1]),
  ...[...toSrc.matchAll(/([A-Za-z_$][\w$]*):/g)].map((x) => x[1]),
]);

let bad = 0;
for (const file of banks) {
  const src = readFileSync(file, 'utf8');
  const arr = JSON.parse(src.slice(src.indexOf('['), src.lastIndexOf(']') + 1));
  const fields = new Map();
  for (const it of arr) for (const k of Object.keys(it)) {
    if (!fields.has(k)) fields.set(k, { count: 0, ex: it.id ?? it.n ?? '?' });
    fields.get(k).count++;
  }
  const unknown = [...fields.keys()].filter((k) => !consumed.has(k) && !(k in INTENTIONAL)).sort();
  const tagless = arr.filter((it) => typeof it.tag !== 'string' || (it.tag !== 'Clinical case' && it.tag !== 'Short stem')).length;
  console.log(file + ': ' + arr.length + ' items, ' + unknown.length + ' field(s) unaccounted, ' +
    tagless + ' item(s) with no usable style tag');
  for (const k of unknown) {
    console.log('  UNACCOUNTED ' + k + ' on ' + fields.get(k).count + ' items, e.g. ' + fields.get(k).ex);
    bad++;
  }
}
console.log(bad ? 'FAILED: ' + bad + ' field(s) are invisible to the card and have no stated reason' : 'OK: every field on every item is either used by to() or intentionally dropped');
process.exit(bad ? 1 : 0);

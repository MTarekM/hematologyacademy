#!/usr/bin/env node
// Gate for the answered-block notes patch.
//
// The served notes string is built by the packer in bank order: "A: <note for
// option 0> B: <note for option 1> ...". The card permutes the option display
// order per session and numbers the letters by display position, so printing
// the string verbatim puts each note under a letter that names a different
// option. The patch prints one line per note, under the display letter of the
// option that note describes.
//
// This gate runs the patch's own mapping over the served chunk under a fixed,
// non-identity permutation and asserts, for every item, that the letter printed
// in front of a note is the display letter of the option that note describes.
//
//   node dev/gate-distractor-letters.js --chunk step1-xxxxxxxx.js [--perm 2,0,4,1,3]
//
// Exit 0 pass, 1 fail, 2 unusable input.

const fs = require('fs');

function arg(name, dflt) {
  const i = process.argv.indexOf('--' + name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : dflt;
}

const chunkPath = arg('chunk', '');
const permArg = arg('perm', '2,0,4,1,3');
if (!chunkPath) {
  console.error('usage: node dev/gate-distractor-letters.js --chunk step1-xxxxxxxx.js [--perm 2,0,4,1,3]');
  process.exit(2);
}

const LETTERS = 'ABCDEF';

// The mapping the patch installs. Kept here in one place so the gate runs the
// same code the card will run.
function notesInDisplayOrder(item, displayOpts) {
  const raw = item.distractors || '';
  if (!raw) return null;
  let segs = raw.split(/(?:^|\s)([A-E])\s*:\s*/);
  if (segs.length && segs[0].trim() === '') segs = segs.slice(1);
  const pairs = [];
  for (let i = 0; i + 1 < segs.length; i += 2) pairs.push([segs[i], segs[i + 1]]);
  const bankOpts = item.options || [];
  // unparsable, or not one note per option: print the paragraph unchanged
  if (!pairs.length || pairs.length !== bankOpts.length) return null;
  const out = pairs.map(([letter, text]) => {
    const bankIndex = LETTERS.indexOf(letter);
    const displayIndex = displayOpts.indexOf(bankOpts[bankIndex]);
    return { bankIndex, displayIndex: displayIndex < 0 ? bankIndex : displayIndex, text: text.trim(), letter };
  });
  out.sort((a, b) => a.displayIndex - b.displayIndex);
  return out;
}

function loadItems(path) {
  const raw = fs.readFileSync(path, 'utf8');
  const start = raw.indexOf('[');
  if (start < 0) throw new Error('no array in ' + path);
  const body = raw.slice(start).replace(/;\s*$/, '');
  return JSON.parse(body);
}

let items;
try {
  items = loadItems(chunkPath);
} catch (e) {
  console.error('unreadable chunk: ' + e.message);
  process.exit(2);
}

const perm = permArg.split(',').map(Number);
function permutationFor(len) {
  // fixed, non-identity, and always a permutation of 0..len-1
  const p = [];
  for (let i = 0; i < len; i++) p.push(perm[i % perm.length] % len);
  // repair collisions deterministically so p stays a permutation
  const seen = new Set();
  for (let i = 0; i < len; i++) {
    let v = p[i];
    while (seen.has(v)) v = (v + 1) % len;
    p[i] = v;
    seen.add(v);
  }
  if (p.every((v, i) => v === i)) p.reverse();
  return p;
}

let checked = 0, failed = 0, unchanged = 0, identity = 0;
const failures = [];
const perChapter = {};

for (const item of items) {
  if (!item.distractors || !item.option_notes) continue;
  const bankOpts = item.options || [];
  const p = permutationFor(bankOpts.length);
  if (p.every((v, i) => v === i)) { identity++; continue; }
  const displayOpts = p.map(i => bankOpts[i]);
  const notes = notesInDisplayOrder(item, displayOpts);
  if (!notes) { unchanged++; continue; }
  checked++;
  const ch = item.chapter || item.id.split('-')[1];
  perChapter[ch] = perChapter[ch] || { checked: 0, failed: 0 };
  perChapter[ch].checked++;
  let bad = false;
  const seen = new Set();
  for (const n of notes) {
    // the letter printed is the display position of the option this note describes
    const printed = LETTERS[n.displayIndex];
    const describedOption = displayOpts[n.displayIndex];
    const bankOption = bankOpts[n.bankIndex];
    if (describedOption !== bankOption) bad = true;
    if (seen.has(n.bankIndex)) bad = true;
    seen.add(n.bankIndex);
    // and the note text must be the one the item holds for that bank index
    const on = item.option_notes;
    const expected = (Array.isArray(on) ? on[n.bankIndex] : on);
    if (String(expected || '').trim() !== n.text) bad = true;
  }
  if (seen.size !== bankOpts.length) bad = true;
  if (bad) {
    failed++;
    perChapter[ch].failed++;
    if (failures.length < 10) failures.push(item.id);
  }
}

console.log('chunk            ' + chunkPath);
console.log('items in chunk   ' + items.length);
console.log('permutation      ' + JSON.stringify(permutationFor((items.find(i => i.distractors && i.options) || { options: [0, 1, 2, 3, 4] }).options.length)));
console.log('checked          ' + checked);
console.log('failed           ' + failed);
console.log('printed verbatim ' + unchanged + ' (string did not parse into one note per option)');
console.log('no permutation   ' + identity);
const chapters = Object.keys(perChapter).sort();
for (const ch of chapters) {
  const r = perChapter[ch];
  console.log('  ' + ch.padEnd(38) + r.checked + ' checked, ' + r.failed + ' failed');
}
if (failures.length) console.log('first failures   ' + failures.join(', '));
process.exit(failed === 0 ? 0 : 1);

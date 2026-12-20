// Every name on the keep-list must be served. This is the check that would have caught
// the 11 Dec prune without a person fetching anything: it asks what SHOULD be there,
// not only what still works.
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SITE = 'https://mtarekm.github.io/hematologyacademy/';
const args = process.argv.slice(2);
const local = args.includes('--local');

const lines = readFileSync(join(ROOT, 'keep-list.txt'), 'utf8').split('\n');
const names = lines.map(l => l.split('#')[0].trim()).filter(Boolean);

let failures = 0;
function ok(cond, label) {
  console.log((cond ? 'PASS  ' : 'FAIL  ') + label);
  if (!cond) failures++;
}

ok(names.length > 0, 'the keep-list names at least one file (an empty list is a refusal, not a pass)');

for (const n of names) {
  const path = join(ROOT, n);
  let present = true;
  try { readFileSync(path); } catch { present = false; }
  ok(present, `on disk: ${n}`);
}

if (!local) {
  for (const n of names) {
    let status = 0;
    try {
      const r = await fetch(SITE + n, { cache: 'no-store' });
      status = r.status;
    } catch (e) {
      status = -1;
    }
    ok(status === 200, `served 200: ${n} (got ${status})`);
  }
}

console.log('RESULT ' + (failures ? 'FAILED' : 'OK'));
process.exit(failures ? 1 : 0);

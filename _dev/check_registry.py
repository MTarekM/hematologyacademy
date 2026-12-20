#!/usr/bin/env python3
"""check_registry: the registry must describe the chunk the page ships beside it.

WHY: the registry is a second artefact carrying the bank's item count and per-chapter counts
baked in. No fold rewrote it, so every Step 1 fold widened the gap by its own row count while
every commit message quoted a number true of the chunk and false of the registry. At z913 the
served registry-dcae5fbe958c0169.js declared 5,814 items against a chunk holding 5,871: 57 rows
behind, which is exactly the 57 the pathology re-emit added. The app reads __REGISTRY only to
backfill chapter names that have no rows, so no student saw a wrong total - which is why it went
unnoticed, and is not a reason to leave it.

WHAT IT DOES: reads index.html in the tree, takes the step1 chunk it names and the registry it
names, counts the chunk's rows, and requires the registry's items, banks.ug.items and the sum of
its chapter counts to equal that number. Exit 1 when they disagree, and it prints all four numbers.

WHAT IT IS NOT: it does not judge the rows, only that the two artefacts describe the same bank.

usage: check_registry.py [--root /downloads/z299]
"""
import hashlib, json, os, re, sys

ROOT = os.environ.get('HA_ROOT', '/downloads/z299')
if '--root' in sys.argv:
    ROOT = sys.argv[sys.argv.index('--root') + 1]


def chunk_rows(path):
    s = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'=\s*(\[.*\])\s*[;,]?\s*$', s, re.S)
    if not m:
        raise SystemExit('STOP: %s is not an array assignment' % os.path.basename(path))
    return len(json.loads(m.group(1)))


def registry_body(path):
    s = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'=\s*(\{.*\})\s*;?\s*$', s, re.S)
    if not m:
        raise SystemExit('STOP: %s is not an object assignment' % os.path.basename(path))
    return json.loads(m.group(1))


def main():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    bank = re.search(r'\./(step1-[a-z0-9]+\.js)', html)
    reg = re.search(r'\./(registry-[a-z0-9]+\.js)', html)
    if not bank or not reg:
        print('REGISTRY NO RESULT: index.html names %s step1 chunk and %s registry; refusing'
              % ('a' if bank else 'no', 'a' if reg else 'no'))
        return 1
    rows = chunk_rows(os.path.join(ROOT, bank.group(1)))
    body = registry_body(os.path.join(ROOT, reg.group(1)))
    ug = (body.get('banks') or {}).get('ug') or {}
    items = body.get('items')
    bank_items = ug.get('items')
    chapter_sum = sum(m.get('count', 0) for s in ug.get('sections', []) for m in s.get('modules', []))
    print('chunk     %s  %d rows' % (bank.group(1), rows))
    print('registry  %s  items %s | banks.ug.items %s | chapters sum %d'
          % (reg.group(1), items, bank_items, chapter_sum))
    # the bank field names the chunk the page loads. It is inert at runtime - the app never reads it -
    # so a stale value cannot break anything and cannot be noticed either: at z915 the counts were right
    # and banks.ug.bank still named the z913 chunk. The check refuses rather than reports, because a
    # field nobody reads is exactly the field that stays wrong.
    # PROVENANCE IS A HARD FAIL, not a printed note. The counts can be right about a chunk the registry
    # was never derived from - at z921 the served registry named step1-87c2e5c28f545140.js and carried no
    # built_against at all, and every count-based check passed. Identity and quantity are two claims.
    ba = body.get('built_against')
    if not isinstance(ba, dict):
        print('REGISTRY FAIL: built_against is ABSENT. The registry names %s but carries no evidence it '
              'was derived from it. Re-derive: _dev/derive_registry_2026-12-12.py --write' % bank.group(1))
        return 1
    cbytes = open(os.path.join(ROOT, bank.group(1)), 'rb').read()
    csha = hashlib.sha256(cbytes).hexdigest()
    problems = []
    if ba.get('chunk') != bank.group(1):
        problems.append('chunk %r != %r' % (ba.get('chunk'), bank.group(1)))
    if ba.get('sha256') != csha:
        problems.append('sha256 %r != measured %s' % (str(ba.get('sha256'))[:16], csha[:16]))
    if ba.get('bytes') != len(cbytes):
        problems.append('bytes %r != measured %d' % (ba.get('bytes'), len(cbytes)))
    if ba.get('rows') != rows:
        problems.append('rows %r != counted %d' % (ba.get('rows'), rows))
    if not ba.get('measured_by') or not ba.get('measured_at'):
        problems.append('measured_by/measured_at missing')
    if problems:
        print('REGISTRY FAIL: built_against disagrees with the chunk: %s' % '; '.join(problems))
        return 1
    print('provenance   built_against %s %s... %d B %d rows, measured by %s at %s'
          % (ba['chunk'], str(ba['sha256'])[:16], ba['bytes'], ba['rows'], ba['measured_by'], ba['measured_at']))
    bank_name = ug.get('bank')
    print('bank field banks.ug.bank %s | page loads %s'
          % (bank_name if bank_name else '(absent)', bank.group(1)))
    if bank_name != bank.group(1):
        print('REGISTRY FAIL: banks.ug.bank is %s but index.html loads %s. Re-derive the registry:'
              ' _dev/derive_registry_2026-12-12.py --write'
              % (bank_name if bank_name else '(absent)', bank.group(1)))
        return 1
    bad = [n for n, v in (('items', items), ('banks.ug.items', bank_items), ('chapter sum', chapter_sum))
           if v != rows]
    if bad:
        print('REGISTRY FAIL: %s disagree with the chunk (%s). The registry is %+d rows against it.'
              % (', '.join(bad), bank.group(1), (items if isinstance(items, int) else chapter_sum) - rows))
        return 1
    print('REGISTRY OK: the registry and the chunk it ships beside describe the same %d rows' % rows)
    return 0


if __name__ == '__main__':
    sys.exit(main())

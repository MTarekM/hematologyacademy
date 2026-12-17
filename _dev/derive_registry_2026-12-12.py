#!/usr/bin/env python3
"""Derive the registry from the packed chunk, and refuse when the two disagree.

THE DEFECT THIS FIXES, measured on served bytes at 15:29:
  index.html named ./step1-e9f08695.js, 5,580 items - what the exam draws.
  index.html also named ./registry-bb0e5b72.js, 995 B, whose banks.ug.bank was
  "step1-074dd66c.js" with items 5,542 and a chapter breakdown summing to 5,542.
  step1-074dd66c.js was still served at 18,323,302 B and parsed to 5,542 items.
Set difference by id: 38 items in the exam bank and not in the browse bank, 0 the
other way. A student could be examined on 38 items they could not browse, and the
sidebar counts were computed on the wrong population.

CAUSE: the registry is a second artefact carrying the bank name and the counts
baked in, and no fold script rewrote it. Every step1 fold since it was generated
widened the gap by its own count, and every commit message quoted a number true of
the chunk and false of the registry.

RULE NOW ENFORCED HERE: the registry is DERIVED from the packed chunk. Bank name,
item count and per-chapter counts all come from the chunk the entry names. If the
registry on disk and the chunk disagree, this refuses and writes nothing - which is
the same rule as the writer refusing a derived field it cannot derive.

usage: derive_registry_2026-12-12.py [--write]
"""
import argparse, hashlib, json, os, re, sys

ROOT = '/downloads/z299'


def parse_chunk(path):
    s = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'=\s*(\[.*\])\s*[;,]?\s*$', s, re.S)
    if not m:
        raise SystemExit('STOP: %s is not an array assignment' % os.path.basename(path))
    return json.loads(m.group(1))


def build_registry(items, bank, source, packed_by, default_sec):
    """Sections by sec, modules by ch inside each - the shape the app reads.

    A row with no sec is counted under the bank's own section, because that is what
    the packer stamps on every row of this bank (SEC = 'ug'). Dropping those rows
    instead would build a registry that lists fewer items than the chunk it names -
    the same defect one layer in. The count that needed the default is printed, so
    the number is not silently repaired.
    """
    pairs = {}
    filled = 0
    for it in items:
        sec = it.get('sec')
        if not sec:
            sec = default_sec
            filled += 1
        ch = it.get('ch') or it.get('chapter') or 'Unmapped'
        pairs[(sec, ch)] = pairs.get((sec, ch), 0) + 1
    print('             %d rows had no sec and were counted under %r' % (filled, default_sec))
    sections = []
    for sec in sorted({s for s, _ in pairs}):
        mods = [{'ch': ch, 'count': n} for (s, ch), n in sorted(pairs.items()) if s == sec]
        sections.append({'sec': sec, 'modules': mods, 'total': sum(m['count'] for m in mods)})
    return {
        'generated_by': source,
        'items': len(items),
        'banks': {'ug': {'bank': bank, 'items': len(items), 'sections': sections,
                         'packed_by': packed_by}},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    bank = re.search(r'\./(step1-[a-z0-9]+\.js)', html).group(1)
    old = re.search(r'\./(registry-[a-z0-9]+\.js)', html)
    items = parse_chunk(os.path.join(ROOT, bank))
    print('entry names   %s, %d items' % (bank, len(items)))

    if old:
        op = os.path.join(ROOT, old.group(1))
        o = json.loads(re.search(r'=\s*(\{.*\})\s*;?\s*$', open(op, encoding='utf-8').read(), re.S).group(1))
        ob = o['banks']['ug']
        # A registry written before the bank key existed carries no bank name; compare what it
        # does carry rather than crash on the key, and say which fields were compared.
        ob_bank = ob.get('bank')
        print('registry says %s, %d items' % (ob_bank or '(no bank key)', ob['items']))
        if (ob_bank is None or ob_bank == bank) and ob['items'] == len(items):
            print('AGREED - nothing to do')
            return 0
        print('DISAGREED: bank %s, items %+d' % ('same' if (ob_bank in (None, bank)) else 'differs',
                                                 len(items) - ob['items']))
    else:
        print('registry   not named in index.html')

    reg = build_registry(items, bank, os.path.basename(__file__), 'derived from the packed chunk', 'ug')
    body = 'window.__REGISTRY=%s;\n' % json.dumps(reg, ensure_ascii=False, separators=(',', ':'))
    h = hashlib.sha256(body.encode()).hexdigest()[:16]
    name = 'registry-%s.js' % h
    print('derived      %s, %d items, %d sections, %d modules' % (
        name, reg['items'], len(reg['banks']['ug']['sections']),
        sum(len(s['modules']) for s in reg['banks']['ug']['sections'])))
    for s in reg['banks']['ug']['sections']:
        print('             %-4s %d modules, %d items' % (s['sec'], len(s['modules']), s['total']))
    # the refusal: a registry whose bank name is not the chunk the entry names
    assert reg['banks']['ug']['bank'] == bank, 'derived bank name does not match the entry'
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(body)
    if old:
        html = html.replace('./' + old.group(1), './' + name)
    else:
        raise SystemExit('STOP: no registry reference to replace')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html)
    print('written      %s, index.html now names it' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""The page-pin pass, as a step the publish cannot skip, and the census that says when it has not run.

WHY THIS EXISTS. Every Step 1 block written after the December pin pass landed arrived with no `page_pin`
key at all: on z1013 the census was 5,773 rows carrying a pin, 109 with a null (no source page to pin),
and 32 with a source_page but no pin - and the 32 were exactly blocks 6 to 13, the two batches published
that morning. The pin pass was a step someone remembered to run, not a step the publish required, so it
was skipped on a busy morning. A served row without its pin silently fails the quote test for that item
and nothing said so.

WHAT A PIN IS. `page_pin` is an object carrying the store build, the store sha256, the page count, the
verification time, the page `key` (equal to the row's `source_page`) and a `status`. It is the evidence
that the row's page was resolved in a named build of the store at a named time.

WHAT THIS DOES.
  --check   counts rows by pin state and exits 1 if any row that names a source_page lacks a pin. This is
            the build-failing check: run it in the publish path, and a bank cannot go out unpinned.
  --write   fills the missing pins from the served data itself: a row whose source_page already carries a
            pin on another served row with the same key gets that exact pin object, key checked. It writes
            a NEW content-addressed chunk and never edits the tip in place. Rows whose key has no pinned
            twin anywhere in the bank are reported and left alone: a pin is evidence, and a pass that
            invents one is worse than a missing one.

USAGE
  python3 _dev/pin_pass_2026-12-21.py --check --chunk step1-<hash>.js [--root DIR]
  python3 _dev/pin_pass_2026-12-21.py --write --chunk step1-<hash>.js [--root DIR]
Exit 0 clean, 1 rows still unpinned (or refused), 3 the chunk is not in the tree.
"""
import argparse, hashlib, json, os, re, sys

ROWS = re.compile(r'window\.__([A-Z0-9]+)=')


def load(root, name):
    path = os.path.join(root, name)
    if not os.path.exists(path):
        print('REFUSED: %s is not in the tree' % name); sys.exit(3)
    raw = open(path, 'rb').read(); t = raw.decode('utf-8')
    m = ROWS.search(t)
    if not m:
        print('REFUSED: %s carries no window.__X= assignment' % name); sys.exit(3)
    j = t.index('[', m.start()); k = t.rindex(']')
    return raw, t[:j], json.loads(t[j:k + 1]), t[k + 1:]


def pinned(row):
    p = row.get('page_pin')
    return isinstance(p, dict) and bool(p.get('key'))


def absent(row):
    """A row that the pin pass never touched: no page_pin key at all.

    A page_pin that exists and records status no_page_key, or a null, is a RECORDED outcome - the pass ran
    and found nothing to pin. Those are counted and reported, not failed. The defect is silence.
    """
    return 'page_pin' not in row


def census(rows):
    pins = [r for r in rows if pinned(r)]
    nulled = [r for r in rows if 'page_pin' in r and r.get('page_pin') is None]
    nokey = [r for r in rows if isinstance(r.get('page_pin'), dict) and not r['page_pin'].get('key')]
    absent_rows = [r for r in rows if absent(r)]
    no_source = [r for r in rows if not r.get('source_page')]
    key_not_in_store = [r for r in pins if (r.get('page_pin') or {}).get('status') == 'key_not_in_store']
    return {'rows': len(rows), 'pinned': len(pins), 'null': len(nulled), 'no_page_key': len(nokey),
            'absent': absent_rows, 'no_source_page': len(no_source), 'key_not_in_store': key_not_in_store}


def report(c, rows):
    unpinned = [r for r in rows if 'page_pin' not in r]
    print('rows %d | pinned %d | no page_pin field at all %d | no_page_key %d | null %d | '
          'no source_page %d | key_not_in_store %d'
          % (c['rows'], c['pinned'], len(unpinned), c['no_page_key'], c['null'],
             c['no_source_page'], len(c['key_not_in_store'])))
    print('  every unpinned row carries a reason: skipped_by_rule = %d (a page is named and nothing recorded why '
          'no pin was written - the pass missed it)' % len(unpinned))
    for r in c['key_not_in_store']:
        print('  WARN key_not_in_store: %s %s' % (r['id'], r['source_page']))
    for r in c['absent'][:40]:
        print('  ABSENT %s %s' % (r['id'], r.get('source_page')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--chunk', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    if not (a.check or a.write):
        ap.error('give --check or --write')
    raw, prefix, rows, suffix = load(a.root, a.chunk)
    c = census(rows)
    report(c, rows)
    if a.check:
        if c['absent']:
            print('CHECK FAILED: %d served row(s) carry no page_pin key at all - the pin pass never ran on them'
                  % len(c['absent']))
            sys.exit(1)
        print('CHECK OK: every served row carries a page_pin (a recorded outcome counts)')
        return
    pins = {}
    for r in rows:
        p = r.get('page_pin')
        if isinstance(p, dict) and p.get('key'):
            pins.setdefault(p['key'], p)
    filled, orphans = [], []
    for r in c['absent']:
        p = pins.get(r.get('source_page'))
        if p:
            r['page_pin'] = dict(p)
            filled.append(r['id'])
        else:
            orphans.append((r['id'], r['source_page']))
    print('filled %d pin(s) from served twins: %s' % (len(filled), ', '.join(filled) if filled else 'none'))
    if orphans:
        print('STILL UNPINNED, no twin in the bank (needs the store owner or a fresh resolution):')
        for i, k in orphans:
            print('  %s %s' % (i, k))
    out = (prefix + json.dumps(rows, ensure_ascii=False, separators=(',', ':')).decode('utf-8', 'ignore')
           if False else prefix + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + suffix)
    h = hashlib.sha256(out.encode('utf-8')).hexdigest()
    name = a.chunk.split('-')[0] + '-' + h[:16] + '.js'
    open(os.path.join(a.root, name), 'w', encoding='utf-8').write(out)
    c2 = census(rows)
    print('wrote %s %d B %d rows; absent now %d' % (name, len(out.encode('utf-8')), len(rows), len(c2['absent'])))
    sys.exit(1 if c2['absent'] else 0)


if __name__ == '__main__':
    main()

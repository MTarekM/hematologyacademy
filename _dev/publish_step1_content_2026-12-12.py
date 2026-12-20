#!/usr/bin/env python3
"""One content publish on the Step 1 chunk: the spelling sweep, the role words, the step
normalisation, the two notes blocks and the addendum-6 option restorations.

Every op is applied to the named field of the named row and nothing else. A row is never
replaced whole, so no field can be lost. Containment is proven at the end: every record the
publish does not name re-serialises byte-identical to the served chunk.

usage: publish_step1_content_2026-12-12.py [--write]
"""
import argparse, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build

ROOT = '/downloads/z299'
D = '/downloads'
PAYLOADS = {
    'spelling': 'british-spelling-fix-2026-12-12-aa09e3d6.json',
    'roles': 'british-role-words-fix-2026-12-12-bf6b7714.json',
    'notes_mic': 'notes-mic41xx-block-v2-2026-12-12.json',
    'notes_gi': 'notes-gi-frequency-2026-12-12.json',
    'addendum': 'fold-payload-addendum6-2026-12-12-rev2.json',
}
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    body = raw[raw.index('['):raw.rindex(']') + 1]
    items = json.loads(body)
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (served_name, len(items)))
    if enc(items) != body:
        raise SystemExit('STOP: the served array does not re-serialise byte for byte')
    before = json.loads(body)
    touched = {}          # id -> set of fields changed


    def mark(i, f):
        touched.setdefault(i, set()).add(f)

    # ---- 1. word-level sweeps: spelling, then role words --------------------------------
    for label in ('spelling', 'roles'):
        p = json.load(open(os.path.join(D, PAYLOADS[label]), encoding='utf-8'))
        applied = skipped = failed = 0
        for o in p['ops']:
            it = by.get(o['id'])
            if it is None:
                print('  %-9s MISSING id %s' % (label, o['id'])); failed += 1; continue
            f = o['field']
            idx = o.get('option_index')
            if idx not in (None, ''):
                i = int(idx)
                cur = it['options'][i]
                if o['from'] in cur:
                    it['options'][i] = cur.replace(o['from'], o['to'], 1); applied += 1; mark(o['id'], 'options')
                elif o['to'] in cur:
                    skipped += 1
                else:
                    print('  %-9s %s options[%d]: neither %r nor %r present' % (label, o['id'], i, o['from'], o['to'])); failed += 1
                continue
            cur = it.get(f)
            if not isinstance(cur, str):
                print('  %-9s %s field %r is %s' % (label, o['id'], f, type(cur).__name__)); failed += 1; continue
            if o['from'] in cur:
                it[f] = cur.replace(o['from'], o['to'], 1); applied += 1; mark(o['id'], f)
            elif o['to'] in cur:
                skipped += 1
            else:
                print('  %-9s %s %s: neither form present' % (label, o['id'], f)); failed += 1
        print('  %-9s applied %d | already applied %d | failed %d | of %d ops'
              % (label, applied, skipped, failed, len(p['ops'])))
        if failed:
            raise SystemExit('STOP: %s has %d ops that cannot be applied' % (label, failed))

    # ---- 2. step normalisation: integer 1 and "step1" become the string "1" --------------
    writes = named_null = absent = already = 0
    for it in items:
        v = it.get('step', '<absent>')
        if v == '1':
            already += 1
        elif isinstance(v, int) and not isinstance(v, bool) and v == 1:
            it['step'] = '1'; writes += 1; mark(it['id'], 'step')
        elif v == 'step1':
            it['step'] = '1'; writes += 1; mark(it['id'], 'step')
        elif v is None:
            named_null += 1
        elif v == '<absent>':
            absent += 1
    print('  step       wrote %d | already "1" %d | null left alone %d | no step field %d'
          % (writes, already, named_null, absent))
    if writes + already + named_null + absent != len(items):
        raise SystemExit('STOP: the step partition does not cover the bank')

    # ---- 3. the two notes blocks: the distractors field, and option_notes on two rows ----
    for label in ('notes_mic', 'notes_gi'):
        p = json.load(open(os.path.join(D, PAYLOADS[label]), encoding='utf-8'))
        rows = p if isinstance(p, list) else p.get('items') or p.get('rows')
        n = 0
        for r in rows:
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: %s id %s is not served' % (label, r['id']))
            for f in ('distractors', 'option_notes'):
                if f in r and r[f] != it.get(f):
                    print('  %-9s %-18s %s  %d -> %d chars'
                          % (label, r['id'], f, len(it.get(f) or ''), len(r[f])))
                    it[f] = r[f]; mark(r['id'], f); n += 1
        print('  %-9s %d field writes over %d rows' % (label, n, len(rows)))

    # ---- 4. addendum 6: option text restored, with its margin pair ----------------------
    p = json.load(open(os.path.join(D, PAYLOADS['addendum']), encoding='utf-8'))
    rows = p['rows']
    n = 0
    for r in rows:
        it = by.get(r['id'])
        if it is None:
            raise SystemExit('STOP: addendum id %s is not served' % r['id'])
        i = int(r['index'])
        cur = it['options'][i]
        if cur != r['before']:
            raise SystemExit('STOP: %s options[%d] is not the before text this row was cut against' % (r['id'], i))
        it['options'][i] = r['after']
        mark(r['id'], 'options'); n += 1
        print('  addendum   %-16s options[%d] %s  len %s -> %s | margin %s -> %s | key unique longest after: %s'
              % (r['id'], i, r.get('option', ''), r.get('len_before'), r.get('len_after'),
                 r.get('margin_before'), r.get('margin_after'), r.get('key_is_unique_longest_after')))
    print('  addendum   %d option writes over %d ids' % (n, len({r['id'] for r in rows})))

    # ---- containment: every unnamed record identical, named records differ only as named -
    print('  containment:')
    print('    records touched: %d of %d' % (len(touched), len(items)))
    bad = []
    for old, new in zip(before, items):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
            extra = diff - touched[old['id']]
            if extra:
                bad.append((old['id'], sorted(extra)))
        elif enc(old) != enc(new):
            bad.append((old['id'], ['record changed but was never named']))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('    every record outside the named set is byte-identical; every named record differs only on a field this publish names')

    new_body = enc(items)
    chunk = 'window.__UGDATA=' + new_body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('./' + served_name, './' + name).replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(name) != 1 or served_name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed: count(name)=%d served_present=%s build_present=%s name=%s served=%s build=%s'
                         % (html2.count(name), served_name in html2, build in html2, name, served_name, build))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('  chunk      %s -> %s (%d -> %d B) | build %s -> %s | item count unchanged at %d'
          % (served_name, name, len(raw.encode()), len(chunk.encode()), build, nxt, len(items)))
    if not a.write:
        open('/tmp/publish_step1_chunk.js', 'w', encoding='utf-8').write(chunk)
        print('\ndry run: wrote /tmp/publish_step1_chunk.js, tree untouched')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, index.html, sw.js, version.json, build.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())

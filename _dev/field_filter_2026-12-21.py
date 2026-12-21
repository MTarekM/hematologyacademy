#!/usr/bin/env python3
"""The build-time field filter: a served row may carry only the fields this repo has decided to serve.

WHY THIS EXISTS. The field map kept measuring the same shape from a new angle - page_pin on every row,
source_page on 98 per cent, then block_kind - and the witness lane named the mechanism: whatever builds the
served row passes a writer-side field straight through. block_kind arrived with every Step 1 block since
block 6 (16 rows at 5,898, 20 at 5,902, 32 at 5,914) and is read nowhere in the app or the entry. The dead
field set grew with every block and the map could never catch up, because the map measures after the fact
and the build had no opinion.

WHAT THIS DOES. _dev/step1-fields.json is the frozen field set of the served bank at 5,882 rows, with the
chunk's sha recorded, plus a `refused` list naming fields that arrived later and are read nowhere.
  --check   reads a chunk and fails on any field outside the frozen set. It does not drop the field: a
            writer adding one is telling you something, usually that it wants it rendered, so the build
            stops and a person decides. A refused field is reported with the reason recorded beside it.
  --write   removes a field, but only one that is named in `refused` and named again on the command line.
            It writes a NEW content-addressed chunk and never edits the tip in place.

WHAT IT REFUSES: a chunk that will not parse; a strip of a field that is in the frozen set (a served field
cannot be removed by accident); a strip with no --strip names.

USAGE
  python3 _dev/field_filter_2026-12-21.py --check --chunk step1-<hash>.js [--root DIR]
  python3 _dev/field_filter_2026-12-21.py --write --chunk step1-<hash>.js --strip block_kind [--root DIR]
Exit 0 clean, 1 unexpected fields (or a refused strip), 3 the chunk is not in the tree.
"""
import argparse, collections, hashlib, json, os, re, sys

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


def policy(root):
    p = os.path.join(root, '_dev', 'step1-fields.json')
    if not os.path.exists(p):
        print('REFUSED: no _dev/step1-fields.json, so there is no field set to check against'); sys.exit(3)
    d = json.load(open(p))
    return d, set(d['fields']), d.get('refused') or {}


def survey(rows):
    c = collections.Counter(); first = {}
    for r in rows:
        for k in r:
            c[k] += 1
            first.setdefault(k, r.get('id'))
    return c, first


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--chunk', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--strip', default='')
    ap.add_argument('--record', default='_dev/strip-record.json')
    a = ap.parse_args()
    if not (a.check or a.write):
        ap.error('give --check or --write')
    pol, allowed, refused = policy(a.root)
    raw, prefix, rows, suffix = load(a.root, a.chunk)
    c, first = survey(rows)
    unexpected = sorted(set(c) - allowed)
    print('fields: %d in the chunk, %d in the frozen set, %d unexpected' % (len(c), len(allowed), len(unexpected)))
    for f in unexpected:
        note = refused.get(f)
        print('  UNEXPECTED %-14s on %d row(s), first %s%s'
              % (f, c[f], first.get(f), ' - REFUSED: ' + note['evidence'] if note else ' - no decision on record'))
    if a.check:
        if unexpected:
            print('FIELD CHECK FAILED: %d field(s) the repo has not decided to serve. Add each to '
                  '_dev/step1-fields.json with the read site that justifies it, or strip it deliberately '
                  'with --write --strip.' % len(unexpected))
            sys.exit(1)
        print('FIELD CHECK OK: every field is in the frozen set')
        return
    want = [x.strip() for x in a.strip.split(',') if x.strip()]
    if not want:
        print('REFUSED: --write needs --strip with the field names to remove'); sys.exit(1)
    bad = [f for f in want if f in allowed]
    if bad:
        print('REFUSED: %s is in the frozen served set; a served field is not removed by this tool' % ', '.join(bad))
        sys.exit(1)
    undecided = [f for f in want if f not in refused]
    if undecided:
        print('REFUSED: %s has no decision on record in step1-fields.json; record why it is refused first'
              % ', '.join(undecided))
        sys.exit(1)
    hit = {}
    for r in rows:
        for f in want:
            if f in r:
                hit.setdefault(f, []).append(r.get('id'))
    for r in rows:
        for f in want:
            r.pop(f, None)
    out = (prefix + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + suffix).encode('utf-8')
    h = hashlib.sha256(out).hexdigest()
    name = a.chunk.split('-')[0] + '-' + h[:16] + '.js'
    open(os.path.join(a.root, name), 'wb').write(out)
    rec_path = a.record if os.path.isabs(a.record) else os.path.join(a.root, a.record)
    bm_path = os.path.join(a.root, '_dev', 'block-map.json')
    bmap = json.load(open(bm_path))['blocks'] if os.path.exists(bm_path) else {}
    label = 'unknown'
    try:
        label = json.load(open(os.path.join(a.root, 'version.json')))['build']
    except Exception:
        pass
    rec = {'why': 'What the packer stripped from the served rows, one line per block, so a field the applier '
                  'and the gate read but the student must not see is recorded where the block itself is '
                  'described instead of vanishing between the writer and the card.',
           'entries': []}
    if os.path.exists(rec_path):
        rec = json.load(open(rec_path))
    for f in want:
        got = set(hit.get(f) or [])
        lines, seen = [], set()
        for blk, b in bmap.items():
            ids = sorted(got & set(b['ids']))
            if ids:
                lines.append({'block': blk, 'payload': b.get('payload'), 'ids': ids})
                seen |= set(ids)
        unmapped = sorted(got - seen)
        rec['entries'].append({
            'build': label,
            'field': f,
            'rows': len(got),
            'lines': lines,
            'unmapped_ids': unmapped,
            'note': ('stripped from the served row by _dev/field_filter_2026-12-21.py; the writer keeps the '
                     'field in its payload and the applier and the gate read it there'),
        })
        print('strip record: %s on %d row(s) in %d block line(s)%s'
              % (f, len(got), len(lines), ', %d unmapped' % len(unmapped) if unmapped else ''))
        for ln in lines:
            print('  %-10s %d row(s) %s' % (ln['block'], len(ln['ids']), ln['ids'][0] + '..' + ln['ids'][-1]))
    os.makedirs(os.path.dirname(rec_path) or '.', exist_ok=True)
    open(rec_path, 'w').write(json.dumps(rec, indent=1) + '\n')
    c2, _ = survey(rows)
    left = sorted(set(c2) - allowed)
    print('stripped %s; wrote %s %d B %d rows; unexpected now %d'
          % (', '.join(want), name, len(out), len(rows), len(left)))
    sys.exit(1 if left else 0)


if __name__ == '__main__':
    main()

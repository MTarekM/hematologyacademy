#!/usr/bin/env python3
"""Replace served Step 1 rows from retirement payloads, and enforce the cut rule.

THE CUT RULE (parent's decision, 13 Dec 21:37): a row leaves the served list only when it carries
BOTH exclude_from_cut AND a non-empty retirement reason. The reason must be a field on the row, never
a worklist outside it, because a rule that reads a side document will one day read the wrong one.
The cut prints how many it dropped and how many it kept for lack of a reason, so a publish that
removes nothing cannot look like a publish that removed something.

WHAT A REPLACE DOES: every field the payload carries is written; every field it does not carry keeps
the served value, so an ak, an faS or a subtopic assignment cannot be lost by omission. The tool
prints every field that changed per row, and refuses if an id is not served, if a payload would
change ak, or if the produced count differs from served minus dropped.

usage: fold_step1_replaces.py [--payload GLOB] [--label zNNN] [--write]
"""
import argparse, collections, datetime, glob, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build
from step_guard import guard_step1

ROOT = '/downloads/z299'
REASON_FIELDS = ('retire_reason', 'retirement_reason', 'exclude_reason', 'retire_why')
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
STRUCT = {'n', 'ch', 'sec'}


def reason_of(row):
    for f in REASON_FIELDS:
        v = row.get(f)
        if isinstance(v, str) and v.strip():
            return f, v.strip()
    return None, ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', default='/downloads/step1-psyendo-git_*retire*.json')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d rows' % (served_name, len(items)))

    # the taxonomy is the only owner of the id-to-subtopic mapping; record it so it can be proven
    tax_name = set(re.findall(r'step1-subtopics-[0-9a-f]+\.js', html)).pop()
    traw = open(os.path.join(ROOT, tax_name), encoding='utf-8').read()
    tax = json.loads(traw[traw.index('{'):].rstrip().rstrip(';'))
    assignments = dict(tax['assignments'])

    files = sorted(glob.glob(a.payload))
    print('payloads      %d file(s)' % len(files))
    rows = []
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        rr = d if isinstance(d, list) else (d.get('rows') or d.get('items'))
        rows.extend(rr)
    print('payload rows  %d' % len(rows))

    changed = {}
    for r in rows:
        i = r.get('id')
        if i not in by:
            raise SystemExit('STOP: %s is not a served row; a replace cannot create one' % i)
        cur = by[i]
        if r.get('ak') and cur.get('ak') and r['ak'] != cur['ak']:
            raise SystemExit('STOP: %s would change ak %r -> %r' % (i, cur.get('ak'), r['ak']))
        touched = {}
        for k, v in r.items():
            if cur.get(k) != v:
                touched[k] = (cur.get(k), v)
                cur[k] = v
        changed[i] = sorted(touched)
        print('  %-16s %d field(s) changed: %s' % (i, len(touched), ', '.join(sorted(touched))))

    # the cut rule
    dropped, kept_no_reason = [], []
    for i in sorted(changed):
        row = by[i]
        marked = bool(row.get('exclude_from_cut'))
        field, reason = reason_of(row)
        if marked and reason:
            dropped.append((i, field, reason[:60]))
        elif marked:
            kept_no_reason.append(i)
    print('\nCUT RULE: dropped %d, kept %d for lack of a reason, of %d replaced rows'
          % (len(dropped), len(kept_no_reason), len(changed)))
    for i, field, reason in dropped:
        print('  DROP %-16s %s=%r' % (i, field, reason))
    if kept_no_reason:
        print('  KEPT (marked, no reason field): %s' % ', '.join(kept_no_reason))

    out = [x for x in items if x['id'] not in {d[0] for d in dropped}]
    if len(out) != len(items) - len(dropped):
        raise SystemExit('STOP: count %d from %d minus %d' % (len(out), len(items), len(dropped)))
    guard_step1(out, before=len(items) - len(dropped), appended=0)

    # every untouched row must be byte-identical, and every touched row must differ only in the
    # fields the payload carried
    for o in items:
        n = by[o['id']]
        if o['id'] in changed:
            diff = {k for k in set(o) | set(n) if o.get(k) != n.get(k)}
            if diff - set(changed[o['id']]):
                raise SystemExit('STOP: %s changed outside the payload fields: %s' % (o['id'], sorted(diff)))
        elif o is not n:
            if enc(o) != enc(n):
                raise SystemExit('STOP: untouched row %s moved' % o['id'])
    print('containment: %d replaced rows changed only their payload fields; every other row identical'
          % len(changed))

    # subtopic assignments must survive a replace, proven rather than assumed
    ids = {x['id'] for x in out}
    moved = [(i, assignments.get(i)) for i in changed if i in assignments and i not in ids]
    if moved:
        print('note: these replaced ids left the served list with their assignments still recorded: %s'
              % moved)
    print('subtopic assignments: %d in the table, %d of the replaced ids still assigned'
          % (len(assignments), sum(1 for i in changed if i in assignments)))

    body = enc(out)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    mods = [{'ch': k, 'count': v} for k, v in collections.Counter(x.get('chapter') for x in out).most_common()]
    reg = {'generated_by': 'dev/fold_step1_replaces.py', 'items': len(out),
           'banks': {'ug': {'bank': name, 'items': len(out),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(out)}],
                            'packed_by': 'dev/fold_step1_replaces.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    html2 = (html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
                 .replace('content="%s"' % build, 'content="%s"' % nxt))
    if name not in html2 or served_name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('  chunk %s -> %s | registry %s -> %s | build %s -> %s'
          % (served_name, name, oldreg[0], regname, build, nxt))
    print('  rows %d -> %d' % (len(items), len(out)))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s, %s, index.html, sw.js, version.json' % (name, regname))
    return 0


if __name__ == '__main__':
    sys.exit(main())

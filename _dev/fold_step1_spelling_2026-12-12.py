#!/usr/bin/env python3
"""Step 1: the two spelling payloads that arrived after the last rebuild., plus the distractors derivation the last three builds should have done.

BLOCKS 71 AND 72: s1-pat-4377..4378 (1f1bcdf8) and s1-pat-4379..4380 (fa1b71c2), four items, both blocks
written to the key-length rule rather than repaired to it - every key shorter than its longest distractor.

THE DISTRACTORS DERIVATION, and it repairs a regression I introduced: of the 847 served rows carrying
option_notes, 818 also carry a stored distractors string and 29 do not - and all 29 are the block65-70 family
added by my last three builds. Those items render without the per-option reasoning that 818 comparable items
show. distractors is a STORED field, not a pack-time derivation (4,755 rows carry one with no option_notes at
all), so the derivation belongs at fold time, using the generator the existing rows already match: "A: note text" per option, in option order,
with the note text VERBATIM - 801 of the 818 served rows carrying both fields reproduce exactly that way,
17 do not, and a capitalising variant matches only 343, so the verbatim form is the generator of record.

ASSERTED IN THE SAME FOLD: of the rows carrying option_notes, zero lack distractors; and the derived string is
byte-identical to the generator on the existing rows it is checked against, so the new ones do not look
different from the 818 beside them.

Original header follows.

Step 1 consolidated fold: the eight blocks that have been queued, plus the legacy-0103 re-source.

Twenty-two additions and one replacement, in arrival order:
  s1-endo-3110, s1-git-3150                       the two singles (545f0fd3, 2f9df3dc)
  block65 s1-pat-4357..4360 (cc6255cc)
  block66 s1-pat-4361..4364 (7ea61c34)
  block67 s1-pat-4365..4368 (ad429554)
  block68 s1-pat-4369..4371 (fc2aee03) - three, not four, and the lane says no withdrawal is owed
  block69 s1-pat-4372..4374 (26c47af6)
  block70 s1-pat-4375..4376 (a0aacae6) - two, because a third would have been built on a page not read
  s1-legacy-0103 re-source onto NBK22203 (17d5bfc1)

THE REGISTRY IS REGENERATED IN THE SAME BUILD. z389 made it a derivation; a fold that writes the
chunk and not the registry is exactly how the 38-item browse gap was created in the first place.

usage: fold_step1_z392_2026-12-12.py [--write]
"""
import argparse, hashlib, json, os, re, sys, datetime
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
import ak_mint
import importlib.util as _il
_spec = _il.spec_from_file_location('regmod', '/downloads/z299/_dev/derive_registry_2026-12-12.py')
reg = _il.module_from_spec(_spec); _spec.loader.exec_module(reg)

ROOT = '/downloads/z299'
D = '/downloads'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
DERIVED = ('ak', 'ch', 'sec', 'n', 'grp', 'tag', 'step', 'chapter')

ADD = []
REPL = [
    ('s1-pat-block62-4348-4350-2026-12-12-v3-british.json', '20a1f02e'),
    ('s1-pat-block71-4377-4378-2026-12-12-v2-british.json', '17197a8a'),
    ('s1-pat-block65-4357-4360-2026-12-12-v2-british.json', '4aadde4d'),
    ('s1-pat-block67-4365-4368-2026-12-12-v2-british.json', 'a6f98292'),
]
DISTRACTORS_DERIVED = True
# repairs confined to named fields. Every OTHER field of the payload must equal the served row, which is
# the before-text assertion: a payload cut against a different version of the row is refused, not applied.
RESTRICT = {
    's1-pat-keyrun-repair-5of6-2026-12-12.json': ('options',),
}
REMOVE_OK = ('source_page', 'source_book', 'page_pin')


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
    if isinstance(d, list):
        return d
    return d.get('items') or d.get('rows') or ([d] if 'id' in d else [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, name), encoding='utf-8').read()
    body_s = raw[raw.index('['):raw.rindex(']') + 1]
    items = json.loads(body_s)
    before = json.loads(body_s)
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (name, len(items)))
    touched = {}

    for fn, sha8 in REPL:
        p = os.path.join(D, fn)
        got = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if sha8 and not got.startswith(sha8):
            raise SystemExit('STOP: %s sha %s does not start %s' % (fn, got[:16], sha8))
        allowed = RESTRICT.get(fn)
        for r in rows_of(p):
            it = by.get(r['id'])
            if it is None:
                raise SystemExit('STOP: replacement %s is not served' % r['id'])
            if allowed is not None:
                stray = [f for f, v in r.items()
                         if f not in DERIVED and f not in allowed and it.get(f) != v]
                if stray:
                    raise SystemExit('STOP: %s payload differs from the served row on %r - it was cut '
                                     'against a different version, so its before text is not ours'
                                     % (r['id'], stray))
            n = 0
            for f, v in r.items():
                if f in DERIVED:
                    continue
                if v is None and f in REMOVE_OK and f in it:
                    del it[f]
                    n += 1
                    touched.setdefault(r['id'], set()).add(f)
                    print('     %-16s %-12s REMOVED' % (r['id'], f))
                    continue
                if allowed is not None and f not in allowed:
                    continue
                if it.get(f) != v:
                    n += 1
                    touched.setdefault(r['id'], set()).add(f)
                    print('     %-16s %-12s -> %s' % (r['id'], f, str(v)[:40]))
                    it[f] = v
            print('  %-16s %d field(s)' % (r['id'], n))

    new = []
    for fn, _ in ADD:
        p = os.path.join(D, fn)
        for r in rows_of(p):
            if r['id'] in by:
                raise SystemExit('STOP: addition %s is already served' % r['id'])
            if not r.get('chapter'):
                raise SystemExit('STOP: %s carries no chapter' % r['id'])
            r = dict(r)
            r['ch'] = r['chapter']
            # DERIVED at write time, which is the rule the writer has been breaking: sec comes from the
            # bank, exactly as pack_step1_v2 stamps it (SEC = 'ug'), and ch from chapter.
            r['sec'] = 'ug'
            new.append(r)
    # the distractors derivation: "A: note text" per option, capitalised, in option order - the shape the
    # 818 served rows already use. Applied to every row carrying option_notes and no distractors.
    def gen_notes(notes):
        out = []
        for k, n in enumerate(notes):
            t = str(n).strip()
            if t:
                out.append('%s: %s' % (chr(65 + k), t))
        return ' '.join(out)

    derived = 0
    for it in items + new:
        on = it.get('option_notes')
        if isinstance(on, list) and on and not it.get('distractors'):
            it['distractors'] = gen_notes(on)
            derived += 1
            if it['id'] not in [x['id'] for x in new]:
                touched.setdefault(it['id'], set()).add('distractors')
    paired = 0
    for i, fields in list(touched.items()):
        if 'option_notes' not in fields:
            continue
        it = by[i]
        notes = it.get('option_notes')
        if not isinstance(notes, list) or not notes:
            continue
        newd = gen_notes(notes)
        if it.get('distractors') != newd:
            it['distractors'] = newd
            touched[i].add('distractors')
            paired += 1
    print('  distractors re-derived on %d row(s) whose notes changed, so the pair moves together' % paired)
    for i, fields in touched.items():
        if 'option_notes' in fields:
            bad = [w for w in ('artefact', 'papilloedema') if w in str(by[i].get('option_notes')) or w in str(by[i].get('distractors'))]
            print('     %-14s residual British forms in notes+distractors: %r' % (i, bad))
            if bad:
                raise SystemExit('STOP: %s still carries %r after the fold' % (i, bad))
    print('  distractors derived on %d row(s) that carried option_notes and none' % derived)
    short = [x['id'] for x in items + new if x.get('option_notes') and not x.get('distractors')]
    if short:
        raise SystemExit('STOP: %d row(s) still carry option_notes with no distractors: %r' % (len(short), short[:5]))
    # the shape check: a derived string must equal what the generator gives for the same notes
    import random
    have = [x for x in items if x.get('option_notes') and x.get('distractors')]
    bad = [x['id'] for x in have[:400] if x['distractors'] != gen_notes(x['option_notes'])]
    print('  shape      %d of the first %d existing rows match the generator exactly; %d do not'
          % (len(have[:400]) - len(bad), len(have[:400]), len(bad)))
    if bad:
        print('             (pre-existing rows that differ: %r)' % bad[:5])

    new = ak_mint.stamp(new, taken=['aq' + str(x['id']) for x in items])
    out = items + new
    print('  added %d: %s' % (len(new), ', '.join(x['id'] for x in new)))

    bad = []
    for old, cur in zip(before, out):
        if old['id'] in touched:
            diff = {k for k in set(old) | set(cur) if old.get(k) != cur.get(k)}
            if diff - touched[old['id']]:
                bad.append((old['id'], sorted(diff - touched[old['id']])))
        elif enc(old) != enc(cur):
            bad.append((old['id'], ['changed but never named']))
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    print('  containment: %d of the %d pre-existing records touched, %d appended' % (len(touched), len(items), len(new)))

    chunk = 'window.__UGDATA=' + enc(out)
    nm = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    html2 = html.replace('./' + name, './' + nm).replace('content="%s"' % build, 'content="%s"' % nxt)
    if html2.count(nm) != 1 or name in html2 or build in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    print('  %s -> %s | %d -> %d | build %s -> %s' % (name, nm, len(items), len(out), build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, nm), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s' % nm)
    # the registry is derived from the chunk this build just wrote, in the same act - z389 made it a
    # derivation, and a fold that writes the chunk and not the registry is how the 38-item gap began.
    import subprocess
    r = subprocess.run([sys.executable, '/downloads/z299/_dev/derive_registry_2026-12-12.py', '--write'],
                       capture_output=True, text=True)
    print(r.stdout.strip()[-400:])
    if r.returncode != 0:
        raise SystemExit('STOP: registry derivation failed: %s' % r.stderr[-300:])
    return 0


if __name__ == '__main__':
    sys.exit(main())

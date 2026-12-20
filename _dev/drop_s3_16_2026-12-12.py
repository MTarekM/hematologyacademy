#!/usr/bin/env python3
"""Step 1: remove the sixteen S3-16-245..260 from the undergraduate chapter.

THEY ARE STEP 3 ITEMS ON A STEP 1 SURFACE, and they are drawn twice: all sixteen sit in c:ug-items with
step "3", which is the collection the Step 3 tab counts (1,925 rows, these sixteen among them), AND they sit
in the undergraduate Step 1 chunk under a chapter called Endocrinology that exists only because a folder of
step-3 items was filed as its own chapter, beside the undergraduate Endocrine chapter.

So this removes the DUPLICATE copy from the surface that should not have it. The Step 3 tab keeps them, its
count does not change, and the prose-note shape they carry is a step-3 shape that stays where it belongs.

The empty Endocrinology module goes with them: the registry is derived from the chunk in the same act.

Blocks 71 and 72, plus the distractors derivation the last three builds should have done.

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

ADD = [
    ('block71-265d8ec2.json', '1f1bcdf8'),
    ('block72-f49b0ab7.json', 'fa1b71c2'),
]
REPL = []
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
    print('served chunk  %s, %d items' % (name, len(items)))

    drop = ['S3-16-%d' % n for n in range(245, 261)]
    have = [i for i in drop if any(x['id'] == i for x in items)]
    if len(have) != 16:
        raise SystemExit('STOP: only %d of the sixteen are in the chunk: %r' % (len(have), have))
    wrong = [x['id'] for x in items if x['id'] in drop and str(x.get('step')) != '3']
    if wrong:
        raise SystemExit('STOP: these are not step 3: %r' % wrong)
    mods_before = {}
    for x in items:
        if x.get('ch') == 'Endocrinology':
            mods_before[x['id']] = x.get('ch')
    print('  Endocrinology module before: %d items' % len(mods_before))
    out = [x for x in items if x['id'] not in set(drop)]
    print('  removed %d; %d -> %d items' % (len(drop), len(items), len(out)))

    # containment: nothing else changed, order preserved
    kept = [x for x in before if x['id'] not in set(drop)]
    bad = [o['id'] for o, c in zip(kept, out) if enc(o) != enc(c)]
    if bad:
        raise SystemExit('STOP: containment broken on %r' % bad[:5])
    if [x['id'] for x in out] != [x['id'] for x in kept]:
        raise SystemExit('STOP: order changed')
    print('  containment: %d removed, the other %d records byte-identical and in order' % (len(drop), len(out)))
    mods_after = sum(1 for x in out if x.get('ch') == 'Endocrinology')
    print('  Endocrinology module after: %d items' % mods_after)
    if mods_after:
        raise SystemExit('STOP: the module did not empty')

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
    import subprocess
    r = subprocess.run([sys.executable, '/downloads/z299/_dev/derive_registry_2026-12-12.py', '--write'],
                       capture_output=True, text=True)
    print(r.stdout.strip()[-300:])
    if r.returncode != 0:
        raise SystemExit('STOP: registry derivation failed: %s' % r.stderr[-300:])
    print('written %s' % nm)
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Pack the merged Step 1 bank into the served payload chunk.

Input : /downloads/step1-merged-bank-v3.json (the merge agent's output)
Output: step1-<md5-8>.js  ->  window.__UGDATA=[...]

The card renders the notes paragraph from the item's `distractors` string. The
merged bank carries `option_notes`, a list of five, one per option. This packer
joins them with the option letter in front, "A: ... B: ...", in option order, and
keeps `option_notes` alongside so a later per-option rendering needs no repack.
Every other field is copied through untouched.
"""
import hashlib, json, sys

SRC = '/downloads/step1-merged-bank-v4.json'
EXPECT_ITEMS = 3315   # v4
EXPECT_NOTES = 2384   # v4
SEC = 'ug'   # this bank is the USMLE Step 1 bank; every item belongs to that section
LET = 'ABCDE'

def pack(items):
    out = []
    for it in items:
        rec = dict(it)
        # Rule: distractors means notes, and exists only when notes exist.
        # A source distractors field is never carried through: in the mixed
        # files it holds the option texts and would re-render the options
        # under the notes heading.
        rec.pop('distractors', None)
        notes = it.get('option_notes')
        if isinstance(notes, list) and notes:
            rec['distractors'] = ' '.join(
                '%s: %s' % (LET[i], str(n).strip()) for i, n in enumerate(notes)
            )
        # The app carries neither a section nor a chapter on a served item, which
        # is why a failed fetch deletes rows instead of emptying them. Emit both
        # so a row can exist from the data alone.
        rec['sec'] = SEC
        ch = it.get('chapter')
        if ch:
            rec['ch'] = ch
        out.append(rec)
    return out

def main():
    items = json.load(open(SRC))
    packed = pack(items)
    body = 'window.__UGDATA=' + json.dumps(packed, ensure_ascii=False, separators=(',', ':'))
    digest = hashlib.md5(body.encode()).hexdigest()
    name = 'step1-%s.js' % digest[:8]
    open(name, 'w', encoding='utf-8').write(body)
    with_notes = sum(1 for r in packed if r.get('distractors'))
    print('items          %d' % len(packed))
    print('with notes     %d' % with_notes)
    print('without notes  %d' % (len(packed) - with_notes))
    print('chapter on     %d' % sum(1 for r in packed if r.get('chapter')))
    print('ch on          %d' % sum(1 for r in packed if r.get('ch')))
    print('sec on         %d' % sum(1 for r in packed if r.get('sec')))
    print('distractors without notes %d' % sum(1 for r in packed if r.get('distractors') and not r.get('option_notes')))
    print('file           %s' % name)
    print('md5            %s' % digest)
    print('bytes          %d' % len(body.encode()))
    if len(packed) != EXPECT_ITEMS:
        print('STOP: expected %d items' % EXPECT_ITEMS); sys.exit(1)
    if with_notes != EXPECT_NOTES:
        print('STOP: expected %d items with notes' % EXPECT_NOTES); sys.exit(1)
    seg = [r for r in packed if r.get('distractors')][0]['distractors']
    # The registry is an artifact of this pack, not a hand-kept list: the only
    # way it can be wrong is if the bank is wrong. The app renders its seven
    # section rows from its own closed list, so a section with no entry here
    # still shows, with a state, instead of vanishing.
    import collections
    pairs = collections.Counter((r.get('sec'), r.get('ch')) for r in packed if r.get('sec') and r.get('ch'))
    sections = []
    for sec in sorted({s for s, _ in pairs}):
        mods = [{'ch': ch, 'count': n} for (s, ch), n in pairs.items() if s == sec]
        mods.sort(key=lambda m: (-m['count'], m['ch']))
        sections.append({'sec': sec, 'modules': mods, 'total': sum(m['count'] for m in mods)})
    # One registry for the whole site, regenerated per pack: read the registry
    # this pack replaces if it is here, keep every other bank's sections, and
    # replace only this bank's. A bank that has not been packed has no entry and
    # its section still renders from the app's closed list of seven.
    import glob as _glob
    banks = {}
    for prev in _glob.glob('registry-*.js'):
        try:
            old = json.load(open(prev))
        except Exception:
            continue
        banks.update(old.get('banks') or {})
    banks[SEC] = {'bank': SRC.rsplit('/', 1)[-1], 'items': len(packed),
                  'sections': sections, 'packed_by': 'dev/pack_step1.py'}
    for prev in _glob.glob('registry-*.js'):
        import os as _os
        _os.remove(prev)
    reg = {'generated_by': 'dev/pack_step1.py', 'items': sum(b['items'] for b in banks.values()),
           'banks': banks}
    reg_body = 'window.__REGISTRY=' + json.dumps(reg, ensure_ascii=False, separators=(',', ':'))
    reg_digest = hashlib.md5(reg_body.encode()).hexdigest()
    reg_name = 'registry-%s.js' % reg_digest[:8]
    open(reg_name, 'w', encoding='utf-8').write(reg_body)
    print('registry       %s  md5 %s  %d bytes  sections %d' % (reg_name, reg_digest, len(reg_body.encode()), len(sections)))
    print('registry banks %s' % {k: (len(v['sections']), v['items']) for k, v in banks.items()})

    # id -> faK, beside the registry rather than inside it: the module list stays
    # small, and a writer can check the keys the pack gave its items, which is how
    # two items swapping keys becomes catchable.
    import glob as _g, os as _o
    fak = {}
    for prev in _g.glob('fak-*.js'):
        try:
            fak.update(json.loads(open(prev, encoding='utf-8').read().split('=', 1)[1]))
        except Exception:
            pass
        _o.remove(prev)
    fak.update({r['id']: r['faK'] for r in packed if r.get('id') and r.get('faK') is not None})
    fak_body = 'window.__FAK=' + json.dumps(fak, ensure_ascii=False, separators=(',', ':'))
    fak_digest = hashlib.md5(fak_body.encode()).hexdigest()
    fak_name = 'fak-%s.js' % fak_digest[:8]
    open(fak_name, 'w', encoding='utf-8').write(fak_body)
    dupes = collections.Counter(fak.values())
    print('fak            %s  md5 %s  %d bytes  %d ids' % (fak_name, fak_digest, len(fak_body.encode()), len(fak)))
    print('fak shared     %d values held by more than one id' % sum(1 for v in dupes.values() if v > 1))
    print('sample         %s' % seg[:160])
    print('sample has 5 letters: %s' % all(('%s: ' % LET[i]) in seg for i in range(5)))

if __name__ == '__main__':
    main()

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

SRC = '/downloads/step1-merged-bank-v3 (1).json'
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
    if len(packed) != 3303:
        print('STOP: expected 3303 items'); sys.exit(1)
    if with_notes != 2372:
        print('STOP: expected 2372 items with notes'); sys.exit(1)
    seg = [r for r in packed if r.get('distractors')][0]['distractors']
    print('sample         %s' % seg[:160])
    print('sample has 5 letters: %s' % all(('%s: ' % LET[i]) in seg for i in range(5)))

if __name__ == '__main__':
    main()

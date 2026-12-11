#!/usr/bin/env python3
"""Strip the answer-key verdict labels from the served bytes.

Two surfaces, both in this one tool so the gates are the same:

  step1  step1-e3c478e9.js: drop the `distractors` field on every item that carries it (it is the
         same five notes concatenated, and its Holds index equals the answer index on all of them),
         and relabel `option_notes` so each note reads as a reason.
  part   c:ug-items (tree part 8c1a8dcfb3a884c3.bin): relabel `option_notes` on the rows that carry
         it, and remove the labels from those same rows' `distractors` text. The other rows keep
         their `distractors` text untouched: on them it is the only per-option reasoning served, and
         the app draws it in the qb-distractors panel.

usage: strip_key_labels.py --step1 [--write] | --part c:ug-items [--write]
"""
import argparse, base64, gzip, hashlib, json, os, re, sys

WT = '/tmp/hpush'

# The eight ids the 122-id legacy retirement list left behind, named by main on 2026-12-10 02:21.
# Checked before dropping: no served item references any of them in any field, so nothing is left
# pointing at an id that no longer exists.
DROP_IDS = ('s1-legacy-0043', 's1-legacy-0044', 's1-legacy-0101', 's1-legacy-0113',
            's1-legacy-0139', 's1-legacy-0221', 's1-legacy-0226', 's1-legacy-0337')
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
STEP1 = 'step1-e3c478e9.js'
# The verdict-word family, decided by main on 2026-12-10. Two tiers, because the served
# banks show which words lead prose and which lead a label:
#   HARD words are stripped whenever they lead a note or a segment.
#   SOFT words (Key, Right, Wrong, True, False) are stripped only in label shape, i.e. followed by
#   punctuation or ending the note: "True adenomatous polyps are found in fewer than 0.5 percent"
#   and "right ventricular infarction follows an inferior infarct" are prose, and stripping them
#   changes what the note says. Every SOFT hit left alone is printed with its count and an example.
# Note and "This is" are never stripped; their hits are counted and printed.
HARD = r'(?:Holds|Held|Fails because|Fails|Correct|Incorrect|Keyed|Answer|Verdict|Distractor)'
SOFT = r'(?:Key|Right|Wrong|True|False)'
NEVER = r'(?:Note|This is)'
LETTER = re.compile(r'^\s*(?:\(?[A-Ea-e]\)?\s*[:.)\-\u2014]\s*|\([A-Ea-e]\)\s*)')
VERDICT_LEAD = re.compile(r'(?i)^' + HARD + r'\b')
SOFT_LEAD = re.compile(r'(?i)^' + NEVER + r'\b')
LEAD = re.compile(r'(?i)^\s*' + HARD + r'\b\s*[:.,;\-\u2014\u2013]?\s*')
SOFT_LABEL = re.compile(r'(?i)^\s*(' + SOFT + r')\b\s*[:.,;\-\u2014\u2013]\s*')
INLINE = re.compile(r'([:;]\s*)(?i:' + HARD + r')\b\s*[:.,;\-\u2014\u2013]?\s*')


OPENERS = '"\'\u201c\u2018([\u2014-'
def cap(s):
    """Capitalise the note's first LETTER only when the note actually starts with a letter.
    A note that starts with a digit must not have the word after the number capitalised:
    that produced "90 Days", "80 Percent", "5 Mm" and "130/80 Is" on 79 notes (main, 16:03)."""
    for i, ch in enumerate(s):
        if ch.isspace() or ch in OPENERS:
            continue
        if ch.isalpha():
            return s[:i] + ch.upper() + s[i + 1:]
        return s
    return s


def relabel(note):
    out = LETTER.sub('', note)
    out = LEAD.sub('', out)
    out = SOFT_LABEL.sub('', out)
    out = LETTER.sub('', out)
    return cap(out) if out else out


def step1_load():
    raw = open(os.path.join(WT, STEP1), encoding='utf-8', errors='replace').read()
    start = raw.index('[', raw.index('window.__UGDATA='))
    d = 0; ins = False; esc = False; end = None
    for k in range(start, len(raw)):
        c = raw[k]
        if ins:
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == '"': ins = False
        else:
            if c == '"': ins = True
            elif c == '[': d += 1
            elif c == ']':
                d -= 1
                if d == 0:
                    end = k
                    break
    return raw, start, end


def do_step1(write):
    raw, start, end = step1_load()
    data = json.loads(raw[start:end + 1])
    body = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    fails = []
    if body != raw[start:end + 1]:
        fails.append('round trip is not byte-identical')
    ids = [x.get('id') for x in data]
    out = []
    changed = dropped = 0
    removed = []
    for x in data:
        if x.get('id') in DROP_IDS:
            removed.append(x.get('id'))
            continue
        y = dict(x)
        notes = y.get('option_notes')
        touched = False
        if 'distractors' in y:
            del y['distractors']
            dropped += 1
            touched = True
        if isinstance(notes, list) and notes:
            new = [relabel(n) if isinstance(n, str) else n for n in notes]
            if new != notes:
                y['option_notes'] = new
                touched = True
        if touched:
            changed += 1
        out.append(y)
    # gates
    if sorted(removed) != sorted(DROP_IDS):
        fails.append('legacy drop took %d ids, expected %d: %s' % (len(removed), len(DROP_IDS), removed))
    blob = json.dumps(out, ensure_ascii=False)
    for i in DROP_IDS:
        if i in blob:
            fails.append('dropped id %s is still referenced in the chunk' % i)
    if [y.get('id') for y in out] != [i for i in ids if i not in DROP_IDS]:
        fails.append('id order changed')
    if len(out) != len(data) - len(DROP_IDS):
        fails.append('item count changed by %d, expected -%d' % (len(out) - len(data), len(DROP_IDS)))
    old_by_id = {x.get('id'): x for x in data}
    for y in out:
        x = old_by_id[y.get('id')]
        extra = set(y) - set(x)
        missing = set(x) - set(y)
        if extra:
            fails.append('field added on %s: %s' % (x.get('id'), sorted(extra)))
        if missing - {'distractors'}:
            fails.append('field removed on %s other than distractors: %s' % (x.get('id'), sorted(missing - {'distractors'})))
        for k in set(x) & set(y):
            if k != 'option_notes' and x[k] != y[k]:
                fails.append('field %s changed on %s' % (k, x.get('id')))
        if 'option_notes' in x and len(y.get('option_notes') or []) != len(x.get('option_notes') or []):
            fails.append('note count changed on %s' % x.get('id'))
    notes_all = [n for y in out for n in (y.get('option_notes') or [])]
    if any(not str(n).strip() for n in notes_all):
        fails.append('%d empty notes' % sum(1 for n in notes_all if not str(n).strip()))
    lead = [n for n in notes_all if VERDICT_LEAD.match(LETTER.sub('', str(n).strip()))]
    soft = [n for n in notes_all if re.match(r'(?i)^' + SOFT + r'\b', LETTER.sub('', str(n).strip()))]
    never = [n for n in notes_all if SOFT_LEAD.match(LETTER.sub('', str(n).strip()))]
    if lead:
        fails.append('%d notes still lead with a verdict word, e.g. %r' % (len(lead), lead[0][:60]))
    still_notes = sum(1 for y in out if y.get('option_notes'))
    print('step1 items            %d (legacy ids dropped %d: %s)' % (len(out), len(removed), ', '.join(sorted(removed))))
    print('items carrying notes   %d (before %d)' % (still_notes, sum(1 for x in data if x.get('option_notes'))))
    print('distractors removed    %d items' % dropped)
    print('items changed          %d' % changed)
    print('notes in total         %d' % len(notes_all))
    print('left alone: Key/Right/Wrong/True/False  %d  %r' % (len(soft), [str(x)[:70] for x in soft[:4]]))
    print('left alone: Note / This is              %d  %r' % (len(never), [str(x)[:70] for x in never[:3]]))
    print('notes still verdict-led %d' % len(lead))
    newbody = json.dumps(out, separators=(',', ':'), ensure_ascii=False)
    print('VERDICT                %s' % ('PASS' if not fails else 'REFUSED: ' + '; '.join(fails[:6])))
    if fails:
        return 1, None
    newtext = raw[:start] + newbody + raw[end + 1:]
    if 'Holds:' in newtext or 'Fails because' in newtext:
        print('REFUSED: label text still present in the built chunk')
        return 1, None
    digest = hashlib.md5(newtext.encode('utf-8')).hexdigest()
    name = 'step1-%s.js' % digest[:8]
    if not write:
        print('dry run                would write %s (%d bytes)' % (name, len(newtext.encode())))
        return 0, name
    open(os.path.join(WT, name), 'w', encoding='utf-8', newline='').write(newtext)
    back = open(os.path.join(WT, name), encoding='utf-8').read()
    if hashlib.md5(back.encode('utf-8')).hexdigest() != digest:
        print('REFUSED: written bytes do not hash to the name')
        return 1, None
    print('written                %s (%d bytes, md5 %s)' % (name, len(back.encode()), digest))
    return 0, name


def do_part(write):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(KEY).read().strip())
    meta_path = os.path.join(WT, 'meta.json')
    meta = json.loads(open(meta_path, 'rb').read())
    row = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    ct = open(os.path.join(WT, row['n']), 'rb').read()
    raw = gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row['iv']), ct, None))
    items = json.loads(raw)
    if json.dumps(items, separators=(',', ':'), ensure_ascii=False).encode() != raw:
        print('REFUSED round trip lossy')
        return 1, None
    ids = [x.get('id') for x in items]
    fails = []
    out = []
    changed = []
    dropped = []
    for x in items:
        y = dict(x)
        for f in ('patch_note', 'extraction_note'):
            if f in y:
                dropped.append((x.get('id'), f, y.pop(f)))
        notes = x.get('option_notes')
        if isinstance(notes, list) and notes:
            new = [relabel(n) if isinstance(n, str) else n for n in notes]
            d = str(x.get('distractors') or '')
            nd = INLINE.sub(': ', d)
            if new != notes:
                y['option_notes'] = new
            if nd != d:
                y['distractors'] = nd
            if y != x:
                changed.append(x['id'])
        out.append(y)
    if [y.get('id') for y in out] != ids:
        fails.append('id order changed')
    for x, y in zip(items, out):
        gone = set(x) - set(y)
        if gone - {'patch_note', 'extraction_note'} or set(y) - set(x):
            fails.append('field set changed on %s: %s' % (x.get('id'), sorted(gone)))
        for k in x:
            if k in ('patch_note', 'extraction_note'):
                continue
            if k not in ('option_notes', 'distractors') and x[k] != y[k]:
                fails.append('field %s changed on %s' % (k, x.get('id')))
        if not str(y.get('distractors') or '').strip():
            fails.append('distractors emptied on %s' % x.get('id'))
        if len(y.get('option_notes') or []) != len(x.get('option_notes') or []):
            fails.append('note count changed on %s' % x.get('id'))
    notes_all = [n for y in out for n in (y.get('option_notes') or [])]
    lead = [n for n in notes_all if VERDICT_LEAD.match(str(n).strip())]
    if lead:
        fails.append('%d notes still lead with a verdict word' % len(lead))
    labelled = [y['id'] for y in out if 'Holds:' in str(y.get('distractors') or '') or 'Fails' in str(y.get('distractors') or '')]
    if labelled:
        fails.append('%d rows still carry a verdict word in distractors: %s' % (len(labelled), labelled[:4]))
    with_notes = sum(1 for y in out if y.get('option_notes'))
    panel = sum(1 for y in out if str(y.get('distractors') or '').strip())
    print('part rows              %d' % len(out))
    print('rows with option_notes %d' % with_notes)
    print('rows changed           %d %s' % (len(changed), changed[:4]))
    print('panel still populated  %d of %d rows' % (panel, len(out)))
    print('production-note fields dropped %d %s' % (len(dropped), [(d[0], d[1]) for d in dropped]))
    print('notes verdict-led      %d of %d' % (len(lead), len(notes_all)))
    print('VERDICT                %s' % ('PASS' if not fails else 'REFUSED: ' + '; '.join(fails[:6])))
    if fails:
        return 1, None
    body = json.dumps(out, separators=(',', ':'), ensure_ascii=False).encode()
    gz = gzip.compress(body, 6, mtime=0)
    iv = os.urandom(12)
    ctout = AESGCM(key).encrypt(iv, gz, None)
    name = hashlib.md5(ctout).hexdigest()[:16] + '.bin'
    back = json.loads(gzip.decompress(AESGCM(key).decrypt(iv, ctout, None)))
    if [b.get('id') for b in back] != ids:
        print('REFUSED read-back mismatch')
        return 1, None
    print('built part             %s %d bytes (%+d)' % (name, len(ctout), len(ctout) - len(ct)))
    if not write:
        print('dry run                nothing written')
        return 0, name
    if dropped:
        rec = os.path.join(WT, 'dev', 'step3-production-notes-2026-12-10.json')
        json.dump([{'id': i, 'field': f, 'text': t} for i, f, t in dropped], open(rec, 'w'), indent=1)
        print('record                 dev/step3-production-notes-2026-12-10.json (%d entries)' % len(dropped))
    open(os.path.join(WT, name), 'wb').write(ctout)
    files = [({"n": name, "iv": base64.b64encode(iv).decode(), "k": row['k'],
               "sz": len(ctout), "h": hashlib.sha256(ctout).hexdigest()} if x['k'] == row['k'] else x)
             for x in meta['files']]
    open(meta_path, 'w').write(json.dumps({"v": meta.get('v', 3), "files": files}, separators=(",", ":")))
    print('written                %s and meta.json' % name)
    return 0, name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--step1', action='store_true')
    ap.add_argument('--part')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    rc = 0
    if a.step1:
        r, _ = do_step1(a.write)
        rc = rc or r
    if a.part:
        if a.part != 'c:ug-items':
            print('only c:ug-items carries labels on this surface')
            return 1
        r, _ = do_part(a.write)
        rc = rc or r
    return rc


if __name__ == '__main__':
    sys.exit(main())

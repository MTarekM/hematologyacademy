#!/usr/bin/env python3
"""Repair five served items: give them the distractors paragraph a student reads, and their sec.

Five items in the served Step 1 chunk carry stem, options, five option_notes, explanation, source
and source_page but no `distractors` key at all, so the card renders with no notes paragraph:
s1-git-3099, s1-git-3100, s1-git-3101 (repaired from the GI lane's verified patch, sha 3928194f)
and s1-hem-2202, s1-hem-2203 (rebuilt from their own option_notes by the same rule).

The rule is the one the served payload already follows: the notes paragraph is the item's own
option_notes joined with the option letter in front, "A: ... B: ...". Each rebuilt string is checked
against that rule and printed before anything is written.

sec: every s1-git and s1-hem item that carries a sec carries exactly one value, 'ug' (348 of 436
s1-git items, 64 of 115 s1-hem items; the rest carry none, and no item in either family carries any
other value). s1-git-3102, the item appended at 22:57, carries 'ug'. So the five get 'ug'.

Rules, each checked rather than remembered:
  * The served array is re-serialised first and must come back byte-identical. Only then is it
    allowed to change anything: that is what proves every other record is untouched.
  * Only `distractors` and `sec` may change, on those five ids, and the script refuses otherwise.
  * n never moves, ids never move, and the count stays 5,285.

usage: repair_distractors_2026-12-12.py [--patch <file>] [--write]
"""
import hashlib, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCH = '/downloads/step1-psyendo-git_2026-12-11_3items_distractors-field-3099-3101 (1).json'
PATCH_SHA = '3928194fb4ee418aaaade396065ebf3f2900e6577fd6183b38bd70e35ec10cdd'
THIS = 'dev/repair_distractors_2026-12-12.py'
PREFIX = 'window.__UGDATA='
LET = 'ABCDE'
FROM_PATCH = ('s1-git-3099', 's1-git-3100', 's1-git-3101')
FROM_NOTES = ('s1-hem-2202', 's1-hem-2203')
WRITE = '--write' in sys.argv
if '--patch' in sys.argv:
    PATCH = sys.argv[sys.argv.index('--patch') + 1]


def served_chunk_name():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r Step 1 chunks' % sorted(names))
    return names.pop()


def join_notes(notes):
    return ' '.join('%s: %s' % (LET[i], str(n).strip()) for i, n in enumerate(notes))


def main():
    name = served_chunk_name()
    raw = open(os.path.join(ROOT, name), encoding='utf-8').read()
    if not raw.startswith(PREFIX) or not raw.endswith(']\n'):
        raise SystemExit('STOP: served chunk is not framed as expected')
    arr_text = raw[len(PREFIX):].rstrip('\n')
    items = json.loads(arr_text)
    print('served        %s  %d items  md5 %s' % (name, len(items), hashlib.md5(raw.encode()).hexdigest()[:8]))
    if len(items) != 5285:
        raise SystemExit('STOP: served chunk holds %d items, expected 5285' % len(items))

    # The round trip: if re-serialising gives back the same bytes, then any byte that differs
    # afterwards is a byte this script changed, and nothing else can have moved.
    rt = json.dumps(items, ensure_ascii=False, separators=(',', ':'))
    if rt != arr_text:
        raise SystemExit('STOP: re-serialising the served array is not byte-identical; refusing to write through a lossy round trip')
    print('round trip    byte-identical over all %d records' % len(items))

    by_id = {i['id']: i for i in items}
    patch = json.load(open(PATCH, encoding='utf-8'))
    got = hashlib.sha256(open(PATCH, 'rb').read()).hexdigest()
    print('patch         %s  sha256 %s  %s' % (os.path.basename(PATCH), got, 'MATCH' if got == PATCH_SHA else 'MISMATCH'))
    if got != PATCH_SHA:
        raise SystemExit('STOP: the patch is not the file whose contents were verified (sha 3928194f)')
    precs = patch if isinstance(patch, list) else (patch.get('items') or [])
    pmap = {r['id']: r for r in precs}

    before, after, changed = {}, {}, {}
    for iid in FROM_PATCH + FROM_NOTES:
        it = by_id.get(iid)
        if it is None:
            raise SystemExit('STOP: %s is not in the served chunk' % iid)
        before[iid] = dict(it)
        rec = dict(it)
        if iid in FROM_PATCH:
            p = pmap.get(iid)
            if not p:
                raise SystemExit('STOP: %s is not in the patch' % iid)
            dis = p.get('distractors') or ''
            if (p.get('option_notes') or []) != (it.get('option_notes') or []):
                raise SystemExit('STOP: %s: the patch notes differ from the served notes; a stale patch must not be applied' % iid)
            if (p.get('stem') or '') != (it.get('stem') or ''):
                raise SystemExit('STOP: %s: the patch stem differs from the served stem' % iid)
        else:
            notes = it.get('option_notes') or []
            if len(notes) != len(it.get('options') or []) or len(notes) < 2:
                raise SystemExit('STOP: %s carries %d notes for %d options; not rebuilt' % (iid, len(notes), len(it.get('options') or [])))
            if any(not str(n).strip() for n in notes):
                raise SystemExit('STOP: %s carries an empty note; not rebuilt' % iid)
            dis = join_notes(notes)
        if not dis.startswith('A: ') or ' B: ' not in dis:
            raise SystemExit('STOP: %s: the rebuilt paragraph does not follow the "A: ... B: ..." rule' % iid)
        rec['distractors'] = dis
        rec['sec'] = 'ug'
        changed[iid] = sorted(k for k in set(rec) | set(it) if rec.get(k) != it.get(k))
        after[iid] = rec
        print('  %-14s distractors %d chars  changed %s' % (iid, len(dis), changed[iid]))

    bad = {k: v for k, v in changed.items() if v != ['distractors', 'sec']}
    if bad:
        raise SystemExit('STOP: fields other than distractors and sec would change: %s' % bad)

    out = [after.get(i['id'], i) for i in items]
    if len(out) != len(items) or [x['id'] for x in out] != [x['id'] for x in items]:
        raise SystemExit('STOP: the id order changed')
    for iid in FROM_PATCH + FROM_NOTES:
        if out[[x['id'] for x in out].index(iid)].get('n') != before[iid].get('n'):
            raise SystemExit('STOP: n moved on %s' % iid)

    body = PREFIX + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n'
    digest = hashlib.md5(body.encode()).hexdigest()
    newname = 'step1-%s.js' % digest[:8]
    print('new chunk     %s  md5 %s  %d bytes' % (newname, digest, len(body.encode())))
    notes_now = sum(1 for x in out if x.get('distractors'))
    print('with notes    %d of %d (was %d)' % (notes_now, len(out), sum(1 for x in items if x.get('distractors'))))
    print('sec ug        %d of %d (was %d)' % (sum(1 for x in out if x.get('sec') == 'ug'), len(out), sum(1 for x in items if x.get('sec') == 'ug')))

    # registry: same modules (no ch moved), new bank name
    regs = set(re.findall(r'registry-[0-9a-f]+\.js', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()))
    reg_raw = open(os.path.join(ROOT, sorted(regs)[0]), encoding='utf-8').read()
    reg = json.loads(reg_raw[reg_raw.index('{'):reg_raw.rindex('}') + 1])
    counts = collections.Counter(x.get('ch') for x in out if x.get('ch'))
    modules = sorted(({'ch': ch, 'count': n} for ch, n in counts.items()), key=lambda m: (-m['count'], m['ch']))
    banks = dict(reg.get('banks') or {})
    banks['ug'] = {'bank': newname, 'items': len(out),
                   'sections': [{'sec': 'ug', 'modules': modules, 'total': len(out)}], 'packed_by': THIS}
    reg2 = {'generated_by': THIS, 'items': sum(b['items'] for b in banks.values()), 'banks': banks}
    if reg2['items'] != len(out) or sum(m['count'] for m in modules) != len(out):
        raise SystemExit('STOP: registry does not sum to the chunk count')
    reg_body = 'window.__REGISTRY=' + json.dumps(reg2, ensure_ascii=False, separators=(',', ':'))
    reg_name = 'registry-%s.js' % hashlib.md5(reg_body.encode()).hexdigest()[:8]
    print('registry      %s  items %d' % (reg_name, reg2['items']))

    if not WRITE:
        print('DRY RUN: nothing written. Re-run with --write.')
        return
    for path, text in ((os.path.join(ROOT, newname), body), (os.path.join(ROOT, reg_name), reg_body)):
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(text); fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, path)
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    n1 = html.replace('./' + name, './' + newname).replace('./' + sorted(regs)[0], './' + reg_name)
    if n1 == html:
        raise SystemExit('STOP: index.html did not contain both references; not edited')
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(n1)
    print('index.html    now names ./%s and ./%s' % (newname, reg_name))
    print('written       %s (%d B), %s (%d B)' % (newname, len(body.encode()), reg_name, len(reg_body.encode())))


if __name__ == '__main__':
    main()

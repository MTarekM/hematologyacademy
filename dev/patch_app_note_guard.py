#!/usr/bin/env python3
"""Structural patch: clean a verdict label out of the served distractors text at the two
mappers that feed a student, so a future writer file or part carrying the label cannot reach
the qb-distractors panel.

The two mappers are the encrypted-part mapper (MK: distractors:(x&&x.distractors)||``) and the
Step 1 chunk builder (distractors:it.distractors||``). Both call the same cleaner.

usage: patch_app_note_guard.py [--write]
Writes assets/App-<md5>.js and re-points the entry in place; deploy.py then owns the entry name.
"""
import argparse, hashlib, os, re, sys

WT = '/tmp/hpush'
ASSETS = os.path.join(WT, 'assets')
BT = chr(96)

CLEANER = (
    'function _cl(t){if(!t)return``;let s=String(t);'
    # a family word followed by punctuation is a label
    's=s.replace(/(^|[:;.]\\s+)(?:Holds|Held|Fails|Correct|Incorrect|Keyed|Answer|Verdict|Distractor)\\b\\s*[:.,;\\-\\u2014\\u2013]\\s*/gi,`$1`);'
    # "Fails because" is a phrase that never starts prose
    's=s.replace(/(^|[:;.]\\s+)Fails because\\b\\s*/gi,`$1`);'
    # a bare Holds or Fails that is a whole segment
    's=s.replace(/(^|[:;.]\\s+)(?:Holds|Fails)\\s*(?=$|[.;])/gim,`$1`);'
    'return s}'
)

EDITS = [
    # (anchor, replacement, label)
    ('distractors:(x&&x.distractors)||' + BT + BT,
     'distractors:_cl((x&&x.distractors)||``)',
     'MK mapper (encrypted parts)'),
    ('distractors:it.distractors||' + BT + BT,
     'distractors:_cl(it.distractors||``)',
     'Step 1 chunk builder'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    # entries.json retired (main, 16:28): resolve the entry from index.html, the file the
    # browser reads first. A stale pointer here edits a chunk the site does not serve.
    html = open(os.path.join(WT, 'index.html'), encoding='utf-8').read()
    entry_name = re.search(r'assets/(index-[0-9a-f]{8}\.js)', html).group(1)
    entry_path = os.path.join(ASSETS, entry_name)
    etxt = open(entry_path, encoding='utf-8').read()
    cand = sorted(set(re.findall(r'App-[0-9a-f]{8}\.js', etxt)))
    if len(cand) != 1:
        sys.exit('REFUSING: entry names %d content-addressed app chunks: %r' % (len(cand), cand))
    app_name = cand[0]
    app_path = os.path.join(ASSETS, app_name)
    raw = open(app_path, encoding='utf-8').read()
    print('entry        %s' % entry_name)
    print('app chunk    %s  %d chars  md5 %s' % (app_name, len(raw), hashlib.md5(raw.encode()).hexdigest()[:8]))

    out = raw
    fails = []
    for anchor, repl, label in EDITS:
        n = out.count(anchor)
        print('%-28s anchor count %d' % (label, n))
        if n != 1:
            fails.append('%s: anchor count %d, expected 1' % (label, n))
            continue
        out = out.replace(anchor, repl)
        if out.count(repl) != 1:
            fails.append('%s: replacement not exactly once' % label)
    # insert the cleaner before the store module's var block, once
    ins_at = out.find('var kt=[10,20,50,100,200],At=' + BT + 'tabank.profiles.v1' + BT)
    if ins_at < 0:
        fails.append('cleaner anchor not found')
    else:
        out = out[:ins_at] + CLEANER + out[ins_at:]
        if out.count('function _cl(t)') != 1:
            fails.append('cleaner not inserted exactly once')
    print('VERDICT      %s' % ('PASS' if not fails else 'REFUSED: ' + '; '.join(fails)))
    if fails:
        return 1
    digest = hashlib.md5(out.encode()).hexdigest()
    name = 'App-%s.js' % digest[:8]
    print('built        %s  %d chars (+%d)' % (name, len(out), len(out) - len(raw)))
    if not a.write:
        print('dry run      nothing written')
        return 0
    open(os.path.join(ASSETS, name), 'w', encoding='utf-8', newline='').write(out)
    back = open(os.path.join(ASSETS, name), encoding='utf-8').read()
    assert hashlib.md5(back.encode()).hexdigest() == digest
    e2 = etxt.replace(app_name, name)
    if e2.count(name) != etxt.count(app_name):
        sys.exit('REFUSING: entry re-point changed the reference count')
    open(entry_path, 'w', encoding='utf-8', newline='').write(e2)
    print('re-pointed   %s (%d refs) -> %s' % (entry_name, etxt.count(app_name), name))
    return 0


if __name__ == '__main__':
    sys.exit(main())

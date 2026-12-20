#!/usr/bin/env python3
"""Fold the consolidated morphology reports into the served app chunk.

usage:
  fold_morph_reports.py --consolidated /downloads/morphology-reports-consolidated-*.json \
                        --base assets/app-3807fbcad03bedbb.js --out /tmp/app-new.js

WHAT IT DOES, and why each step is here:
  1. drops every key whose class in image-key-controls.json is identifiers_present, and names it. The
     consolidated as delivered contains ash:63773:799914, a radiology workstation capture carrying a
     patient name and two identification numbers; it must not reach a served module, and a report about
     that frame would carry the frame's key even if the prose were clean.
  2. keeps every key the served table already carries and the consolidated does not cover, byte for byte.
     The consolidated keys its deck entries morph/deck*:N with app_key null, so those 115 reports cannot
     be looked up by any card yet; dropping the 127 keys the cards do use would take live reports off the
     page to add unreachable ones.
  3. splices the new table into the base chunk in place of the old one, changing nothing else, and proves
     containment by putting the old body back and comparing to the base bytes.
  4. prints the key counts by family before and after, the dropped keys, and the preserved keys.
"""
import argparse, json, re, sys, hashlib

ROOT = '/downloads/z299'


def table_span(text):
    i = text.index('var haMorphReports=')
    start = text.index('{', i)
    depth = 0
    for j in range(start, len(text)):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                return start, j + 1
    raise SystemExit('REFUSED: could not find the end of the report table')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--consolidated', required=True)
    ap.add_argument('--base', default='assets/app-3807fbcad03bedbb.js')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    cons = json.load(open(a.consolidated))
    ctrl = json.load(open(ROOT + '/_dev/image-key-controls.json'))['keys']
    base = open(a.base, encoding='utf-8').read()
    s, e = table_span(base)
    old = json.loads(base[s:e])
    print('base table keys %d' % len(old))

    dropped = []
    held = []
    table = {}
    for k, v in cons.items():
        if ctrl.get(k, {}).get('class') == 'identifiers_present':
            dropped.append(k)
            continue
        if k.startswith('morph/') and isinstance(v, dict) and not v.get('app_key'):
            # the deck entries are keyed by pack ordinal with app_key null, so no card can look them up;
            # serving them would put unreachable text in the module and inflate the count a student's page
            # actually carries. They are held back until the lane supplies the app key.
            held.append(k)
            continue
        table[k] = v['report'] if isinstance(v, dict) and 'report' in v else v
    print('consolidated entries %d -> taken %d' % (len(cons), len(table)))
    for k in dropped:
        print('DROPPED %s (%s): not served, whatever the licensing outcome' % (k, ctrl[k]['class']))
    if not dropped:
        print('DROPPED none')
    print('HELD BACK %d entries with no app key (unreachable by any card): %s'
          % (len(held), ', '.join(sorted(held)[:6]) + (' ...' if len(held) > 6 else '')))

    preserved = []
    for k, v in old.items():
        if k not in table:
            table[k] = v
            preserved.append(k)
    print('preserved from the served table: %d keys (%d deck/a6/name keys the consolidated does not cover)'
          % (len(preserved), len(preserved)))
    # a preserved key must be identical to what is served today
    for k in preserved:
        assert table[k] == old[k]
    # and a served key the consolidated does cover must have changed only if the consolidated differs
    changed = [k for k in old if k in cons and k not in dropped and table[k] != old[k]]
    print('served keys whose text the consolidated replaces: %d' % len(changed))

    body = json.dumps(table, ensure_ascii=False, separators=(',', ':'))
    new = base[:s] + body + base[e:]
    open(a.out, 'w', encoding='utf-8').write(new)

    # containment: put the old body back into the new chunk and compare with the base bytes
    s2, e2 = table_span(new)
    rebuilt = new[:s2] + json.dumps(old, ensure_ascii=False, separators=(',', ':')) + new[e2:]
    print('containment: new chunk with the old table body restores the base exactly -> %s'
          % (rebuilt == base))
    if rebuilt != base:
        sys.exit('REFUSED: containment failed, the splice changed something outside the table')

    fam = {}
    for k in table:
        p = k.split(':')[0] if re.match(r'^(ash|bca|bly|bmy):', k) else 'deck/a6/name'
        fam[p] = fam.get(p, 0) + 1
    print('new table keys %d by family: %s' % (len(table), json.dumps(fam, sort_keys=True)))
    raw = open(a.out, 'rb').read()
    print('out %s: %d B sha256 %s' % (a.out, len(raw), hashlib.sha256(raw).hexdigest()))


if __name__ == '__main__':
    main()

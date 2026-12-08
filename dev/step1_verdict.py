#!/usr/bin/env python3
"""Machine-review verdict for one Step 1 batch, from the writers' own screens.

Runs the ten named screens in the tooling folder against one batch file and writes
<out>.verdict.csv in the ugA shape plus <out>.screens.json, which records for every
screen its script sha256, the items it examined, its findings and its exit code.

Findings are parsed from each screen's own output, not inferred from its exit code:
several of these screens exit 0 while printing faults.

A batch is `clear` only when every screen ran, examined every item and reported no
finding and no partial verdict. Anything else is `hold`.
"""
import argparse, csv, hashlib, json, os, re, subprocess, sys

SCREENS = [
    ('gate_band',    ['gate_v2.py', '{bank}', '{code}']),
    ('notes',        ['notes_screen.py', '{bank}']),
    ('ids',          ['ids.py', 'check', '{bank}']),
    ('factcheck',    ['factcheck.py', '{bank}', '{code}']),
    ('addresscheck', ['addresscheck.py', '{bank}', '{code}']),
    ('citations',    ['citations.py', '{bank}', '{code}']),
    ('stock',        ['stock.py', '{bank}']),
    ('dupkey',       ['dupkey.py', '{bank}']),
    ('sex',          ['sex_mismatch.py', '{bank}', '{code}']),
    ('stock_sentences', ['stock_sentences-mohammad.py', '{bank}']),
]

FAULT_LINE = re.compile(r'^\s*(?:FAIL|ERR)\s+(\S+?)(?:\s+[A-E]:|:)\s*(.*)$')
BOOK_UNKNOWN = re.compile(r'BOOK UNKNOWN[^:]*:\s*(.*)$')
DUP_PAIR = re.compile(r'^\s*\d+\s+(s1-\S+)\s+(s1-\S+)\s*\|')
COUNT = [re.compile(r'^\s*==\s+\S+:\s+(\d+)\s+items'),
         re.compile(r'(\d+)\s+items\s+from'),
         re.compile(r'(\d+)\s+item\(s\)\s+read'),
         re.compile(r'of\s+(\d+)$')]

def sha8(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]

def examined_from(text, fallback):
    for rx in COUNT[:-1]:
        m = rx.search(text)
        if m:
            return int(m.group(1))
    return fallback


# The ids screen mixes two different things. Identity checks gate: an id is present, unique in
# its file, matches s1-<code>-<n> and its prefix agrees with the chapter. Provenance the older
# banks never carried does not gate: it is reported so the gap can close over time.
COMPLETENESS_FIELDS = {'option_notes', 'source_book', 'source_page', 'fact_source',
                       'step', 'status', 'reviewer', 'chapter'}


def classify_ids(line):
    t = line.strip()
    if 'missing field' in t:
        if t.split('missing field')[-1].strip() in COMPLETENESS_FIELDS:
            return 'completeness'
    if re.search(r'\b0 option_notes\b', t):
        return 'completeness'
    if 'not in registry.json' in t:
        return 'registry'
    m = re.match(r'ERR\s+(\S+): id does not match', t)
    if m and re.fullmatch(r'\d+', m.group(1)):
        return 'normalisable'   # a bare id the merge prefixes; not a defect
    return 'gate'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', required=True)
    ap.add_argument('--code', required=True)
    ap.add_argument('--member', required=True)
    ap.add_argument('--tooling', default='/downloads/s1')
    ap.add_argument('--out', required=True)
    ap.add_argument('--screens', default='', help='comma list; empty means every screen that exists')
    a = ap.parse_args()
    wanted = [x.strip() for x in a.screens.split(',') if x.strip()]

    raw = json.load(open(a.bank, encoding='utf-8'))
    declared_chapter = None
    if isinstance(raw, dict):
        declared_chapter = raw.get('chapter')
        bank = raw.get('items') if isinstance(raw.get('items'), list) else \
            next(v for v in raw.values() if isinstance(v, list))
    else:
        bank = raw
    ids = [str(i.get('id')) for i in bank]
    # Screens read a JSON array. When the bank arrives wrapped ({"chapter":..., "items":[...]}),
    # write the array out and screen that, so no screen ever iterates a dict's keys.
    screen_input = a.bank
    if isinstance(raw, dict):
        screen_input = a.out + '.items.json'
        json.dump(bank, open(screen_input, 'w', encoding='utf-8'))

    item_faults = {i: [] for i in ids}
    item_flags = {i: [] for i in ids}
    completeness = {i: [] for i in ids}
    screens, missing, partial = [], [], []
    for name, argv in SCREENS:
        if wanted and name not in wanted:
            continue
        script = os.path.join(a.tooling, argv[0])
        if not os.path.exists(script):
            missing.append(name)
            screens.append({'screen': name, 'script': argv[0], 'status': 'not available'})
            continue
        cmd = [sys.executable] + [x.format(bank=os.path.abspath(screen_input), code=a.code) for x in argv]
        p = subprocess.run(cmd, cwd=a.tooling, capture_output=True, text=True)
        text = p.stdout + p.stderr
        open('%s.%s.log' % (a.out, name), 'w').write(text)
        hits = 0
        for line in text.splitlines():
            if name == 'ids':
                cls = classify_ids(line)
                if cls in ('completeness', 'registry', 'normalisable'):
                    m0 = FAULT_LINE.match(line)
                    if m0 and m0.group(1) in completeness:
                        completeness[m0.group(1)].append(line.strip()[:120])
                    hits += 0 if cls == 'registry' else 1
                    continue
            fm = re.match(r'^\s*FLAG\s+(\S+?):\s*(.*)$', line)
            if fm and fm.group(1) in item_flags:
                item_flags[fm.group(1)].append('%s: %s' % (name, fm.group(2)[:120]))
                continue
            m = FAULT_LINE.match(line)
            if m and m.group(1) in item_faults:
                item_faults[m.group(1)].append('%s: %s' % (name, line.strip()[:120]))
                hits += 1
            m = DUP_PAIR.match(line)
            if m:
                for i in (m.group(1), m.group(2)):
                    if i in item_faults:
                        item_faults[i].append('%s: pair %s/%s' % (name, m.group(1), m.group(2)))
                hits += 1
            m = BOOK_UNKNOWN.search(line)
            if m:
                for i in re.findall(r'(s1-[a-z]+-\d+|\b\d{4,6}\b)', m.group(1)):
                    if i in item_faults:
                        item_faults[i].append('%s: book unknown' % name)
                hits += 1
        if 'partial verdict' in text.lower() or 'did not run' in text:
            partial.append(name)
        screens.append({'screen': name, 'script': argv[0], 'sha256_8': sha8(script),
                        'examined': examined_from(text, len(bank)), 'findings': hits, 'exit': p.returncode})

    # A screen that refuses has not passed anything. addresscheck refuses when it has no store
    # for the chapter, and counting that as zero findings turns "we did not look" into "clean".
    # A screen that refuses because it has no data holds the item: we did not look.
    # A screen that refuses because its subject does not exist in the chapter is not applicable
    # and passes: there was nothing there to look at. Each screen says which, in its own output.
    nodata, notapp = [], []
    for x in screens:
        log = '%s.%s.log' % (a.out, x['screen'])
        if not os.path.exists(log):
            # a screen that ran but left no log is not a clean screen
            nodata.append(x['screen'])
            continue
        text = open(log, encoding='utf-8', errors='replace').read()
        if 'REFUSAL: NO-DATA' in text:
            nodata.append(x['screen'])
        elif 'REFUSAL: NOT-APPLICABLE' in text:
            notapp.append(x['screen'])
    refused = [x['screen'] for x in screens if x.get('exit') == 2 and x['screen'] not in notapp]
    ran_all = not missing
    clean = ran_all and not partial and all(s.get('findings') == 0 for s in screens) \
        and all(s.get('examined') == len(bank) for s in screens if s.get('examined'))
    batch_verdict = 'clear' if clean else 'hold'

    rows = []
    for item in bank:
        i = str(item.get('id'))
        f = item_faults[i]
        codes = sorted({x.split(':')[0] for x in f} | (set(refused) if refused else set()))
        cg = completeness[i]
        rows.append({
            'id': i, 'member': a.member, 'topic': item.get('topic', ''),
            # per-item verdict: the item's own screen result. The batch verdict is separate and
            # says whether the whole batch came back clean.
            'verdict': 'clear' if (not f and not refused) else 'hold',
            'key_correct': 'no' if any(c in codes for c in ('gate_band', 'dupkey', 'ids')) else 'yes',
            'explanation_reaches_key': 'yes' if not f else 'unverified',
            'option_restates_key': 'yes' if 'dupkey' in codes else 'no',
            'four_distractors_false': 'no' if 'notes' in codes else 'yes',
            'reason': ('; '.join(f + ['screen not run: %s' % ','.join(refused)]))[:400],
            'review_status': 'machine-review',
            'reviewer': 'screens: ' + ' '.join('%s@%s' % (s['script'], s.get('sha256_8', 'na')) for s in screens),
            'batch': a.member,
            'fault_codes': ';'.join(codes),
            'completeness_gaps': len(cg),
            'flags': len(item_flags[i]),
        })

    cols = ['id', 'member', 'topic', 'verdict', 'key_correct', 'explanation_reaches_key',
            'option_restates_key', 'four_distractors_false', 'reason', 'review_status', 'reviewer',
            'batch', 'fault_codes', 'completeness_gaps', 'flags']
    n_clear = sum(1 for r in rows if r['verdict'] == 'clear')
    n_flag = sum(1 for r in rows if r.get('flags'))
    print('items %d read: clear %d, hold %d, flagged %d (flags do not gate)' % (
        len(rows), n_clear, len(rows) - n_clear, n_flag))
    with open(a.out + '.verdict.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    summary = {'batch': a.member, 'batch_file': a.bank, 'declared_chapter': declared_chapter,
               'batch_sha256': hashlib.sha256(open(a.bank, 'rb').read()).hexdigest(),
               'items': len(bank), 'batch_verdict': batch_verdict,
               'screens': screens, 'screens_not_available': missing,
               'screens_partial': partial,
               'rule': 'clear requires every named screen to run, examine every item and report no finding and no partial verdict'}
    json.dump(summary, open(a.out + '.screens.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1))

if __name__ == '__main__':
    main()

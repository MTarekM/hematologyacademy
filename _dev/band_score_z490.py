#!/usr/bin/env python3
"""Mechanical-band scorer over the Step 1 bank, run on served bytes.

A row is at the mechanical band when its correct option can be picked from the surface form of the
option set, without medical knowledge. Four cues, each independent:

  L  correct option is uniquely longest and at least 1.5x the mean length of the distractors
  S  correct option is uniquely shortest and at most 0.6x the mean length of the distractors
  A  an "all/none of the above" option exists and the answer is that option
  E  stem echo: a distinctive stem token appears in the correct option and in no distractor

Population is every row in the chunk. Nothing is sampled, nothing is subtracted.
"""
import json, re, sys, statistics

STOP = set("""the a an and or of in to for with is are was were be been being that this these those
patient patients shows shows showed which what most likely least best next following
""".split())


def rows(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('['):s.rindex(']') + 1])


def tokens(t):
    return [w for w in re.findall(r"[A-Za-z][A-Za-z'-]{6,}", t or '') if w.lower() not in STOP]


def score(d):
    flags = {}
    for r in d:
        opts = r.get('options') or []
        ans = r.get('answer')
        if not opts or not isinstance(ans, int) or not (0 <= ans < len(opts)):
            continue
        lens = [len(o) for o in opts]
        others = [l for i, l in enumerate(lens) if i != ans]
        hits = []
        if others and lens[ans] > max(others) and lens[ans] >= 1.5 * statistics.mean(others):
            hits.append('L')
        if others and lens[ans] < min(others) and lens[ans] <= 0.6 * statistics.mean(others):
            hits.append('S')
        for i, o in enumerate(opts):
            if re.search(r'\b(all|none) of the above\b', o, re.I) and i == ans:
                hits.append('A')
                break
        stem = ' '.join(filter(None, [r.get('stem'), r.get('ask')])).lower()
        st = set(w.lower() for w in tokens(stem))
        if st:
            corr = set(w.lower() for w in tokens(opts[ans]))
            dis = set()
            for i, o in enumerate(opts):
                if i != ans:
                    dis |= set(w.lower() for w in tokens(o))
            if corr & st and not ((corr & st) & dis):
                hits.append('E')
        if hits:
            flags[r['id']] = hits
    return flags


def main():
    for label, path in (('before (step1-8edc3281.js)', '/downloads/z299/step1-8edc3281.js'),
                        ('served (step1-4a77068bb4bda573.js)', '/tmp/srv-step1.js')):
        try:
            d = rows(path)
        except FileNotFoundError:
            print(label, 'MISSING', path)
            continue
        f = score(d)
        per = {k: sum(1 for v in f.values() if k in v) for k in 'LSAE'}
        print('%-38s rows=%d band=%d (%.2f%%)  L=%d S=%d A=%d E=%d'
              % (label, len(d), len(f), 100.0 * len(f) / len(d), per['L'], per['S'], per['A'], per['E']))
        if label.startswith('served'):
            json.dump({'rows': len(d), 'band': len(f), 'per_rule': per,
                       'flagged': [{'id': k, 'rules': v} for k, v in f.items()]},
                      open('/tmp/band-served.json', 'w'), indent=1)
            idx = {r['id']: r for r in d}
            for k, v in f.items():
                r = idx[k]
                print('---', k, ''.join(v), '|', (r.get('topic') or '')[:70])
                for i, o in enumerate(r['options']):
                    print('   %s %s' % ('*' if i == r['answer'] else ' ', o[:150]))


main()

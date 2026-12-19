#!/usr/bin/env python3
"""Run the gate of record over one or more chapters of the served Step 2 CK bank.

usage: gate_chapters.py <ch1> [<ch2> ...]

Each chapter becomes its own bank file, so each run is a self-contained verdict; the summary line
records the verdict, the fail count and the exit code per chapter. Output appends to
/tmp/gate_summary.tsv so successive calls accumulate.
"""
import json, os, subprocess, sys

ROOT = '/downloads'
GATE = os.path.join(ROOT, 'gate_band-v7.96n58-provenance-order-2026-12-13.py')
WRAP = os.path.join(ROOT, 'run_gate-2026-12-12-w16.py')
STORE = os.path.join(ROOT, 'pages_5dd610cd.json')
HEAD = os.path.join(ROOT, 'head-5dd610cd.json')
BANK = '/tmp/bank_s2ck.json'
SUM = '/tmp/gate_summary.tsv'

rows = json.load(open(BANK, encoding='utf-8'))
env = dict(os.environ, STORE_HEAD_JSON=HEAD)

for ch in sys.argv[1:]:
    items = [r for r in rows if str(r.get('chapter')) == ch]
    slug = ch.lower().replace(' ', '_').replace('/', '-')
    p = '/tmp/bank_%s.json' % slug
    json.dump(items, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    import hashlib
    sha = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
    log = '/tmp/gate_%s.log' % slug
    with open(log, 'w', encoding='utf-8') as fh:
        rc = subprocess.call([sys.executable, WRAP, GATE, p, STORE,
                              '--family', 'usmle_step2ck', '--served-form',
                              '--expect-served-sha', sha, '--max-url-fetches', '0'],
                             stdout=fh, stderr=subprocess.STDOUT, env=env, timeout=300)
    verdict, fails, classes = '', '', []
    for line in open(log, encoding='utf-8'):
        if '-- VERDICT:' in line:
            verdict = line.strip()[:160]
        if line.startswith('-- exit ') and 'fail row' in line:
            fails = line.strip()[:120]
        if ' PARTIAL MEMBERSHIP ' in line:
            classes.append(line.split('PARTIAL MEMBERSHIP ')[1].split(' |')[0].strip())
    with open(SUM, 'a', encoding='utf-8') as fh:
        fh.write('%s\t%d\t%d\t%s\t%s\n' % (ch, len(items), rc, verdict or '(no verdict line)', '; '.join(classes)))
    print('%-38s %4d items rc=%d  %s' % (ch, len(items), rc, (verdict or '(no verdict line)')[:110]))

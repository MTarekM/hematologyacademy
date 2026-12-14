#!/usr/bin/env python3
"""Prove, from the live site, that the served morphology table holds neither refuse key
and still holds the three recorded keys.

Fetches version.json, then the entry it names, then the chunk the entry asks for, and tests
SET MEMBERSHIP of the whole key strings in haMorphReports.
"""
import json, re, subprocess, sys

BASE = 'https://mtarekm.github.io/hematologyacademy/'


def get(url):
    r = subprocess.run(['curl', '-sS', '-L', '--max-time', '60', url], capture_output=True)
    if r.returncode != 0:
        raise SystemExit('fetch failed %s: %s' % (url, r.stderr.decode()[:200]))
    return r.stdout


def table_keys(text):
    i = text.index('var haMorphReports=')
    start = text.index('{', i)
    depth = 0
    for j in range(start, len(text)):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                return json.loads(text[start:j + 1])
    raise SystemExit('table not closed')


def main():
    ver = json.loads(get(BASE + 'version.json'))
    print('version.json build', ver.get('build'), 'entry', ver.get('entry'))
    entry = get(BASE + ver['entry'].lstrip('./'))
    print('entry %d B' % len(entry))
    m = re.search(rb'["\'(]\.?/?((?:assets/)?app-[0-9a-f]+\.js)', entry)
    chunk_name = m.group(1).decode()
    chunk_name = chunk_name if chunk_name.startswith('assets/') else 'assets/' + chunk_name
    print('entry asks for', chunk_name)
    chunk = get(BASE + chunk_name)
    print('chunk %d B' % len(chunk))
    import hashlib
    print('chunk sha256', hashlib.sha256(chunk).hexdigest())
    table = table_keys(chunk.decode('utf-8', 'replace'))
    print('served table keys', len(table))
    refuse = ['ash:63773:799914', 'ash:63792:799923']
    recorded = ['ash:61050:799857', 'ash:17944:799382', 'ash:63250:799356']
    for k in refuse:
        print('REFUSE  %-22s present: %s' % (k, k in table))
    for k in recorded:
        print('RECORD  %-22s present: %s' % (k, k in table))
    fam = {}
    for k in table:
        fam[k.split(':')[0].split('#')[0]] = fam.get(k.split(':')[0].split('#')[0], 0) + 1
    print('families', fam)
    bad = [k for k in refuse if k in table]
    print('VERDICT', 'FAIL' if bad else 'PASS (neither refuse key in the served table)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

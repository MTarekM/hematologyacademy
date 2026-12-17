#!/usr/bin/env python3
"""Rewrite the bank records from the chunks index.html actually names, and measure them here.

stamp_bank_records.py checks that a record matches the files it names, but it takes the names from the
record, so a record can be internally consistent and still describe a build that stopped being served.
That is what happened at 09:04 on 2026-12-17: banks.json and served-bank.json named step1-e72f7d84 and
s2data-19dee311 while the page served step1-7d6f197d and s2data-717b7242. This takes the names from the
page, so the two cannot drift.

usage: refresh_bank_records_2026-12-17.py [--write]
"""
import argparse, hashlib, json, os, re, datetime

ROOT = '/downloads/z299'
ap = argparse.ArgumentParser()
ap.add_argument('--write', action='store_true')
a = ap.parse_args()

idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
ver = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
build = ver['build']
ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def named(pattern):
    found = sorted(set(re.findall(pattern, idx)))
    if len(found) != 1:
        raise SystemExit('index.html names %d %s files: %s' % (len(found), pattern, found))
    return found[0]

files = {'ug': named(r'step1-[0-9a-f]{16}\.js'),
         's2ck': named(r's2data-[0-9a-f]{16}\.js'),
         'registry': named(r'registry-[0-9a-f]{16}\.js')}

def measure(name):
    b = open(os.path.join(ROOT, name), 'rb').read()
    return len(b), hashlib.sha256(b).hexdigest()

banks = json.load(open(os.path.join(ROOT, 'banks.json'), encoding='utf-8'))
served = json.load(open(os.path.join(ROOT, 'served-bank.json'), encoding='utf-8'))

for key, name in files.items():
    n, h = measure(name)
    if key in banks['banks']:
        banks['banks'][key].update({'file': name, 'bytes': n, 'sha256': h})
    print('%-9s %-30s %10d B  %s' % (key, name, n, h[:16]))
for key, name in (('ug', files['ug']), ('s2ck', files['s2ck'])):
    n, h = measure(name)
    if key in served.get('banks', {}):
        served['banks'][key].update({'name': name, 'bytes': n, 'sha256': h})
served['bank'] = files['ug']
served['sha256'] = measure(files['ug'])[1]

for rec in (banks, served):
    rec['build'] = build
    rec['measured_build'] = build
    rec['written_at'] = ts
banks['derived_from'] = ('the names index.html loads, measured in this worktree at write time; '
                         'build and measured_build read from version.json in the same run')

print('build', build, 'written_at', ts)
if a.write:
    for name, rec in (('banks.json', banks), ('served-bank.json', served)):
        with open(os.path.join(ROOT, name), 'w', encoding='utf-8') as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print('written', name)
else:
    print('dry run: nothing written')

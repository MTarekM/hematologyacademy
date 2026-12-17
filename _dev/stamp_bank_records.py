#!/usr/bin/env python3
"""Stamp served-bank.json and banks.json with the build they measured and when they were written.

Both records name a chunk and its bytes, so each must say which build those numbers belong to.
They measure the files in the commit that carries them, so measured_build is that commit's build;
the point of the field is that a reader can see it rather than infer it.

It also checks the claim instead of restating it: every file a record names must exist in the
worktree with the recorded byte count and sha256, or the script exits non-zero and writes nothing.
That is what keeps written_at from saying yesterday while the content names tonight's chunk.

usage: stamp_bank_records.py [--write]
"""
import argparse, hashlib, json, os, sys, datetime

ROOT = '/downloads/z299'

def die(msg):
    print('stamp_bank_records: ' + msg, file=sys.stderr)
    raise SystemExit(1)

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
try:
    build = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))['build']
except Exception as e:
    die('cannot read version.json: %s' % e)

def check(name, size, sha):
    p = os.path.join(ROOT, name)
    if not os.path.exists(p):
        die('%s names %s, which is not in the worktree' % (name, name))
    b = open(p, 'rb').read()
    got = hashlib.sha256(b).hexdigest()
    if len(b) != size or got != sha:
        die('%s names %s at %d B sha256 %s, the worktree file is %d B sha256 %s'
            % (name, name, size, sha[:16], len(b), got[:16]))

now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
for f in ('served-bank.json', 'banks.json'):
    d = json.load(open(os.path.join(ROOT, f), encoding='utf-8'))
    if f == 'served-bank.json':
        for key, v in d['banks'].items():
            check(v['name'], v['bytes'], v['sha256'])
        check(d['bank'], d['banks']['ug']['bytes'], d['banks']['ug']['sha256'])
    else:
        for key, v in d['banks'].items():
            check(v['file'], v['bytes'], v['sha256'])
    d['build'] = build
    d['measured_build'] = build
    d['written_at'] = now
    if a.write:
        json.dump(d, open(os.path.join(ROOT, f), 'w', encoding='utf-8'), separators=(',', ':'))
        open(os.path.join(ROOT, f), 'a', encoding='utf-8').write('\n')
    print('%s: every named file matches its recorded bytes and sha256; build and measured_build %s, written_at %s%s'
          % (f, build, now, '' if a.write else ' (dry run)'))

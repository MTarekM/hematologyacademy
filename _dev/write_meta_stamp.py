#!/usr/bin/env python3
"""Write meta.json's measured_build and measured_at, in the same run that verifies the part list.

The two fields describe one event: this list was measured against that build at that instant. So the
instant is taken once, the guard is run against the served origin on the candidate that carries it,
and the file is only replaced when the guard passes. A failed guard exits non-zero and leaves
meta.json untouched.

This is the migration that introduces the fields. The writers that cut a store part list must set
them themselves from now on (see the note at the end of _dev/rebuild_ug_items_strip_2026-12-17.py);
this script exists because tonight's change adds the fields to a list that is not being re-cut.

usage: write_meta_stamp.py [--write]
"""
import argparse, datetime, hashlib, json, os, subprocess, sys

ROOT = '/downloads/z299'
META = os.path.join(ROOT, 'meta.json')

ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
try:
    build = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))['build']
except Exception as e:
    print('write_meta_stamp: cannot read version.json: %s' % e, file=sys.stderr); raise SystemExit(1)
if not isinstance(build, str) or not build.strip():
    print('write_meta_stamp: version.json has no usable build', file=sys.stderr); raise SystemExit(1)

d = json.load(open(META, encoding='utf-8'))
before_v = d.get('v')
d['v'] = 4
d['measured_build'] = build
d['measured_at'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
cand = os.path.join('/tmp', 'meta-candidate-%d.json' % os.getpid())
json.dump(d, open(cand, 'w', encoding='utf-8'), separators=(',', ':'))
print('candidate: v %r -> 4, measured_build %r, measured_at %r' % (before_v, d['measured_build'], d['measured_at']))
r = subprocess.run([sys.executable, os.path.join(ROOT, '_dev', 'verify_meta_parts.py'), '--meta', cand])
if r.returncode != 0:
    print('write_meta_stamp: the guard failed; meta.json is untouched', file=sys.stderr)
    raise SystemExit(r.returncode)
if a.write:
    b = open(cand, 'rb').read()
    open(META, 'wb').write(b)
    print('wrote meta.json: %d B, sha256 %s' % (len(b), hashlib.sha256(b).hexdigest()))
else:
    print('dry run: guard passed, meta.json untouched')
os.unlink(cand)

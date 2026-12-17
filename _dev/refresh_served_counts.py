#!/usr/bin/env python3
"""Regenerate the served counts and commit them, so the block cannot go stale after a deploy.

Run this after any deploy that changes step1, s2data, c:ug-items or c:mrcp-items, once the Pages run
for that commit has finished. It fetches the served bytes, rewrites served-counts.json and
_dev/served-counts.md, and commits and pushes only if the JSON actually changed.
"""
import hashlib, json, os, subprocess, sys

ROOT = '/downloads/z299'
PAT = open('/home/sandbox/.vault/github-pat-39b78a/password').read().strip()
REPO = 'https://github.com/MTarekM/hematologyacademy.git'


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def main():
    before = open(ROOT + '/served-counts.json', 'rb').read() if os.path.exists(ROOT + '/served-counts.json') else b''
    r = run([sys.executable, '_dev/served_counts.py'])
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit('served_counts.py failed; nothing committed')
    after = open(ROOT + '/served-counts.json', 'rb').read()
    print('served-counts.json sha256', hashlib.sha256(after).hexdigest()[:16])
    if before == after:
        print('unchanged; nothing to commit')
        return 0
    d = json.loads(after)
    msg = ('counts: served counts at %s, %d items across the five banks\n\n'
           'Regenerated from the origin, not from the working copy: Step 1 %d, Step 2 CK %d, Step 3 %d, '
           'MRCP Part 1 %d, MRCP Part 2 %d, total %d. Every entry carries the part it was counted from with that '
           "part's size and sha256, and the test used to count a row.\n"
           % (d['measured_build'], d['counts']['total']['items'], d['counts']['step1']['items'],
              d['counts']['step2ck']['items'], d['counts']['step3']['items'],
              d['counts']['mrcp_p1']['items'], d['counts']['mrcp_p2']['items'],
              d['counts']['total']['items']))
    run(['git', 'add', 'served-counts.json', '_dev/served-counts.md'])
    c = run(['git', '-c', 'user.name=deploy', '-c', 'user.email=deploy@local', 'commit', '-q', '-m', msg])
    if c.returncode != 0:
        print(c.stdout[-1000:], c.stderr[-1000:])
        raise SystemExit('commit failed')
    p = run(['git', 'push', 'https://x-access-token:%s@github.com/MTarekM/hematologyacademy.git' % PAT, 'HEAD:main'])
    print('push', p.returncode, (p.stdout + p.stderr).replace(PAT, '***')[-400:])
    return p.returncode


if __name__ == '__main__':
    sys.exit(main())

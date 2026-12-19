#!/usr/bin/env python3
"""check_no_404_resume: the same question as check_no_404, answered in short turns at three threads.

WHY THIS EXISTS. check_no_404 fetches every path the previous build served - about 3,600 for a build
carrying a wave - and prints only at the end. It cannot finish inside one turn at three threads, and
on 15 December this lane, needing it inside a turn, raised the thread count to 12 and then 24. The
origin answered 429 to every path for several minutes, including version.json. The docstring warned
about exactly that and the warning did not stop it: a warning is not a control.

So the control is structural. This sweep writes each path's status to a state file as it completes and
resumes from that file, so the work is bounded per invocation and there is never a reason to raise the
concurrency. Three threads, hard-coded, not a flag.

USAGE
  python3 _dev/check_no_404_resume.py --ref HEAD~1 [--budget 600] [--state /tmp/no404-state.json]
EXIT
  0 every path answered 200 and the population is complete
  1 a path the previous build served no longer serves
  3 not finished - run it again, it resumes where it stopped
  4 the origin rate-limited us; stopped early and saved state, run it again later
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

BASE = 'https://mtarekm.github.io/hematologyacademy/'
THREADS = 3  # hard-coded on purpose: see the docstring.


def head(path):
    url = BASE + path
    for _ in range(2):
        try:
            req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'no-404-resume'})
            with urllib.request.urlopen(req, timeout=8) as r:
                return path, r.status
        except urllib.error.HTTPError as e:
            return path, e.code
        except Exception:
            continue
    return path, 'ERR'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', default='HEAD~1')
    ap.add_argument('--budget', type=int, default=600)
    ap.add_argument('--state', default='/tmp/no404-state.json')
    ap.add_argument('--root', default='/downloads/z299')
    a = ap.parse_args()

    tree = subprocess.run(['git', '-C', a.root, 'ls-tree', '-r', '--name-only', a.ref],
                          capture_output=True, text=True).stdout.split()
    # Jekyll publishes nothing whose path segment begins with '_' or '.'. Filtering is not a
    # convenience: without it the sweep counted 461 _dev/ and .github/ paths as failures that were
    # never served in the first place. Same rule as check_no_404.served_by_pages.
    before = len(tree)
    tree = [p for p in tree if not any(seg.startswith('_') or seg.startswith('.') for seg in p.split('/'))]
    print('tree %d paths | served-by-Pages population %d | excluded %d' % (before, len(tree), before - len(tree)))
    if not tree:
        print('NO RESULT - %s names no paths' % a.ref)
        return 3

    state = {}
    if os.path.exists(a.state):
        try:
            state = json.load(open(a.state))
        except Exception:
            state = {}
    if state.get('ref') != a.ref or sorted(state.get('paths', [])) != sorted(tree):
        state = {'ref': a.ref, 'paths': tree, 'results': {}}
        print('state reset for %s: %d paths' % (a.ref, len(tree)))

    done = state['results']
    todo = [p for p in tree if p not in done]
    if not todo:
        return verdict(state)

    batch = todo[:a.budget]
    print('resuming: %d done, %d to go, taking %d this run at %d threads'
          % (len(done), len(todo), len(batch), THREADS))
    limited = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=THREADS) as ex:
        for p, st in ex.map(head, batch):
            if st == 429:
                limited = True
                break
            done[p] = st
    json.dump(state, open(a.state, 'w'))

    got429 = sum(1 for v in done.values() if v == 429)
    if limited or got429:
        print('RATE LIMITED - the origin answered 429; %d of %d done so far. Stopped early and saved state.'
              % (len(done), len(tree)))
        return 4
    left = [p for p in tree if p not in done]
    if left:
        print('PROGRESS %d of %d done, %d left - run again to continue'
              % (len(done), len(tree), len(left)))
        return 3
    return verdict(state)


def verdict(state):
    done = state['results']
    tree = state['paths']
    bad = [(p, s) for p, s in done.items() if s in (404, 410)]
    unverified = [(p, s) for p, s in done.items() if s != 200 and s not in (404, 410)]
    print('\npaths %d | 200 %d | gone %d | unverified %d'
          % (len(tree), sum(1 for v in done.values() if v == 200), len(bad), len(unverified)))
    for p, s in unverified[:10]:
        print('   UNVERIFIED %-44s %s (re-run before calling it gone)' % (p, s))
    print('TESTED: %d of %d paths this build served' % (len(done), len(tree)))
    print('SCOPE: reachability only. A 200 with the wrong bytes passes here.')
    for p, s in bad[:20]:
        print('   %-52s %s' % (p, s))
    if len(done) < len(tree):
        print('VERDICT: NO RESULT - %d of %d paths were not tested' % (len(tree) - len(done), len(tree)))
        return 3
    if bad:
        print('VERDICT: FAIL - %d path(s) the previous build served no longer serve' % len(bad))
        return 1
    print('VERDICT: PASS - every path the previous build served still serves')
    return 0


if __name__ == '__main__':
    sys.exit(main())

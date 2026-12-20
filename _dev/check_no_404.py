#!/usr/bin/env python3
"""check_no_404: a publish must not turn a URL that answered 200 into a 404, unless the commit names the removal.

WHY THIS EXISTS, measured on 14 December 2026. Two casualties in one evening were invisible to every
check the lane had, because both were files an OLDER build named and no manifest of the new build did:
  - the prune deleted c27128bafd5a6b3c.bin, the MRCP pack z562's meta.json names. z562 stopped resolving.
  - the same prune deleted assets/entry-poolready.js and assets/app-poolready.js while leaving
    index-poolready.html in place, so a page that answers 200 can no longer boot.
check_preloads.py asks whether TODAY'S page resolves. This asks whether YESTERDAY'S still does. They are
different questions and the second one is the rollback question.

WHAT IT DOES
  reads the previous build's tree from git (git ls-tree -r <ref>), takes every path that tree served,
  and fetches each one from the origin. Any non-200 is a failure unless the path is passed with --allow
  (the form for a removal the commit message names explicitly).

USAGE
  python3 _dev/check_no_404.py [--ref HEAD~1] [--origin https://mtarekm.github.io/hematologyacademy]
                              [--allow path ...] [--assets-only] [--threads 8] [--json]
EXIT
  0 every path the previous build served still serves; 1 a path is missing; 3 the ref could not be read.

SCOPE, stated on every run: this proves reachability, not correctness. A file that answers 200 with the
wrong bytes passes here, and a path that never served is not in the previous build's list at all.

NEGATIVE CONTROL, fired 14 December 2026 at 18:15: run against the pre-prune tree 2c32bec in the narrow
form it named 83 of 125 loose assets gone (404), including assets/entry-poolready.js and
assets/app-poolready.js, with 0 unverified. That is the case it was built for, and it fires.

THREADS, settled 15 December 2026 and not to be reopened from the timing alone: 3 stays the default.
A full sweep at 2,754 paths takes about 90 seconds at 3 and about 17 at 8, and 8 was clean on three
consecutive runs - but 12 threads made the origin answer 429 for whole runs on 14 December, and the
failure mode is a path counted UNVERIFIED, which is a check that reports doubt and then gets skipped.
8 is the documented fast path for a full sweep, passed explicitly; 3 is what the publish path runs.
429 and 5xx stay UNVERIFIED, never missing.

RATE LIMITING, learned on 14 December 2026 the hard way: a sweep at 12 threads made GitHub Pages answer 429
for every subsequent request, including paths known to serve, and the first version of this script counted
those as missing. The default is now 3 threads with backoff, 429 and 5xx are UNVERIFIED rather than missing,
and the exit code separates the two (1 gone, 2 unproven, 0 pass). Run it after a pause, never straight after
another full sweep of the same origin.
"""
import argparse, concurrent.futures, json, subprocess, sys, time, urllib.error, urllib.request

ROOT = '/downloads/z299'
ap = argparse.ArgumentParser()
ap.add_argument('--ref', default='HEAD~1')
ap.add_argument('--origin', default='https://mtarekm.github.io/hematologyacademy')
ap.add_argument('--allow', nargs='*', default=[])
ap.add_argument('--assets-only', action='store_true', help='narrow form: only assets/ paths no manifest names')
ap.add_argument('--threads', type=int, default=3)
ap.add_argument('--json', action='store_true')
a = ap.parse_args()

def git(*args):
    return subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True, text=True)

def paths_at(ref):
    r = git('ls-tree', '-r', '--name-only', ref)
    if r.returncode != 0:
        print('REF FAULT: %s' % r.stderr.strip()); sys.exit(3)
    return [p for p in r.stdout.splitlines() if p.strip()]

def named_by_manifest(ref):
    r = git('show', '%s:meta.json' % ref)
    if r.returncode != 0:
        return set()
    try:
        meta = json.loads(r.stdout)
    except Exception:
        return set()
    return {f.get('n') for f in meta.get('files', []) if f.get('n')}

def head(path, tries=3):
    """200 = served. 404/410 = gone, which is the failure this gate exists for. Anything else - 429, 5xx,
    a timeout - is UNVERIFIED and is never counted as missing or as a pass. Measured the hard way on
    14 December: at 12 threads the origin answered 429 for whole runs, and a first version of this script
    reported 457 'missing' paths that were nothing of the kind. A gate that calls rate limiting a
    regression is worse than no gate."""
    url = '%s/%s' % (a.origin.rstrip('/'), path)
    last = None
    for i in range(tries):
        req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'no-404-check'})
        try:
            # 6 s, not 25: a served path answers in about 10 ms (2,900 paths, 28 s at 12
            # threads). A 25 s budget made the whole run unfinishable and it printed the
            # previous-build line with no verdict - a check that looks like a result.
            with urllib.request.urlopen(req, timeout=6) as resp:
                return path, resp.status, resp.headers.get('content-length')
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return path, e.code, None
            last = e.code
        except Exception as e:
            last = str(e)
        time.sleep(1.5 * (i + 1))
    return path, last, None

def served_by_pages(p):
    """Jekyll, which GitHub Pages runs on every deploy, does not publish a path any of whose segments
    begins with '_' or '.'. Measured on 14 December 2026: the z568 tree holds 1,828 files and 437 of them
    return 404 from the origin, and every one of those 437 sits under _dev/ or _test/. Filtering them out
    is not a convenience, it is what 'a URL that answered 200' actually means here."""
    return not any(seg.startswith('_') or seg.startswith('.') for seg in p.split('/'))

prev = [p for p in paths_at(a.ref) if served_by_pages(p)]
if a.assets_only:
    named = named_by_manifest(a.ref)
    prev = [p for p in prev if p.startswith('assets/') and p not in named]
print('previous build %s: %d paths served by that tree%s' % (a.ref, len(prev), ' (assets/ paths no manifest names)' if a.assets_only else ''))
results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=a.threads) as ex:
    for r in ex.map(head, prev):
        results.append(r)
gone = [r for r in results if r[1] in (404, 410)]
unverified = [r for r in results if r[1] not in (200, 404, 410)]
bad = gone + unverified
allowed = [r for r in bad if r[0] in set(a.allow)]
missing = [r for r in gone if r[0] not in set(a.allow)]
for p, st, _ in missing:
    print('MISSING  %-52s %s' % (p, st))
for p, st, _ in [r for r in unverified if r[0] not in set(a.allow)]:
    print('UNVERIFIED %-50s %s' % (p, st))
for p, st, _ in allowed:
    print('ALLOWED  %-52s %s  (named in the commit)' % (p, st))
print('\npaths %d | 200 %d | gone %d | unverified %d | allowed %d | failing %d'
      % (len(results), len(results) - len(bad), len(gone), len(unverified), len(allowed), len(missing)))
print('TESTED: %d of %d paths this build served' % (len(results), len(prev)))
if not results:
    print('VERDICT: NO RESULT - zero paths were tested, so nothing here says the site is up')
    sys.exit(2)
print('SCOPE: reachability only. A 200 with the wrong bytes passes here; a path that never served is not in this list.')
if missing:
    print('VERDICT: FAIL - %d path(s) the previous build served now return 404/410' % len(missing))
elif unverified:
    print('VERDICT: UNPROVEN - %d path(s) could not be read (rate limit or server error); re-run rather than passing' % len(unverified))
else:
    print('VERDICT: PASS - every path the previous build served still serves')
if a.json:
    print(json.dumps([{'path': p, 'status': s} for p, s, _ in results]))
sys.exit(1 if missing else (2 if unverified else 0))

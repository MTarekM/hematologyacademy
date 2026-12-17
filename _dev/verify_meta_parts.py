#!/usr/bin/env python3
"""Verify a meta.json against the served origin, part by part, before it is published.

Refuses (exit 1, nothing published) when:
  - measured_build or measured_at is absent from the candidate (absent fails, it does not pass);
  - a named part is absent from the served set;
  - a named part's byte count or sha256 differs from the record;
  - a named part cannot be fetched at all (unfetchable is a failure, not a skip).
Prints its denominator every run, "<n> parts verified against <n> named".
The orphan class - parts served but not named by this record - is OUT OF SCOPE here and is named
as such in the output rather than left for silence to imply coverage.

usage: verify_meta_parts.py --meta PATH [--origin URL] [--concurrency 4]
"""
import argparse, concurrent.futures, hashlib, json, subprocess, sys, time, urllib.request

ORIGIN = 'https://mtarekm.github.io/hematologyacademy/'

def fetch(name, origin):
    url = origin.rstrip('/') + '/' + name
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            if r.status != 200:
                return name, None, 'HTTP %s' % r.status
            return name, r.read(), None
    except Exception as e:
        return name, None, 'unfetchable: %s' % e.__class__.__name__

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--meta', required=True)
    ap.add_argument('--origin', default=ORIGIN)
    ap.add_argument('--concurrency', type=int, default=4)
    a = ap.parse_args()
    d = json.load(open(a.meta, encoding='utf-8'))
    fails = []
    for f in ('measured_build', 'measured_at'):
        v = d.get(f)
        if not isinstance(v, str) or not v.strip():
            fails.append('missing %s in the candidate' % f)
    entries = [x for x in d.get('files', []) if isinstance(x.get('n'), str) and x['n'].endswith('.bin')]
    by_name = {}
    aliases = []
    for e in entries:
        if e['n'] in by_name:
            if by_name[e['n']]['h'] != e['h']:
                fails.append('%s: named twice with different hashes (%s, %s)'
                             % (e['n'], by_name[e['n']]['h'], e['h']))
            else:
                aliases.append((e['n'], by_name[e['n']]['k'], e['k']))
        else:
            by_name[e['n']] = e
    parts = list(by_name.values())
    named = len(parts)
    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        for name, body, err in ex.map(lambda p: fetch(p['n'], a.origin), parts):
            p = by_name[name]
            if err:
                fails.append('%s: %s' % (name, err)); continue
            if len(body) != p['sz']:
                fails.append('%s: %d B served, %d B recorded' % (name, len(body), p['sz'])); continue
            got = hashlib.sha256(body).hexdigest()
            # the record carries the sha256 prefix, so compare exactly as many hex digits as it carries
            if got[:len(p['h'])] != p['h']:
                fails.append('%s: sha256 %s served, %s recorded' % (name, got[:len(p['h'])], p['h'])); continue
            ok += 1
    # ONE SPACED RETRY for a part that did not load, never a loop: the origin answers a lone 503 under
    # a burst and then serves the same part fine, so a single non-200 is retried once before it is
    # called a failure. A part that stays down still fails the run.
    retried = []
    if fails:
        retry_names = [f.split(':')[0] for f in fails if ': unfetchable' in f or 'HTTP ' in f]
        retry_names = [n for n in retry_names if n in by_name]
        if retry_names:
            time.sleep(2)
            for name in retry_names:
                nm, body, err = fetch(name, a.origin)
                p = by_name[nm]
                if err:
                    continue
                if len(body) != p['sz'] or hashlib.sha256(body).hexdigest()[:len(p['h'])] != p['h']:
                    continue
                fails = [f for f in fails if not f.startswith(nm + ':')]
                retried.append(nm)
                ok += 1
    print('%d parts verified against %d named (%d entries, %d name(s) aliased to a second key)%s'
          % (ok, named, len(entries), len(aliases), (', %d needed one retry' % len(retried)) if retried else ''))
    for n, k1, k2 in aliases:
        print('  alias: %s is named by both %r and %r, same hash' % (n, k1, k2))
    print('out of scope: parts served but not named by this record (the orphan class) are not checked here')
    print('measured_build %r, measured_at %r' % (d.get('measured_build'), d.get('measured_at')))
    if fails:
        print('FAILED (%d):' % len(fails))
        for f in fails[:40]:
            print('  ' + f)
        if len(fails) > 40:
            print('  ... %d more' % (len(fails) - 40))
        return 1
    if ok != named:
        print('FAILED: %d verified of %d named' % (ok, named))
        return 1
    print('PASS: every named part is served with the recorded bytes and sha256')
    return 0

if __name__ == '__main__':
    sys.exit(main())

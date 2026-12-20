#!/usr/bin/env python3
"""Verify a build against build-manifest.json with no key.

This is the half a reader can run: it needs sha256 and the files, nothing else. It checks both
sides of the binding and refuses rather than warns, because a publish that leaves the chunk and the
parts disagreeing is the failure the manifest exists to prevent - and the quiet direction, where the
ciphertext is right and the chunk is stale, is the one a gate on ciphertext alone cannot see.

  --root DIR      verify a working tree (default /downloads/z299)
  --manifest PATH read a manifest other than <root>/build-manifest.json
  --url BASE      verify the SERVED build instead: fetch the manifest, the chunk and every part

Exit 0 every check passed. Exit 1 a disagreement, with both hashes printed. Exit 2 could not run.
A number in the manifest that disagrees with a served byte is the manifest being wrong: the served
bytes win and the generator must be re-run, never the manifest edited.
"""
import argparse, hashlib, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
canon = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
sha = lambda b: hashlib.sha256(b).hexdigest()
SCHEMA = 'ha-build-manifest/1'


def fetch(url, tries=3):
    # a 5xx from the CDN during a deploy is not a disagreement about bytes. Retry it, and if it
    # still will not come, say so as UNVERIFIED rather than reporting a mismatch: a check that
    # cannot tell "the bytes differ" from "the bytes would not come" reports the network as a fault.
    import time as _t
    last = None
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={'Cache-Control': 'no-cache'}),
                                       timeout=60)
            return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                _t.sleep(1.5 * (i + 1)); continue
            raise
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--manifest')
    ap.add_argument('--url')
    a = ap.parse_args()
    bad = []

    if a.url:
        base = a.url.rstrip('/') + '/'
        try:
            man = json.loads(fetch(base + 'build-manifest.json'))
        except Exception as e:
            print('CANNOT CHECK: no build-manifest.json at %sbuild-manifest.json (%s)' % (base, e))
            return 2
        get = lambda n: fetch(base + n)
        get_ver = lambda: json.loads(fetch(base + 'version.json'))
    else:
        root = a.root
        mp = a.manifest or os.path.join(root, 'build-manifest.json')
        if not os.path.exists(mp):
            print('CANNOT CHECK: no manifest at %s' % mp)
            return 2
        man = json.load(open(mp, encoding='utf-8'))
        get = lambda n: open(os.path.join(root, n), 'rb').read()
        get_ver = lambda: json.load(open(os.path.join(root, 'version.json')))

    if man.get('schema') != SCHEMA:
        print('CANNOT CHECK: manifest schema is %r, this checker reads %r' % (man.get('schema'), SCHEMA))
        return 2

    ver = get_ver()
    if man['build'] != ver['build']:
        bad.append('build: manifest says %s, version.json says %s' % (man['build'], ver['build']))

    # plaintext side: what a reader with only the chunk can check
    p = man['plaintext']
    # the manifest carries the specifier the page uses, so a reader with only the manifest can fetch
    # the chunk; older manifests carry the bare name, which still resolves from the site root
    chunk_ref = p.get('path') or p['name']
    chunk_ref = chunk_ref[2:] if chunk_ref.startswith('./') else chunk_ref
    try:
        raw = get(chunk_ref)
    except Exception as e:
        bad.append('chunk %s: cannot fetch (%s)' % (chunk_ref, e))
        raw = None
    if raw is not None:
        got = sha(raw)
        if len(raw) != p['bytes']:
            bad.append('chunk %s: manifest says %d B, bytes are %d B' % (p['name'], p['bytes'], len(raw)))
        if got != p['sha256']:
            bad.append('chunk %s: manifest sha256 %s, bytes hash %s' % (p['name'], p['sha256'], got))
        if not p['name'].startswith('s2data-%s' % got[:8]):
            bad.append('chunk %s: its name is not the hash of its own bytes (%s)' % (p['name'], got))

    # encrypted side: every part against its own h, then the set hash
    parts = man['encrypted']['parts']
    set_sha = sha(canon(parts).encode())
    if set_sha != man['encrypted']['parts_set_sha256']:
        bad.append('parts set: manifest set sha256 %s, this list hashes to %s'
                   % (man['encrypted']['parts_set_sha256'], set_sha))
    # 976 parts one at a time over the network is minutes; the same check is seconds in parallel.
    # Local reads are cheap either way, so one code path serves both.
    def one(x):
        try:
            ct = get(x['n'])
        except Exception as e:
            return x, None, 'UNFETCHABLE (%s)' % e
        got = sha(ct)
        if len(ct) != x['sz']:
            return x, got, 'manifest says %d B, bytes are %d B' % (x['sz'], len(ct))
        if not got.startswith(x['h']):
            return x, got, 'manifest h %s, bytes hash %s' % (x['h'], got)
        return x, got, None
    seen = 0
    unfetched = []
    with ThreadPoolExecutor(max_workers=24) as ex:
        for x, got, why in ex.map(one, parts):
            if got is not None:
                seen += 1
            if why:
                if why.startswith('UNFETCHABLE'):
                    unfetched.append('part %s: %s' % (x['n'], why))
                else:
                    bad.append('part %s: %s' % (x['n'], why))

    print('manifest   build %s, %d parts, chunk %s' % (man['build'], len(parts), p['name']))
    if bad:
        for b in bad:
            print('MISMATCH  ' + b)
        for u in unfetched:
            print('UNVERIFIED ' + u)
        print('VERDICT: FAIL - %d disagreement(s), %d part(s) could not be fetched. The served bytes '
              'are the authority: re-run the generator, never edit the manifest.'
              % (len(bad), len(unfetched)))
        return 1
    if unfetched:
        for u in unfetched:
            print('UNVERIFIED ' + u)
        print('VERDICT: INCOMPLETE - the chunk and %d of %d parts agree, %d part(s) could not be '
              'fetched. Not a pass: what could not be read was not checked.' % (seen, len(parts), len(unfetched)))
        return 2
    print('VERDICT: PASS - the chunk hashes to the manifest and %d of %d parts hash to theirs'
          % (seen, len(parts)))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Prove a served build the way a student's page reaches it, and gate its image keys.

usage:
  prove_served_build.py [--expect-label z482] [--expect-bytes N] [--expect-sha HEX]

What it does, in the order a page does it:
  1. reads version.json from the origin;
  2. reads index.html's meta ha-entry and checks it agrees with version.json;
  3. fetches the served entry and extracts the chunk path THE ENTRY ASKS FOR, refusing the
     "assets/app-....js" form that made z481 point at /assets/assets/app-....js;
  4. fetches that path from the entry's own base and compares size and sha256;
  5. runs _dev/image_key_gate.py on the SERVED bytes, so a controlled image key cannot be live even if a
     module slipped past the build gate.

Exit 0 only when every step agrees. Any mismatch prints the measured value against the expected one.
"""
import argparse, hashlib, json, os, re, subprocess, sys, urllib.request

SITE = 'https://mtarekm.github.io/hematologyacademy/'
HERE = os.path.dirname(os.path.abspath(__file__))


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'instinct-deploy-lane'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--expect-label')
    ap.add_argument('--expect-bytes', type=int)
    ap.add_argument('--expect-sha')
    a = ap.parse_args()

    v = json.loads(fetch(SITE + 'version.json'))
    print('version.json: build %s entry %s' % (v['build'], v['entry']))
    if a.expect_label and v['build'] != a.expect_label:
        sys.exit('MISMATCH: origin serves %s, expected %s' % (v['build'], a.expect_label))

    idx = fetch(SITE + 'index.html').decode('utf-8', 'replace')
    m = re.search(r'name="ha-entry" content="\./(assets/entry-[0-9a-f]+\.js)"', idx)
    if not m:
        sys.exit('MISMATCH: index.html has no meta ha-entry')
    if m.group(1) != v['entry']:
        sys.exit('MISMATCH: index.html names %s, version.json names %s' % (m.group(1), v['entry']))
    print('index.html names the same entry: %s' % m.group(1))

    entry = fetch(SITE + v['entry'])
    paths = sorted(set(re.findall(rb'\./([A-Za-z0-9_./-]*app-[0-9a-f]+\.js)', entry)))
    if len(paths) != 1:
        sys.exit('MISMATCH: the entry asks for %d distinct chunk paths: %r' % (len(paths), paths))
    rel = paths[0].decode()
    if rel.startswith('assets/'):
        sys.exit('REFUSED: the entry asks for ./%s, which resolves to /assets/%s and does not exist; '
                 'the reference must be bare relative to assets/' % (rel, rel))
    print('the entry asks for ./%s' % rel)

    chunk = fetch(SITE + 'assets/' + rel)
    sha = hashlib.sha256(chunk).hexdigest()
    print('served chunk assets/%s: %d B sha256 %s' % (rel, len(chunk), sha))
    if a.expect_bytes and len(chunk) != a.expect_bytes:
        sys.exit('MISMATCH: served chunk is %d B, expected %d' % (len(chunk), a.expect_bytes))
    if a.expect_sha and sha != a.expect_sha:
        sys.exit('MISMATCH: served chunk sha is %s, expected %s' % (sha, a.expect_sha))

    tmp = '/tmp/prove_served_%s.js' % rel.replace('/', '_')
    open(tmp, 'wb').write(chunk)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'image_key_gate.py'), tmp],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        sys.exit('REFUSED: the served chunk fails the image-key gate')
    print('PASS: the served build resolves, matches, and carries no controlled image key')
    return 0


if __name__ == '__main__':
    sys.exit(main())

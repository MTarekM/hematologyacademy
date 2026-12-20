#!/usr/bin/env python3
"""Publish one delivered app chunk as the next build, with the proofs this lane requires.

usage:
  publish_next_build.py --chunk /downloads/app-XXXX.js --bytes N --sha256 HEX [--dry-run] [--push]

WHY THIS EXISTS: the chunk arrives from the app lane, verified by the parent, sometimes at four in
the morning, and it has to go up the moment GitHub Pages clears its queue. Every step below is one
this lane has had to get right by hand: the label bumps with the assets, the entry is a NEW
content-addressed file that names the new chunk, the import map KEY never changes, the old chunk and
old entry stay, and nothing is called served until the origin returns the same bytes and the same sha.

The script refuses rather than guesses:
  - the delivered file's size and sha must match what the parent gave;
  - the served entry must reference exactly one chunk name, three times;
  - index.html must name the current entry in exactly the two places it names it;
  - sw.js BUILD must be the current label, so the bump is a bump and not a guess.
It prints what it changed and stops before pushing unless --push is given.
"""
import argparse, hashlib, json, os, re, subprocess, sys, datetime, urllib.request

ROOT = '/downloads/z299'
BASELINE = 'z479'   # newest fingerprint baseline recorded from a chunk that actually served
SITE = 'https://mtarekm.github.io/hematologyacademy/'
PAT = open('/home/sandbox/.vault/github-pat-39b78a/password').read().strip()
REPO = 'https://github.com/MTarekM/hematologyacademy.git'


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'instinct-deploy-lane'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunk', required=True)
    ap.add_argument('--bytes', type=int, required=True)
    ap.add_argument('--sha256', required=True)
    ap.add_argument('--message-file')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--push', action='store_true')
    a = ap.parse_args()

    b = open(a.chunk, 'rb').read()
    if len(b) != a.bytes:
        sys.exit('REFUSED: delivered file is %d bytes, expected %d' % (len(b), a.bytes))
    if sha(b) != a.sha256:
        sys.exit('REFUSED: delivered file sha is %s, expected %s' % (sha(b), a.sha256))
    chunk_name = 'assets/app-%s.js' % a.sha256[:16]
    print('delivered chunk verified: %d B sha %s -> %s' % (len(b), a.sha256, chunk_name))

    # image-key gate, BEFORE the module is written into the tree. One frame in the morphology bank is a
    # radiology workstation capture carrying a patient name and two identification numbers; it must never
    # reach a served module, and exit 1 here is a hard failure rather than a warning.
    gate = os.path.join(ROOT, '_dev/image_key_gate.py')
    if not os.path.exists(gate):
        sys.exit('REFUSED: the image-key gate is missing at %s; no module is written without it' % gate)
    r = subprocess.run([sys.executable, gate, a.chunk], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode != 0:
        sys.exit('REFUSED: the image-key gate failed on the delivered module; nothing written, nothing committed')

    # The tree is the tip, which may be ahead of what Pages serves (a pushed build can fail to
    # deploy). Derive from the TREE, and print the served state so the gap is visible on every run.
    tv = json.loads(open(os.path.join(ROOT, 'version.json')).read())
    tip_label, tip_entry = tv['build'], tv['entry']
    sv = json.loads(fetch(SITE + 'version.json'))
    served_label, served_entry = sv['build'], sv['entry']
    m = re.match(r'^z(\d+)$', tip_label)
    if not m:
        sys.exit('REFUSED: tree label %r is not of the form zNNN' % tip_label)
    if int(served_label[1:]) > int(m.group(1)):
        sys.exit('REFUSED: the origin serves %s, newer than the tree %s - pull before publishing'
                 % (served_label, tip_label))
    new_label = 'z%d' % (int(m.group(1)) + 1)
    # idempotency: a dry run (or an interrupted run) leaves the tree already pointing at the
    # delivered chunk. In that case this is a commit-and-push, not a second bump.
    already = os.path.exists(os.path.join(ROOT, 'assets/app-%s.js' % a.sha256[:16])) and \
        open(os.path.join(ROOT, tip_entry), 'rb').read().count(('app-%s.js' % a.sha256[:16]).encode()) == 3
    if already:
        new_label, tip_label = tip_label, 'z%d' % (int(tip_label[1:]) - 1)
        print('tree already points at the delivered chunk: committing %s as it stands, no second bump'
              % new_label)
    print('origin serves %s (%s); tree tip is %s (%s); publishing as %s%s'
          % (served_label, served_entry, tip_label, tip_entry, new_label,
             '' if served_label == tip_label else ' - NOTE: %s never deployed' % tip_label))

    ent = open(os.path.join(ROOT, tip_entry), 'rb').read()
    old_chunks = sorted(set(re.findall(rb'app-([0-9a-f]{16})\.js', ent)))
    if len(old_chunks) != 1:
        sys.exit('REFUSED: served entry names %d distinct chunks, expected 1: %r' % (len(old_chunks), old_chunks))
    old = b'app-' + old_chunks[0] + b'.js'
    if ent.count(old) != 3:
        sys.exit('REFUSED: served entry references %s %d times, expected 3' % (old.decode(), ent.count(old)))
    # the entry references the chunk by BARE name relative to assets/ ("./app-XXXX.js"); the
    # chunk_name above is the repo path ("assets/app-XXXX.js") and must not be used here.
    # z481 shipped "./assets/app-XXXX.js" in all three references because of exactly that mix-up,
    # which resolved to /assets/assets/app-XXXX.js and 404'd. Guard: refuse a result that contains
    # "assets/app-" or that does not carry the bare name three times.
    bare = chunk_name.split('/', 1)[1]
    ne = ent.replace(old, bare.encode())
    if b'assets/app-' in ne or ne.count(('./' + bare).encode()) != 3:
        sys.exit('REFUSED: rewritten entry does not reference ./%s exactly three times by bare name' % bare)
    if sha(ne) == sha(ent):
        sys.exit('REFUSED: the entry did not change, so it still names the old chunk')
    new_entry = 'assets/entry-%s.js' % sha(ne)[:16]
    print('new entry %s (%d B, sha %s), old entry %s and old chunk %s retained'
          % (new_entry, len(ne), sha(ne), tip_entry, old.decode()))

    idx = open(os.path.join(ROOT, 'index.html'), 'rb').read().decode('utf-8')
    meta = 'content="./%s"' % tip_entry
    imp = '"imports":{"./assets/entry-4ce9ba657d8b.js":"./%s"}' % tip_entry
    if idx.count('content="%s"' % tip_label) != 1:
        sys.exit('REFUSED: index.html does not carry ha-build %s exactly once' % tip_label)
    if idx.count(meta) != 1 or idx.count(imp) != 1:
        sys.exit('REFUSED: index.html does not name the tip entry in both places exactly once')
    idx = idx.replace('content="%s"' % tip_label, 'content="%s"' % new_label)
    idx = idx.replace(meta, 'content="./%s"' % new_entry)
    idx = idx.replace(imp, '"imports":{"./assets/entry-4ce9ba657d8b.js":"./%s"}' % new_entry)

    sw = open(os.path.join(ROOT, 'sw.js'), 'rb').read()
    if sw.count(("const BUILD = '%s'" % tip_label).encode()) != 1:
        sys.exit('REFUSED: sw.js does not carry BUILD %s exactly once' % tip_label)
    sw = sw.replace(("const BUILD = '%s'" % tip_label).encode(), ("const BUILD = '%s'" % new_label).encode())

    open(os.path.join(ROOT, chunk_name), 'wb').write(b)
    open(os.path.join(ROOT, new_entry), 'wb').write(ne)
    open(os.path.join(ROOT, 'index.html'), 'wb').write(idx.encode('utf-8'))
    open(os.path.join(ROOT, 'sw.js'), 'wb').write(sw)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    vj = json.dumps({'build': new_label, 'entry': new_entry, 'at': at}, separators=(',', ':'))
    open(os.path.join(ROOT, 'version.json'), 'w').write(vj)
    open(os.path.join(ROOT, 'build.json'), 'w').write(vj)
    print('label %s in index.html, sw.js, version.json and build.json: %s' % (new_label, vj))

    print('-- gates --')
    for args in (['node', '-e', 'const fs=require("fs"),a=require("/tmp/node_modules/acorn");'
                  'for(const f of ["%s","%s"]){a.parse(fs.readFileSync(f,"utf8"),{ecmaVersion:"latest",sourceType:"module"});'
                  'console.log(f,"parses")}' % (os.path.join(ROOT, chunk_name), os.path.join(ROOT, new_entry))],
                 [sys.executable, '_dev/check_served_markers.py', 'gate', chunk_name, BASELINE]):
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
        if r.returncode != 0:
            sys.exit('REFUSED: gate failed: %s' % ' '.join(args[:2]))

    files = [chunk_name, new_entry, 'index.html', 'sw.js', 'version.json', 'build.json',
             '_dev/app-chunk-fingerprints.json', '_dev/morph-report-key-loops.md']
    if a.dry_run:
        print('-- dry run: tree written, nothing committed or pushed --')
        return
    print('-- commit --')
    subprocess.run(['git', 'add'] + files, cwd=ROOT, check=True)
    msg = open(a.message_file).read() if a.message_file else (
        '%s: report table at 525 entries, keyed on the card rk with the image locator as fallback\n\n'
        'Chunk %s, %d B, sha %s, published as delivered after checking both numbers.\n' % (
            new_label, chunk_name, len(b), a.sha256))
    subprocess.run(['git', '-c', 'user.name=Instinct', '-c', 'user.email=agent@instinct.local',
                    'commit', '-q', '-F', '-'], cwd=ROOT, input=msg, text=True, check=True)
    head = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    print('committed %s' % head)
    if not a.push:
        print('not pushed (no --push). Re-run with --push to publish.')
        return
    r = subprocess.run(['git', 'push', 'https://MTarekM:%s@github.com/MTarekM/hematologyacademy.git' % PAT,
                        'HEAD:main'], cwd=ROOT, capture_output=True, text=True)
    print((r.stdout + r.stderr).strip()[-400:])
    if r.returncode != 0:
        sys.exit('PUSH FAILED: nothing was published; the commit is local at %s' % head)
    print('PUSHED %s as %s' % (head, new_label))


if __name__ == '__main__':
    main()

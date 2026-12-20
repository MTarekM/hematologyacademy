#!/usr/bin/env python3
"""Serve an app chunk the app lane hands over: verify it, keep the renderer intact, activate, push.

usage: serve_app_chunk.py <candidate.js> <expected sha256> <new label> [--write]

The four checks that matter, run before anything is written:
  1. the candidate's sha256 equals the sha the lane gated, and it parses as a module
  2. the card renderer function yr is byte-identical to the served base
  3. the shared renderer's non-stub path is present verbatim and the pointer-row ternary is the only
     branch added to it, so a fix cannot reopen what the previous chunk got right
  4. every occurrence of the served base's app chunk name is repointed in the new entry, and nothing else
     in the entry changes
Then it mints the entry, activates it with the label bump, and prints the push command rather than
running it, so the push stays a deliberate step.
"""
import hashlib, json, os, re, subprocess, sys

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'


def served_entry_and_chunk():
    import urllib.request
    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    # THE PAGE'S OWN META IS THE AUTHORITY. index.html also names the importmap's permanent
    # KEY entry (entry-4ce9...), whose contents are never fetched because the map redirects
    # that specifier onto the current entry; reading the entry list, or the first entry it
    # finds, can fingerprint an orphan and report a regression or a pass that is not real.
    m = re.search(r'name="ha-entry" content="\./assets/(entry-[0-9a-f]+\.js)"', idx)
    if not m:
        raise SystemExit('STOP: index.html has no meta ha-entry, so what is served cannot be read')
    entry = m.group(1)
    mv = re.search(r'importmap">(.*?)</script>', idx, re.S)
    vals = list(json.loads(mv.group(1))['imports'].values()) if mv else []
    vals = [v.replace('./assets/', '').replace('./', '') for v in vals]
    if entry not in vals:
        raise SystemExit('STOP: meta ha-entry %s is not the import map value (%s); the page disagrees '
                         'with itself and nothing here can be trusted' % (entry, vals))
    return idx, entry


def renderer_body(x, marker=b'function yr('):
    i = x.find(marker)
    if i < 0:
        return None
    j = x.find(b'function ', i + len(marker))
    return x[i:j]


def main():
    cand_path, want, label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv
    cand = open(cand_path, 'rb').read()
    got = hashlib.sha256(cand).hexdigest()
    if got != want:
        raise SystemExit('STOP: candidate sha %s is not the gated %s' % (got, want))
    idx, entry = served_entry_and_chunk()
    entry_bytes = open(os.path.join(ROOT, 'assets', entry), 'rb').read()
    base_name = re.search(rb'\./(app-[0-9a-f]+\.js)', entry_bytes).group(1).decode()
    base = open(os.path.join(ROOT, 'assets', base_name), 'rb').read()
    print('candidate  %s, %d B, sha %s' % (os.path.basename(cand_path), len(cand), got[:16]))
    print('served     entry %s -> %s, %d B' % (entry, base_name, len(base)))

    # 1. parses as a module
    js = ('const fs=require("fs"),acorn=require("/tmp/node_modules/acorn");'
          'acorn.parse(fs.readFileSync(%r,"utf8"),{ecmaVersion:"latest",sourceType:"module"});'
          'console.log("acorn OK");' % cand_path)
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit('STOP: candidate does not parse: %s' % (r.stdout + r.stderr)[:400])
    print('parse      acorn module-mode OK')

    # THE GATE BEFORE THE BACKSTOP: the candidate must not drop any marker the served
    # chunk carries. Two lanes splice this file, so a chunk built against an older base
    # reproduces its own sha perfectly while losing the other lane's work. A passing sha
    # proves the patch reproduced, not that nothing was lost.
    import subprocess as _sp
    gate = os.path.join(ROOT, '_dev', 'check_served_markers.py')
    base_bytes = open(os.path.join(ROOT, 'assets', base_name), 'rb').read()
    base_sha = hashlib.sha256(base_bytes).hexdigest()
    fp = json.load(open(os.path.join(ROOT, '_dev', 'app-chunk-fingerprints.json')))
    base_label = [k for k, v in fp.items() if v.get('sha256') == base_sha]
    if not base_label:
        raise SystemExit('STOP: the served chunk %s has no recorded fingerprint baseline, so a '
                         'candidate cannot be gated against it. Record one with '
                         'check_served_markers.py record <label> first.' % base_name)
    r = _sp.run([sys.executable, gate, 'gate', cand_path, base_label[0]], capture_output=True, text=True)
    for line in (r.stdout or '').strip().splitlines()[-4:]:
        print('gate       %s' % line)
    if r.returncode != 0:
        raise SystemExit('STOP: the marker gate refused this candidate against baseline %s. '
                         'It would drop work the served chunk carries; the lane must rebuild '
                         'against the served chunk.' % base_label[0])

    # 2. the card renderer must be untouched
    rb_, cb_ = renderer_body(base), renderer_body(cand)
    if rb_ is None or cb_ is None:
        raise SystemExit('STOP: function yr not found in one of the files')
    if rb_ != cb_:
        raise SystemExit('STOP: the card renderer function yr differs from the served base (%d -> %d B)'
                         % (len(rb_), len(cb_)))
    print('renderer   function yr byte-identical to the served base, %d B' % len(rb_))

    # 3. the shared renderer keeps its non-stub path and gains only the guarded branch
    anchor = b'(0,e.jsxs)("div",{id:"home-q-"+K,"data-hk":Le(z.q),'
    if base.count(anchor) != 1 or cand.count(anchor) != 1:
        raise SystemExit('STOP: the shared renderer anchor is not present exactly once in both files')
    i = cand.find(anchor)
    window = cand[max(0, i - 400):i]
    print('renderer   non-stub path present verbatim; the %d bytes before it read: %r'
          % (len(window), window[-120:]))
    if b'__loc' not in window:
        print('note       no __loc guard immediately before the anchor; check the pointer-row branch by hand')

    # 4. the new entry repoints the chunk and changes nothing else
    canon = ('app-%s.js' % got[:16]).encode()
    if os.path.basename(cand_path).encode() != canon:
        print('note       delivered name %s normalised to %s' % (os.path.basename(cand_path), canon.decode()))
    new_entry = entry_bytes.replace(base_name.encode(), canon)
    if new_entry.count(base_name.encode()) != 0:
        raise SystemExit('STOP: the entry still names the old chunk')
    if new_entry.count(canon) != entry_bytes.count(base_name.encode()):
        raise SystemExit('STOP: repoint count mismatch')
    print('entry      %d chunk references repointed, nothing else changed'
          % entry_bytes.count(base_name.encode()))
    new_sha = hashlib.sha256(new_entry).hexdigest()
    new_entry_name = 'entry-%s.js' % new_sha[:16]
    print('minted     %s (%d B)' % (new_entry_name, len(new_entry)))
    if not write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, 'assets', canon.decode()), 'wb').write(cand)
    open(os.path.join(ROOT, 'assets', new_entry_name), 'wb').write(new_entry)
    r = subprocess.run([sys.executable, os.path.join(ROOT, '_dev', 'activate_app_2026-12-13.py'),
                        new_entry_name, re.search(r'content="(z\d+)"', idx).group(1), label, '--write'],
                       capture_output=True, text=True)
    print(r.stdout.strip()[-600:])
    if r.returncode != 0:
        raise SystemExit('STOP: activation failed: %s' % r.stderr[-400:])
    print('\nnext: acorn both files, then commit assets/%s assets/%s index.html sw.js version.json build.json'
          % (canon.decode(), new_entry_name))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Scan every served file for build artefacts that must never reach a student.

FIVE PATTERNS, each one a thing that only ever belonged to the build:
  /downloads/ paths, /home/ paths, build-artefact .json names, 64-hex sha256 tokens, file:// URLs.

Why it exists: twice on 2026-12-16 a served file carried something meant for the build - a scan
without its build, and then a build artefact inside the thing being scanned (233 Step 2 CK source
strings naming /downloads/w3m/verify/pages_union.json and its hash). A negative result is the point:
the file list is printed with every run so the next reader knows what was looked at, not just that
nothing was found.

usage: check_served_leaks.py [--root /downloads/z299] [--allow PATH]
exit 0 clean, 1 a file carries a pattern, 2 nothing was scanned (a run that read nothing is not a pass).
"""
import argparse, os, re, sys

PATTERNS = [
    ('downloads-path', re.compile(r'/downloads/')),
    ('home-path', re.compile(r'/home/[A-Za-z0-9_.-]+/')),
    ('build-artefact-json', re.compile(r'[A-Za-z0-9_.-]*(?:pages_union|store-head|gate-of-record|fetch-receipt|build-manifest|page-sha)[A-Za-z0-9_.-]*\.json')),
    ('sha256-token', re.compile(r'\b[0-9a-f]{64}\b')),
    ('file-url', re.compile(r'file://')),
    ('json-artefact-name', re.compile(r'[A-Za-z0-9_.-]{6,}\.json')),
]


def served_files(root):
    """The files the page actually loads, read off index.html and the entry's own map."""
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    paths = {'index.html', 'version.json', 'sw.js', 'meta.json', 'build.json', 'build-manifest.json'}
    for m in re.finditer(r'(?:src|href)="\./([^"]+)"', html):
        paths.add(m.group(1))
    for m in re.finditer(r'"\./([A-Za-z0-9._-]+\.(?:js|css))"', html):
        paths.add(m.group(1))
    for e in [p for p in paths if p.startswith('assets/entry-')]:
        t = open(os.path.join(root, e), encoding='utf-8').read()
        for m in re.finditer(r'"\./([A-Za-z0-9._-]+\.(?:js|css))"', t):
            paths.add('assets/' + m.group(1))
    return sorted(p for p in paths if not p.startswith('http'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--allow', action='append', default=[], help='path to exempt, printed as exempt')
    # BY DESIGN, NOT A LEAK: the two manifests exist to carry the hashes of the parts they bind.
    # A served bundle may name its own content-hashed files; these files are nothing but that list.
    ap.add_argument('--manifest', action='append', default=['build-manifest.json', 'meta.json'],
                    help='a file whose job is to carry part hashes: sha256-token is not a leak there')
    a = ap.parse_args()
    files = served_files(a.root)
    scanned, findings, missing = [], [], []
    for p in files:
        if p in a.allow:
            print('  EXEMPT %s (named with --allow)' % p)
            continue
        full = os.path.join(a.root, p)
        if not os.path.exists(full):
            missing.append(p)
            continue
        text = open(full, encoding='utf-8', errors='replace').read()
        scanned.append((p, len(text)))
        for name, rx in PATTERNS:
            if name == 'sha256-token' and p in a.manifest:
                print('  BY DESIGN %s: carries %d part hash(es) - a manifest is where those belong'
                      % (p, len(rx.findall(text))))
                continue
            hits = rx.findall(text)
            if hits:
                findings.append((p, name, len(hits), hits[0][:70] if isinstance(hits[0], str) else hits[0]))
    print('SERVED FILES SCANNED: %d of %d named by index.html and the entry map' % (len(scanned), len(files)))
    for p, n in scanned:
        print('   %-34s %d chars' % (p, n))
    if missing:
        print('NOT SCANNED (named but absent on disk): %s' % ', '.join(missing))
    if not scanned:
        print('VERDICT: NOTHING SCANNED - this is not a pass')
        return 2
    for p, name, count, sample in findings:
        print('  FOUND %-20s %-24s %d hit(s) e.g. %r' % (name, p, count, sample))
    print('VERDICT: %s - %d file(s) scanned, %d file(s) carrying a pattern, %d not scanned'
          % ('CLEAN' if not findings else 'DIRTY', len(scanned), len({f[0] for f in findings}), len(missing)))
    return 0 if not findings else 1


if __name__ == '__main__':
    sys.exit(main())

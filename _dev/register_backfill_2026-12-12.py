#!/usr/bin/env python3
"""Backfill the publication register for tonight's builds and append the row for every publish.

The register was last written at z300. Every build since lived only in messages, which is exactly
what its own rule forbids: one row per publish, derived from the served bytes. The served bytes of a
superseded build are gone, so each backfilled row is derived from that build's own commit and says
so in `source`, the same way the z296 row does.

usage: register_backfill_2026-12-12.py [--write]
"""
import hashlib, json, os, re, subprocess, sys, datetime

ROOT = '/downloads/z299'
WRITE = '--write' in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()
BUILDS = [('z346', 'b821900'), ('z347', '81e87c3'), ('z348', '684aa6b'), ('z349', '72e2750'),
          ('z351', 'e667855'), ('z352', 'cc0a6ea'), ('z353', '92daca3'), ('z354', 'cf1ca69'),
          ('z355', '21b195d')]
NOTE = {'z351': 'z350 was stamped inside the same push and superseded before it served; no client saw it'}


def blob(commit, path):
    return subprocess.run(['git', '-C', ROOT, 'cat-file', 'blob', '%s:%s' % (commit, path)],
                          capture_output=True, check=True).stdout


def main():
    reg = json.load(open(os.path.join(ROOT, 'publication-register.json'), encoding='utf-8'))
    have = {r['build'] for r in reg['rows']}
    added = []
    for build, commit in BUILDS:
        if build in have:
            print('%-5s already in the register' % build)
            continue
        html = blob(commit, 'index.html').decode('utf-8')
        ver = json.loads(blob(commit, 'version.json').decode('utf-8'))
        entry = re.search(r'ha-entry" content="\./assets/(index-[0-9a-f]+\.js)"', html).group(1)
        refs = re.findall(r'src="\./([A-Za-z0-9._-]+\.js)"', html)
        chunks = []
        for f in refs:
            b = blob(commit, f)
            chunks.append({'file': f, 'sha256': sha(b), 'bytes': len(b)})
        entry_bytes = blob(commit, 'assets/' + entry)
        app = re.search(rb'\./(app-[0-9a-f]+\.js)', entry_bytes).group(1).decode()
        app_bytes = blob(commit, 'assets/' + app)
        items = None
        for c in chunks:
            if c['file'].startswith('step1-'):
                raw = blob(commit, c['file']).decode('utf-8')
                items = len(json.loads(raw[raw.index('['):raw.rindex(']') + 1]))
        row = {'build': build, 'commit': commit, 'at': ver.get('at'), 'source': 'reconstructed-from-commit',
               'entry': 'assets/' + entry, 'version_json': ver,
               'chunks': chunks,
               'assets': [{'file': 'assets/' + entry, 'sha256': sha(entry_bytes), 'bytes': len(entry_bytes)},
                          {'file': 'assets/' + app, 'sha256': sha(app_bytes), 'bytes': len(app_bytes)}],
               'items': items}
        if build in NOTE:
            row['note'] = NOTE[build]
        reg['rows'].append(row)
        added.append(build)
        print('%-5s %s entry %s app %s %d B | step1 items %s | chunks %d'
              % (build, commit, entry, app, len(app_bytes), items, len(chunks)))
    print('rows %d -> %d | added %s' % (len(have), len(reg['rows']), added))
    if not WRITE:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, 'publication-register.json'), 'w', encoding='utf-8').write(
        json.dumps(reg, ensure_ascii=False, indent=1) + '\n')
    print('written publication-register.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())

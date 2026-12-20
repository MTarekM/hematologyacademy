#!/usr/bin/env python3
"""build_chunks_json: publish a plaintext list of the served chunks, so any lane can read a build's counts.

WHY THIS EXISTS, 16 December 2026. No lane outside the deploy lane could answer "how many rows in bank X at
build Y" from the site: version.json gives a build and an entry, and build-manifest.json is the page-store pack
manifest - 976 encrypted parts - not a list of the files the page loads. Every count anyone quoted was from a
capture of unknown vintage.

This writes chunks.json beside index.html: for every script the page names, its path as the page writes it, its
sha256, its byte size, and its row count where it carries rows. It is a few hundred bytes and every value is
known when the build is cut.

REGENERATE IT IN THE PUBLISHING RUN, never carry it over: a chunks.json that describes a previous build is
worse than none, because it answers with confidence and is wrong.

usage: build_chunks_json.py [--root /downloads/z299] [--write]
"""
import argparse
import hashlib
import json
import os
import re

ap = argparse.ArgumentParser()
ap.add_argument('--root', default='/downloads/z299')
ap.add_argument('--write', action='store_true')
a = ap.parse_args()
ROOT = a.root

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
version = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def rows_in(path):
    """Row count for a data chunk, or None. Two shapes are served: window.__UGDATA=[...] and window.__S2DATA=[...]."""
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    for marker in ('window.__UGDATA=', 'window.__S2DATA=', 'window.__S2DATA ='):
        i = text.find(marker)
        if i >= 0:
            start = text.index('[', i)
            depth = 0
            ins = False
            esc = False
            for k in range(start, len(text)):
                c = text[k]
                if ins:
                    if esc:
                        esc = False
                    elif c == '\\':
                        esc = True
                    elif c == '"':
                        ins = False
                else:
                    if c == '"':
                        ins = True
                    elif c == '[':
                        depth += 1
                    elif c == ']':
                        depth -= 1
                        if depth == 0:
                            try:
                                return len(json.loads(text[start:k + 1]))
                            except Exception:
                                return None
    return None


# every script the page names, as the page writes it
refs = []
for m in re.finditer(r'src="([^"]+\.js)"', html):
    refs.append(m.group(1))
for m in re.finditer(r'ha-entry" content="\./([^"]+)"', html):
    refs.append('./' + m.group(1))
seen = set()
files = []
for ref in refs:
    rel = ref[2:] if ref.startswith('./') else ref
    if rel in seen:
        continue
    seen.add(rel)
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        files.append({'path': ref, 'missing': True})
        continue
    entry = {'path': ref, 'name': os.path.basename(rel), 'bytes': os.path.getsize(p), 'sha256': sha(p)}
    n = rows_in(p)
    if n is not None:
        entry['rows'] = n
    files.append(entry)

out = {'build': version.get('build'), 'generated_by': 'dev/build_chunks_json.py',
       'what': 'the files the page loads, with their bytes and hashes; rows where the file carries rows',
       'entry': version.get('entry'), 'files': files}
text = json.dumps(out, indent=1, sort_keys=True) + '\n'
for f in files:
    print('  %-34s %8s %s%s' % (f['name'], f.get('bytes'), (f.get('sha256') or '')[:16],
                                ' rows %d' % f['rows'] if 'rows' in f else ''))
print('build %s, %d file(s)' % (out['build'], len(files)))
if a.write:
    open(os.path.join(ROOT, 'chunks.json'), 'w').write(text)
    print('wrote chunks.json, %d bytes' % len(text.encode()))
else:
    print('dry run: nothing written (%d bytes would be written)' % len(text.encode()))

import os, re

ROOT = '/downloads/z299'
os.chdir(ROOT)
text = open('/downloads/deletion-list-2026-12-14.md').read()
deleted = set(m.group(1) for m in re.finditer(r'\| `([^`]+)` \|', text))

live = ['assets/app-3807fbcad03bedbb.js', 'assets/entry-da844373baa1fee0.js',
        'step1-8edc3281.js', 'step1-subtopics-8ad99f21.js', 's2data-66cd424b.js',
        'registry-051014f4.js', 'index.html', 'sw.js', 'meta.json', 'build.json', 'version.json',
        'preview/index.html', 'preview/meta.json', 'preview/step1-a2223c59.js',
        'preview/s2data-ef61d98c.js']
bad = [f for f in live if f in deleted]
print('live files that appear in the deletion list:', bad or 'none')

# every part named by the served meta.json must survive
import json
meta = open('meta.json').read()
parts = set(re.findall(r'[0-9a-f]{16}\.bin', meta))
pmeta = set(re.findall(r'[0-9a-f]{16}\.bin', open('preview/meta.json').read()))
gone = [p for p in (parts | pmeta) if p in deleted]
print('parts named by meta.json or preview/meta.json that appear in the list:', gone or 'none')

# and the reverse: how many deleted files exist on disk right now (they all should)
print('deleted rows:', len(deleted), '| present on disk:', sum(1 for f in deleted if os.path.exists(f)))

#!/usr/bin/env python3
"""Report the difference between the served form and the fields each bank's own tab reads.

The app's field map is the specification, so this is derived from the consumer rather than from a
hand-maintained allowlist. Two lists per bank, and the second one is the dangerous one because the map
substitutes a default silently when a field it reads is absent:

  EXTRA    fields the served row carries that the bank's map never reads
  MISSING  fields the map reads that the served row does not carry (or carries empty on every row)

The specs below are quoted from the served app chunk (assets/app-5848373f.js):

  chunk map   (window.__UGDATA||[]).forEach(o=>{t.push({id,ak,q:{n,topic,stem,ask,options,answer,
              rationale:o.explanation,distractors,source,origin:"original",tag},faS,faL,faC,faH,faK,
              sec:"ug",grp,ch,morph:!1,extra:null})})    -> 19 source fields, used by Step 1
  pack map    O=(ee,fe,_)=>{...q:{n:id,topic,stem,ask,options,answer,rationale:explanation,distractors,
              source,origin,tag:ee.tag||ee.style},...}   -> 12 source fields, used by Step 3 and both
              MRCP parts; the Step 3 tab filters on `step` and the MRCP tab reads `part`, `style` and
              `system` before the map sees the row, so those are tab-level reads and are listed apart.

Defaults to a report: it prints and exits 0. --strict exits 1 when any bank's served form differs, which
is what the build should call once the shape has actually changed. It reads the served chunks and the
packs decrypted from the served meta.json, so it never describes a working file.
"""
import argparse, base64, gzip, json, urllib.request

BASE = 'https://mtarekm.github.io/hematologyacademy/'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'

CHUNK_MAP = ['id', 'ak', 'n', 'topic', 'stem', 'ask', 'options', 'answer', 'explanation', 'distractors',
             'source', 'tag', 'faS', 'faL', 'faC', 'faH', 'faK', 'grp', 'ch']
PACK_MAP = ['id', 'topic', 'stem', 'ask', 'options', 'answer', 'explanation', 'distractors', 'source',
            'origin', 'tag', 'style']
TAB_READS = {'Step 1': [], 'Step 3': ['step'], 'MRCP Part 1': ['part', 'style', 'system'],
             'MRCP Part 2': ['part', 'style', 'system']}


def fetch(path):
    with urllib.request.urlopen(BASE + path, timeout=180) as r:
        return r.read()


def rows_of_js(b, var):
    t = b.decode('utf-8')
    i = t.index(var)
    return json.loads(t[t.index('[', i): t.rindex(']') + 1])


def pack(fam, meta, key):
    p = [f for f in meta['files'] if f.get('k') == fam][0]
    d = json.loads(gzip.decompress(
        __import__('cryptography.hazmat.primitives.ciphers.aead', fromlist=['AESGCM'])
        .AESGCM(key).decrypt(base64.b64decode(p['iv']), fetch(p['n']), None)))
    return d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]


ap = argparse.ArgumentParser()
ap.add_argument('--strict', action='store_true')
a = ap.parse_args()

ver = json.loads(fetch('version.json'))
idx = fetch('index.html').decode('utf-8', 'replace')
import re
s1_name = sorted(set(re.findall(r'(step1-[0-9a-f]{16}\.js)', idx)))[0]
s2_name = sorted(set(re.findall(r'(s2data-[0-9a-f]{16}\.js)', idx)))[0]
s1 = rows_of_js(fetch(s1_name), 'window.__UGDATA')
s2 = rows_of_js(fetch(s2_name), 'window.__S2DATA')
meta = json.loads(fetch('meta.json'))
key = base64.b64decode(open(KEYFILE).read().strip())
ug = pack('c:ug-items', meta, key)
mr = pack('c:mrcp-items', meta, key)

BANKS = [('Step 1', s1, CHUNK_MAP), ('Step 2 CK', s2, CHUNK_MAP),
         ('Step 3', [r for r in ug if str(r.get('step')) == '3'], PACK_MAP),
         ('MRCP Part 1', [r for r in mr if str(r.get('part')) == '1'], PACK_MAP),
         ('MRCP Part 2', [r for r in mr if str(r.get('part')) == '2'], PACK_MAP)]

print('served build %s; chunk %s, chunk %s' % (ver.get('build'), s1_name, s2_name))
bad = 0
for name, rows, spec in BANKS:
    counts = {}
    for r in rows:
        for k in r:
            counts[k] = counts.get(k, 0) + 1
    n = len(rows)
    extra = sorted(set(counts) - set(spec))
    missing = [k for k in spec if counts.get(k, 0) == 0]
    partial = [(k, counts[k]) for k in spec if 0 < counts.get(k, 0) < n]
    empty = [k for k in spec if counts.get(k, 0) == n
             and all(r.get(k) in (None, '', [], 0) for r in rows)]
    print('\n== %s: %d rows, map %d fields, served %d distinct' % (name, n, len(spec), len(counts)))
    print('   EXTRA   %d: %s' % (len(extra), ', '.join('%s(%d)' % (k, counts[k]) for k in extra) or 'none'))
    print('   MISSING %d: %s' % (len(missing), ', '.join(missing) or 'none'))
    if partial:
        print('   PARTIAL %d: %s' % (len(partial), ', '.join('%s(%d)' % (k, c) for k, c in partial)))
    if empty:
        print('   EMPTY   %d: %s' % (len(empty), ', '.join(empty)))
    tab = TAB_READS.get(name, [])
    if tab:
        absent = [k for k in tab if counts.get(k, 0) == 0]
        print('   TAB READS %s%s' % (tab, '  ABSENT: %s' % absent if absent else '  all present'))
    if extra or missing or empty:
        bad += 1

print('\nserved_form: %d of %d banks differ from the fields their map reads' % (bad, len(BANKS)))
raise SystemExit(1 if (a.strict and bad) else 0)

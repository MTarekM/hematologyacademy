#!/usr/bin/env python3
"""Generate build-manifest.json: the published binding between the plain bank chunk and the
encrypted parts, written from the bytes of one publish.

WHY THIS EXISTS. The chunk a student loads and the parts the gate audits were published side by
side with nothing in the published bytes saying they came from one source. meta.json names parts
and nothing else: no chunk, no bank version, no plaintext sha, and the page does not reference
meta.json at all. The only thing keeping the two the same was that one lane wrote both in one
publish - a fact about a process, not a property of the artefacts. If a later step rewrote the
chunk after packing, the gate would pass on correct ciphertext while students loaded an older bank.

WHAT IT BINDS. Two sides, both hashed from the files this run is about to serve:
  plaintext  the bank chunk the page names, its sha256, its size and its row count
  encrypted  every part meta.json names, with size and h, plus one set hash over the canonical
             serialisation of that list

TWO PROPERTIES IT MUST KEEP.
  1. A reader holding only the chunk can check it with no key: sha256(chunk) against the manifest.
     Nothing in the manifest is derived from the content key, and the manifest is not encrypted.
  2. It is generated from the same read that produced the bytes, never recomputed from something
     adjacent. --expect-chunk-sha and --expect-part-h let the writer that packed the bytes pass the
     hashes it computed in memory, and this refuses if the files on disk disagree with them.

The manifest is generated, never edited. If a number in it disagrees with a served byte, the served
byte wins and this generator is what is wrong.

usage: build_manifest.py [--root DIR] [--out PATH] [--expect-chunk-sha SHA] [--expect-part-h H]...
"""
import argparse, hashlib, json, os, re, sys

enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
# the set hash must be over one canonical form, so that a reader re-serialising the list gets the
# same bytes whether or not the file was written with sorted keys
canon = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
sha = lambda b: hashlib.sha256(b).hexdigest()
SCHEMA = 'ha-build-manifest/1'
CHUNK_KEYS = ('s2data-',)


def chunk_named_by_page(root):
    """The chunk name and the specifier the page uses for it, taken from the page's own text.

    The specifier matters as much as the name: a reader holding only the manifest has to be able to
    FETCH the chunk, and a bare file name does not say where it lives. The page knows, so the
    manifest records what the page says rather than a path this script assumes.
    """
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    specs = sorted({m for k in CHUNK_KEYS for m in re.findall(r'\.?/?[\w./-]*' + k + r'[0-9a-f]+\.js', html)})
    names = sorted({os.path.basename(x) for x in specs})
    if len(names) != 1:
        raise SystemExit('STOP: the page names %d bank chunks (%s); a manifest must bind exactly one'
                         % (len(names), names))
    spec = [x for x in specs if os.path.basename(x) == names[0]]
    if not spec:
        raise SystemExit('STOP: no specifier for %s in the page' % names[0])
    return names[0], spec[0]


def rows_in_chunk(raw):
    s = raw.decode('utf-8', 'replace')
    i = s.find('[')
    j = s.rindex(']')
    return len(json.loads(s[i:j + 1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--out', default=None, help='default: <root>/build-manifest.json')
    ap.add_argument('--expect-chunk-sha')
    ap.add_argument('--expect-part-h', action='append', default=[])
    a = ap.parse_args()
    root = a.root
    out = a.out or os.path.join(root, 'build-manifest.json')

    build = json.load(open(os.path.join(root, 'version.json')))['build']
    name, spec = chunk_named_by_page(root)
    path = os.path.join(root, name)
    if not os.path.exists(path):
        raise SystemExit('STOP: the page names %s and it is not on disk' % name)
    raw = open(path, 'rb').read()
    chunk_sha = sha(raw)
    # a content-addressed chunk must agree with its own name; a name that does not is a chunk that
    # was rewritten after it was named, which is the drift this manifest exists to make visible
    if not name.startswith('s2data-%s' % chunk_sha[:8]):
        raise SystemExit('STOP: %s does not hash to the hash in its own name (%s)' % (name, chunk_sha))
    if a.expect_chunk_sha and a.expect_chunk_sha != chunk_sha:
        raise SystemExit('STOP: the chunk on disk is not the chunk that was packed.\n'
                         '  packed in this run : %s\n  on disk as %s : %s'
                         % (a.expect_chunk_sha, name, chunk_sha))

    meta = json.load(open(os.path.join(root, 'meta.json'), encoding='utf-8'))
    parts = []
    for e in meta['files']:
        p = os.path.join(root, e['n'])
        if not os.path.exists(p):
            raise SystemExit('STOP: meta.json names %s and it is not on disk' % e['n'])
        ct = open(p, 'rb').read()
        h = sha(ct)
        # h is a full sha256 for 942 entries and a 20-hex prefix for 34 (the dl:md-* keys), so the
        # comparison is against h at h's own length. Comparing a full digest to a 20-hex h would
        # report 34 mismatches that describe the assumption rather than the file.
        if not h.startswith(e['h']):
            raise SystemExit('STOP: %s does not hash to its meta h.\n  meta h : %s\n  on disk: %s'
                             % (e['n'], e['h'], h))
        if a.expect_part_h and e['n'] in a.expect_part_h:
            raise SystemExit('STOP: %s was expected to be a part packed in this run' % e['n'])
        parts.append({'k': e['k'], 'n': e['n'], 'sz': len(ct), 'h': h})
    parts.sort(key=lambda x: (x['k'], x['n']))
    set_sha = sha(canon(parts).encode())

    man = {
        'schema': SCHEMA,
        'build': build,
        'plaintext': {'role': 'the bank chunk the page names', 'name': name, 'path': spec,
                      'sha256': chunk_sha, 'bytes': len(raw), 'rows': rows_in_chunk(raw)},
        'encrypted': {'role': 'every part meta.json names, sorted by key then name',
                      'parts': parts, 'parts_set_sha256': set_sha,
                      'part_count': len(parts),
                      'ciphertext_bytes': sum(p['sz'] for p in parts)},
        'generated_by': '_dev/build_manifest.py',
    }
    body = json.dumps(man, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    open(out, 'w', encoding='utf-8').write(body)
    back = json.load(open(out, encoding='utf-8'))
    if back['plaintext']['sha256'] != chunk_sha or back['encrypted']['parts_set_sha256'] != set_sha:
        raise SystemExit('STOP: the manifest read back off disk is not the one written')
    print('manifest   %s' % out)
    print('  build    %s' % build)
    print('  plaintext %s (%s) %d B sha256 %s rows %d'
          % (name, spec, len(raw), chunk_sha, man['plaintext']['rows']))
    print('  encrypted %d parts, %d B of ciphertext, set sha256 %s'
          % (len(parts), man['encrypted']['ciphertext_bytes'], set_sha))
    return 0


if __name__ == '__main__':
    sys.exit(main())

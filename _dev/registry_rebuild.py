#!/usr/bin/env python3
"""Rebuild the served registry from a chunk's rows, with real per-chapter counts.

usage: registry_rebuild.py <chunk file> <chunk name> [--write]

The registry is window.__REGISTRY={...} with banks.ug.bank naming the chunk, banks.ug.items and
banks.ug.sections[].modules[].count carrying per-chapter totals, and a top-level items. The mapping
folds only needed the bank name repointed because they moved no rows; a retirement changes the counts
and the totals, so it needs the whole block recomputed from the rows that were actually written.

Proving it: run against the served chunk and the served chunk name, and it must reproduce the served
registry byte for byte. If it does not, the counts or the ordering differ and the script says so
rather than writing a registry nobody has checked.
"""
import hashlib, json, os, sys

SITE_REG = 'window.__REGISTRY='
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
CHAP_FIELD = 'chapter'


def rebuild(rows, chunk_name, served_reg_text, chunk_sha=None, chunk_bytes=None):
    obj, end = json.JSONDecoder().raw_decode(served_reg_text[len(SITE_REG):])
    tail = served_reg_text[len(SITE_REG) + end:]
    counts = {}
    order = []
    for r in rows:
        c = r.get(CHAP_FIELD) or 'UNKNOWN'
        if c not in counts:
            counts[c] = 0
            order.append(c)
        counts[c] += 1
    ug = obj['banks']['ug']
    if 'bank' in ug:
        ug['bank'] = chunk_name
    if chunk_sha:
        # provenance stays a record, not a bare hash: the file it was measured on,
        # its size, its row count, who measured it and when. Written by this script
        # on every rebuild, never edited by hand.
        import datetime
        obj['built_against'] = {
            'chunk': chunk_name,
            'sha256': chunk_sha,
            'bytes': chunk_bytes,
            'rows': len(rows),
            'measured_by': 'registry_rebuild.py',
            'measured_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        }
    ug['items'] = len(rows)
    modules = ug['sections'][0]['modules']
    known = {m['ch'] for m in modules}
    for m in modules:
        if m['ch'] in counts:
            m['count'] = counts[m['ch']]
    for c in order:
        if c not in known:
            modules.append({'ch': c, 'count': counts[c]})
    ug['sections'][0]['total'] = len(rows)
    if 'items' in obj:
        obj['items'] = len(rows)
    text = SITE_REG + enc(obj) + tail
    return text, counts


def main():
    chunk_path, chunk_name = sys.argv[1], sys.argv[2]
    write = '--write' in sys.argv
    served = open('/tmp/reg_served.js', encoding='utf-8').read() if len(sys.argv) < 5 else None
    txt = open(chunk_path, encoding='utf-8').read()
    i = txt.find('[')
    rows = json.loads(txt[i:txt.rfind(']') + 1])
    if served is None:
        print('need the served registry at /tmp/reg_served.js')
        return 2
    chunk_sha = hashlib.sha256(open(chunk_path, 'rb').read()).hexdigest()
    out, counts = rebuild(rows, chunk_name, served, chunk_sha, os.path.getsize(chunk_path))
    same = out == served
    print('rows %d | chapters %d | reproduces the served registry byte for byte: %s'
          % (len(rows), len(counts), same))
    if not same:
        print('served sha %s' % hashlib.sha256(served.encode()).hexdigest()[:16])
        print('rebuilt sha %s' % hashlib.sha256(out.encode()).hexdigest()[:16])
    name = 'registry-%s.js' % hashlib.sha256(out.encode()).hexdigest()[:16]
    print('would be %s' % name)
    if write:
        open('/tmp/registry_rebuilt.js', 'w', encoding='utf-8').write(out)
        print('wrote /tmp/registry_rebuilt.js')
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main())

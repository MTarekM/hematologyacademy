#!/usr/bin/env python3
"""Build abstract-corpus batch files from the served store.

Row shape the ingest takes: conf, year, abstract_id, title, body, url.

The store holds, per meeting, a metadata bank (c:<key>, an array of records with id, t, u ...)
and a bodies bank (c:<key>-ab, an object keyed by abstract id whose values are body strings).
A row is built only for an id that has a body, because the ingest needs one.

    python3 _dev/build_abstract_batches_2026-12-17.py --meeting ash-2026 --conf ash --rows 200
    python3 _dev/build_abstract_batches_2026-12-17.py --meeting eha-2026 --conf eha --rows 200
    python3 _dev/build_abstract_batches_2026-12-17.py --meeting ash-2026 --conf ash --url-from none

Writes /downloads/abstracts-<conf>-<year>-part-NN.json and prints each file's rows, bytes and sha256.
Nothing is posted anywhere: the files are handed to the lane that holds the ingest token.
"""
import argparse
import base64
import collections
import gzip
import hashlib
import json
import os
import re

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


def load(family):
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
    parts = [f for f in meta['files'] if f['k'] == family]
    if not parts:
        raise SystemExit('no such family in the store: %s' % family)
    buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(os.path.join(ROOT, p['n']), 'rb').read(), None) for p in parts)
    return json.loads(gzip.decompress(buf))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--meeting', required=True, help='registry key, e.g. ash-2026')
    ap.add_argument('--conf', required=True, help='value written in the conf field')
    ap.add_argument('--rows', type=int, default=200)
    ap.add_argument('--url-from', choices=['u', 'none'], default='u')
    ap.add_argument('--outdir', default='/downloads')
    ap.add_argument('--manifest', default='', help='JSON manifest to append this meeting\'s record to')
    args = ap.parse_args()

    index = {e['key']: e for e in load('c:index')}
    if args.meeting not in index:
        raise SystemExit('meeting not in c:index: %s (have %s)' % (args.meeting, sorted(index)))
    year = index[args.meeting].get('year')
    meta_rows = load('c:' + args.meeting)
    bodies = load('c:' + args.meeting + '-ab')
    by_id = {str(r.get('id')): r for r in meta_rows}

    missing_meta = [k for k in bodies if k not in by_id]
    if missing_meta:
        raise SystemExit('REFUSED: %d body keys have no metadata row, e.g. %s' % (len(missing_meta), missing_meta[:5]))

    def aid_of(raw):
        # the meeting prefix and any spaces stripped; a no-op on today's ids, kept so it holds tomorrow
        v = str(raw or '').replace(args.meeting, '')
        return re.sub(r'\s+', '', v)

    ids = [str(r.get('id')) for r in meta_rows if str(r.get('id')) in bodies]
    rows = []
    for i in ids:
        m = by_id[i]
        rows.append({
            'conf': args.conf,
            'year': year,
            'abstract_id': aid_of(i),
            'title': str(m.get('t') or ''),
            'body': bodies[i],
            'url': (str(m.get('u') or '') if args.url_from == 'u' else ''),
        })

    no_title = sum(1 for r in rows if not r['title'])
    no_url = sum(1 for r in rows if not r['url'])
    print('meeting %s year %s | metadata rows %d | bodies %d | rows built %d | no title %d | no url %d'
          % (args.meeting, year, len(meta_rows), len(bodies), len(rows), no_title, no_url))
    print('rows left out because they carry no body: %d' % (len(meta_rows) - len(rows)))

    os.makedirs(args.outdir, exist_ok=True)
    written = []
    for n, start in enumerate(range(0, len(rows), args.rows), start=1):
        chunk = rows[start:start + args.rows]
        path = os.path.join(args.outdir, 'abstracts-%s-part-%02d.json' % (args.conf, n))
        blob = json.dumps(chunk, ensure_ascii=False).encode('utf-8')
        open(path, 'wb').write(blob)
        written.append((path, len(chunk), len(blob), hashlib.sha256(blob).hexdigest()))
    total = 0
    for path, n, size, sha in written:
        total += size
        print('%-64s rows %3d bytes %8d sha256 %s' % (os.path.basename(path), n, size, sha))
    print('files %d | rows %d | bytes %d' % (len(written), sum(w[1] for w in written), total))

    if args.manifest:
        man = {}
        if os.path.exists(args.manifest):
            try:
                man = json.load(open(args.manifest))
            except Exception:
                man = {}
        man[args.meeting] = {
            'conf': args.conf,
            'year': year,
            'registry_rows': len(meta_rows),
            'bodies': len(bodies),
            'rows_built': len(rows),
            'excluded_no_body': len(meta_rows) - len(rows),
            'rows_without_title': no_title,
            'rows_without_url': no_url,
            'rows_per_file': args.rows,
            'files': [{'name': os.path.basename(w[0]), 'rows': w[1], 'bytes': w[2], 'sha256': w[3]} for w in written],
            'total_bytes': total,
            'built_from': 'meta.json parts in this worktree, content key hap-academy-content-key-v2',
        }
        json.dump(man, open(args.manifest, 'w'), indent=1, sort_keys=True)
        print('manifest written: %s' % args.manifest)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Replace the placeholder ask on 33 served items, in the d and s packs, and nothing else.

WHY THE PACKS ARE REBUILT RATHER THAN PATCHED IN PLACE: d and s are segmented containers - each file is
one AES-GCM segment of one gzip stream, and the stream only parses when the segments are concatenated in
meta order. There is no byte offset to patch; the gzip stream has to be regenerated and re-chunked. The
segment boundaries are kept exactly as they are (1,848,945 for d, 4,194,304 for s) so the loader sees the
same shape it has always seen, and only the tail segment changes size.

WHAT IT REFUSES: a payload whose sha is not the one named, a row whose container/array/index does not
resolve, a row whose id or item_n disagrees with the served row, a row whose ask is not the placeholder,
and any change outside the ask field on any row.

usage: fold_placeholder_asks_33_2026-12-18.py --payload F --expect-sha SHA [--write]
"""
import argparse, base64, gzip, hashlib, json, os, sys

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
PLACEHOLDER = 'What does the chapter state?'
SEG = {'d': 1848945, 's': 4194304}


def enc(b):
    return json.dumps(b, separators=(',', ':'), ensure_ascii=False).encode()


def load_pack(meta, k):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    rows = [f for f in meta['files'] if f.get('k') == k]
    segs = []
    for f in rows:
        ct = open(os.path.join(ROOT, f['n']), 'rb').read()
        if len(ct) != f['sz']:
            raise SystemExit('STOP: %s is %d B on disk, meta says %d' % (f['n'], len(ct), f['sz']))
        segs.append(AESGCM(KEY).decrypt(base64.b64decode(f['iv']), ct, None))
    txt = gzip.decompress(b''.join(segs))
    return rows, segs, json.loads(txt), txt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--expect-sha', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    raw = open(a.payload, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != a.expect_sha:
        raise SystemExit('STOP: the payload is %s, not the %s named' % (got[:16], a.expect_sha[:16]))
    P = json.loads(raw)
    rows = P['rows']
    print('payload    %s  %d B  sha %s  %d rows over %d keys'
          % (os.path.basename(a.payload), len(raw), got[:16], len(rows), P.get('key_count')))
    if P.get('field_changed') not in (None, 'ask'):
        raise SystemExit('STOP: the payload says it changes %r' % P.get('field_changed'))

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    packs = {}
    for k in ('d', 's'):
        mrows, segs, obj, txt = load_pack(meta, k)
        if enc(obj) != txt:
            raise SystemExit('STOP: pack %s does not round-trip through json.dumps with separators (, :)' % k)
        packs[k] = {'meta': mrows, 'obj': obj, 'before': txt}
        print('pack %s     %d segments %r, plain %d B, round-trips exactly'
              % (k, len(segs), [len(s) for s in segs], len(txt)))

    applied = []
    for r in rows:
        k = r['pack']
        obj = packs[k]['obj']
        if r['container_key'] not in obj:
            raise SystemExit('STOP: %s has no container %s' % (k, r['container_key']))
        arr_name = r['array'].split('[')[0]
        arr = obj[r['container_key']].get(arr_name)
        if not isinstance(arr, list):
            raise SystemExit('STOP: %s/%s has no array %s' % (k, r['container_key'], arr_name))
        i = r['array_index']
        if not (0 <= i < len(arr)):
            raise SystemExit('STOP: %s/%s[%d] is out of range (%d rows)' % (k, arr_name, i, len(arr)))
        row = arr[i]
        # the six id-null rows are keyed on array and index; the id is checked only where it exists
        if r.get('id') and row.get('id') != r['id']:
            raise SystemExit('STOP: %s/%s[%d] holds id %r, payload says %r' % (k, arr_name, i, row.get('id'), r['id']))
        if str(row.get('n')) != str(r['item_n']):
            raise SystemExit('STOP: %s/%s[%d] is n=%r, payload says n=%r' % (k, arr_name, i, row.get('n'), r['item_n']))
        if (row.get('ask') or '').strip() != PLACEHOLDER:
            raise SystemExit('STOP: %s/%s[%d] does not carry the placeholder: %r' % (k, arr_name, i, row.get('ask')))
        if not r['ask'] or 'chapter state' in r['ask'].lower():
            raise SystemExit('STOP: %s/%s[%d] new ask is empty or still a placeholder' % (k, arr_name, i))
        before = json.dumps(row, sort_keys=True)
        arr[i] = dict(row)
        arr[i]['ask'] = r['ask']
        after = json.dumps(arr[i], sort_keys=True)
        b, af = json.loads(before), json.loads(after)
        b.pop('ask'); af.pop('ask')
        if b != af:
            raise SystemExit('STOP: %s/%s[%d] changed a field other than ask' % (k, arr_name, i))
        applied.append((k, r['container_key'], arr_name, i, row.get('id'), r['ask']))
    print('applied    %d rows, only the ask field moved on every one' % len(applied))

    out = {}
    for k in ('d', 's'):
        obj = packs[k]['obj']
        txt = enc(obj)
        gz = gzip.compress(txt, 9)
        size = SEG[k]
        segs = [gz[i:i + size] for i in range(0, len(gz), size)]
        out[k] = segs
        print('rebuild %s  plain %d B -> %d B, gzip %d B in %d segments %r'
              % (k, len(packs[k]['before']), len(txt), len(gz), len(segs), [len(s) for s in segs]))
        old = packs[k]['meta']
        if len(segs) != len(old):
            print('           NOTE: segment count %d -> %d (the loader concatenates in meta order)' % (len(old), len(segs)))

    if not a.write:
        print('\ndry run: nothing written')
        return

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    for k in ('d', 's'):
        old = packs[k]['meta']
        for idx, seg in enumerate(out[k]):
            iv = os.urandom(12)
            ct = AESGCM(KEY).encrypt(iv, seg, None)
            name = '%s.bin' % hashlib.sha256(ct).hexdigest()[:16]
            open(os.path.join(ROOT, name), 'wb').write(ct)
            if idx < len(old):
                old[idx]['n'] = name
                old[idx]['iv'] = base64.b64encode(iv).decode()
                old[idx]['sz'] = len(ct)
                old[idx]['h'] = hashlib.sha256(ct).hexdigest()
            else:
                meta['files'].append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': k,
                                      'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
        for extra in old[len(out[k]):]:
            print('           dropping surplus segment row %s' % extra['n'])
            meta['files'].remove(extra)
    json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    new segments for d and s, meta.json updated')
    json.dump([list(x) for x in applied], open('/tmp/asks_applied.json', 'w'), indent=1)


if __name__ == '__main__':
    main()

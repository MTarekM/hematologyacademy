#!/usr/bin/env python3
"""Fold one citation-repair patch into the served MRCP bank (c:mrcp-items).

usage: fold_mrcp_cite_2026-12-13.py <payload> <payload_sha256> <label> [--write]

Rows are {id, class, field, before, after}. Held rows are never folded and are checked to be absent
from rows. The guards are checked against the SERVED bank, not against the payload's snapshot, because
the snapshot was read at 2026-12-12T14:52:06Z and the bank may have moved since.

Gates: payload sha; the served bank hashes to its meta row; every landing row's id exists and its
current field equals the before text; no held id appears among the landing rows; after the fold
exactly the landing rows differ, in that one field only.
"""
import base64, datetime, gzip, hashlib, json, os, re, sys, urllib.request

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main():
    payload_path, payload_sha, label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv
    raw = open(payload_path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != payload_sha:
        raise SystemExit('STOP: payload sha %s is not the pinned %s' % (got, payload_sha))
    p = json.loads(raw)
    rows, held = p['rows'], p.get('held', [])
    print('payload    %s sha %s | %d landing, %d held' % (os.path.basename(payload_path), got[:16], len(rows), len(held)))
    held_ids = {h['id'] for h in held}
    clash = held_ids & {r['id'] for r in rows}
    if clash:
        raise SystemExit('STOP: held ids also land: %r' % sorted(clash))
    print('held       %s - never folded, and none of them appears in rows' % ', '.join(sorted(held_ids)))

    key = base64.b64decode(open(KEYPATH).read().strip())
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
    srow = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
    old_bin = srow['n']
    blob = urllib.request.urlopen(SITE + srow['n']).read()
    if hashlib.sha256(blob).hexdigest() != srow['h']:
        raise SystemExit('STOP: the served MRCP blob does not hash to its meta row')
    bank = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(srow['iv']), blob, None)))
    print('bank       c:mrcp-items %s, %d rows, %d B' % (srow['n'], len(bank), srow['sz']))

    by = {r['id']: r for r in bank}

    # An id already landed by an earlier patch is not a guard failure and not a second write: it is
    # the same repair arriving twice. Accept it only when the served value already equals its after
    # text, and drop it from the landing set with that proof printed.
    landed_ids = {a.split('=', 1)[1] for a in sys.argv if a.startswith('--already-landed=')}
    already = [r for r in rows if r['id'] in landed_ids]
    if already:
        rows = [r for r in rows if r['id'] not in {q['id'] for q in already}]
        for q in already:
            cur = by.get(q['id'])
            if cur is None or cur.get(q['field']) != q['after']:
                raise SystemExit('STOP: %s is claimed already landed but the served bank does not carry its after text' % q['id'])
        print('landed     %s already carries this exact after text in the served bank; dropped from the landing set'
              % ', '.join(q['id'] for q in already))
    bad = []
    for r in rows:
        cur = by.get(r['id'])
        if cur is None:
            bad.append((r['id'], 'not in the served bank'))
        elif cur.get(r['field']) != r['before']:
            bad.append((r['id'], '%s is %r, before says %r' % (r['field'], str(cur.get(r['field']))[:80], str(r['before'])[:80])))
    if bad:
        raise SystemExit('STOP: %d guard failure(s): %r' % (len(bad), bad[:5]))
    print('guards     %d of %d landing rows: before matches the served bank' % (len(rows), len(rows)))

    before_snap = {r['id']: json.dumps(r, ensure_ascii=False, sort_keys=True) for r in bank}
    for r in rows:
        by[r['id']][r['field']] = r['after']
    diff = []
    for r in bank:
        old = json.loads(before_snap[r['id']])
        fields = sorted({k for k in set(r) | set(old)
                         if json.dumps(r.get(k), ensure_ascii=False, sort_keys=True) != json.dumps(old.get(k), ensure_ascii=False, sort_keys=True)})
        if fields:
            diff.append((r['id'], fields))
    if len(diff) != len(rows) or {i for i, _ in diff} != {r['id'] for r in rows}:
        raise SystemExit('STOP: containment is not the landing set: %r' % diff[:5])
    fields = sorted({f for _, fs in diff for f in fs})
    if fields != ['source']:
        raise SystemExit('STOP: fields other than source moved: %r' % fields)
    print('contained  %d rows differ, field source only: %s' % (len(diff), ', '.join(sorted(i for i, _ in diff))))

    new_raw = enc(bank).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(new_raw, mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('store out  %s -> %s (%d -> %d B)' % (old_bin, name, len(blob), len(ct)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, name), 'wb').write(ct)
    srow['n'], srow['iv'], srow['sz'], srow['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        idx.replace('content="%s"' % old_label, 'content="%s"' % label))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    if name not in b['emitted']:
        b['emitted'].append(name)
    b['sha256'][name] = h
    if old_bin not in b['retainedModules']:
        b['retainedModules'].append(old_bin)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json' % name)
    return 0


if __name__ == '__main__':
    sys.exit(main())

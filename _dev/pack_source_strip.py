#!/usr/bin/env python3
"""z461: strip the build artefact out of the source line in the pack a student reads.

241 Step 2 CK rows in c:ug-items print "provenance: /downloads/w3m/verify/pages_union.json sha256 428c8668..."
in the citation a student sees. This applies the lane's 241-row payload to the decrypted pack, checking
every before-value against the pack's own bytes, then re-packs.

usage: pack_source_strip.py <label> [--write]
"""
import base64, collections, datetime, gzip, hashlib, json, os, re, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

S = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
ROOT = '/downloads/z299'
EXPECT = {'2CK': 2835, '3': 1925, '1': 23}
PAYLOAD = ('/downloads/s2ck-source-provenance-strip-241-2026-12-13-c2bcd73e.json',
           'a2f8d06c72089cc011dfd2d21b373bbbe1883879b48c90d506c3c37535afae87')
norm = lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False)
ARTEFACT = ('/downloads', 'sha256', 'provenance:', 'Store reference:')


def offenders(rows):
    out = []
    for r in rows:
        s = r.get('source') or ''
        if any(a in s for a in ARTEFACT):
            out.append(r)
    return out


def main():
    label = sys.argv[1]
    write = '--write' in sys.argv
    key = base64.b64decode(open(KEY).read().strip())
    meta = json.loads(urllib.request.urlopen(S + 'meta.json').read())
    ent = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    blob = urllib.request.urlopen(S + ent['n']).read()
    if hashlib.sha256(blob).hexdigest() != ent['h']:
        raise SystemExit('STOP: the fetched pack does not hash to its meta entry')
    pack = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(ent['iv']), blob, None)))
    census = collections.Counter(str(r.get('step')) for r in pack)
    print('pack in    %s, %d B, %d rows, census %s' % (ent['n'], len(blob), len(pack), dict(census)))
    if dict(census) != EXPECT:
        raise SystemExit('STOP: pack census %s' % dict(census))
    print('hygiene in rows carrying a build artefact in source: %d' % len(offenders(pack)))

    raw = open(PAYLOAD[0], 'rb').read()
    if hashlib.sha256(raw).hexdigest() != PAYLOAD[1]:
        raise SystemExit('STOP: payload sha is not the pinned one')
    ch = json.loads(raw)['rows']
    by = {str(r.get('id')): r for r in pack}
    before = {k: norm(v) for k, v in by.items()}
    changed = []
    refused = 0
    for c in ch:
        r = by.get(str(c['id']))
        if r is None:
            refused += 1
            continue
        if norm(r.get('source')) != norm(c['before']):
            refused += 1
            continue
        if norm(c['before']) == norm(c['after']):
            refused += 1
            continue
        r['source'] = c['after']
        changed.append(str(c['id']))
    print('applied    %d of %d payload rows; refused %d (before-value did not match the pack)'
          % (len(changed), len(ch), refused))
    moved = [k for k in by if norm(by[k]) != before[k]]
    fields = set()
    for k in moved:
        old = json.loads(before[k])
        fields |= {f for f in set(by[k]) | set(old) if norm(by[k].get(f)) != norm(old.get(f))}
    if set(moved) != set(changed):
        raise SystemExit('STOP: %d rows differ, %d were meant to' % (len(moved), len(changed)))
    if fields != {'source'}:
        raise SystemExit('STOP: fields that differ are %r, not source alone' % sorted(fields))
    if collections.Counter(str(r.get('step')) for r in pack) != collections.Counter(EXPECT):
        raise SystemExit('STOP: census changed')
    print('contained  %d rows differ, %d byte-identical, item count %d unchanged, '
          'the only field that differs anywhere in the pack is SOURCE'
          % (len(moved), len(pack) - len(moved), len(pack)))
    print('hygiene out rows still carrying a build artefact: %d' % len(offenders(pack)))
    for r in offenders(pack)[:3]:
        print('   residual %s | %r' % (r['id'], (r.get('source') or '')[:120]))

    new_plain = gzip.compress(json.dumps(pack, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    iv = os.urandom(12)
    new_blob = AESGCM(key).encrypt(iv, new_plain, None)
    new_sha = hashlib.sha256(new_blob).hexdigest()
    new_name = new_sha[:16] + '.bin'
    idx = urllib.request.urlopen(S + 'index.html').read().decode('utf-8')
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    print('pack out   %s, %d B, sha %s' % (new_name, len(new_blob), new_sha))
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, new_name), 'wb').write(new_blob)
    for x in meta['files']:
        if x['k'] == 'c:ug-items':
            x['n'], x['iv'], x['sz'], x['h'] = new_name, base64.b64encode(iv).decode(), len(new_blob), new_sha
    json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        idx.replace('content="%s"' % old_label, 'content="%s"' % label))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    for f in (new_name, ent['n']):
        if f not in b['emitted']:
            b['emitted'].append(f)
    b['sha256'][new_name] = new_sha
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json (old pack %s kept)'
          % (new_name, ent['n']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

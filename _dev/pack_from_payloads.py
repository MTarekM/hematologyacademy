#!/usr/bin/env python3
"""z458: put tonight's approved Step 2 CK payloads into the pack a student actually reads (c:ug-items).

The plaintext s2data chunk is not the bank the Step 2 CK tab renders: the tab calls
window.__getConf("ug-items"), which reads meta.json -> c:ug-items -> 75ae1b78db7c2b5c.bin, and that
pack has not changed since at least z448. So the pack is built here from the approved payloads
themselves, not from the plaintext chunk, and every before-value is checked against the pack's own
current bytes. A row whose before-value does not match the pack is refused and named, never applied.

usage: pack_from_payloads.py <label> [--write]
"""
import base64, collections, datetime, glob, gzip, hashlib, json, os, re, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

S = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
ROOT = '/downloads/z299'
EXPECT = {'2CK': 2835, '3': 1925, '1': 23}
STRIP = sorted(glob.glob('/downloads/s2ck-*-option-strip-delta-2026-12-13-*.json'))
REKEY = ('/downloads/s2ck-distractor-rekey-827-2026-12-13-e2743609.json',
         '870fa226ebfd8d1c476d9e5cda1e8bb3538150ba5e9756f613bf8f4732c0c61d')
PASS2 = ('/downloads/s2ck-which-pass2-26-delta-2026-12-13-53ff34c5.json',
         '13b5a8f2ef1964aa28ddf3365bc763bb499ba9b76d225a6bdb46d36c12c2385e')
norm = lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False)


def rows_of(path):
    d = json.load(open(path, encoding='utf-8'))
    return d['rows'] if isinstance(d, dict) and 'rows' in d else d


def main():
    label = sys.argv[1]
    write = '--write' in sys.argv
    key = base64.b64decode(open(KEY).read().strip())
    meta_raw = urllib.request.urlopen(S + 'meta.json').read()
    meta = json.loads(meta_raw)
    ent = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    blob = urllib.request.urlopen(S + ent['n']).read()
    if hashlib.sha256(blob).hexdigest() != ent['h']:
        raise SystemExit('STOP: the fetched pack does not hash to its meta entry')
    pack = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(ent['iv']), blob, None)))
    census = collections.Counter(str(r.get('step')) for r in pack)
    print('pack in    %s, %d B, sha %s, %d rows, census %s'
          % (ent['n'], len(blob), ent['h'][:16], len(pack), dict(census)))
    if dict(census) != EXPECT:
        raise SystemExit('STOP: pack census %s, expected %s' % (dict(census), EXPECT))
    pk = {str(r.get('id')): r for r in pack}
    orig = {k: dict(v) for k, v in pk.items()}

    refused = collections.Counter()
    plan = []  # (id, {field: value}, source)
    for f in STRIP:
        for r in rows_of(f):
            i = str(r['id'])
            p = pk.get(i)
            if p is None:
                refused['strip:not-in-pack'] += 1
                continue
            if norm(p.get('options')) != norm(r['before']):
                refused['strip:before-mismatch'] += 1
                continue
            plan.append((i, {'options': r['after']}, 'strip'))
    for path, want in (REKEY, PASS2):
        raw = open(path, 'rb').read()
        if hashlib.sha256(raw).hexdigest() != want:
            raise SystemExit('STOP: %s sha is not the pinned %s' % (path, want))
        for r in json.loads(raw)['rows']:
            i = str(r['id'])
            p = pk.get(i)
            if p is None:
                refused[os.path.basename(path)[:14] + ':not-in-pack'] += 1
                continue
            before = r['before'] if isinstance(r['before'], dict) else {r['field']: r['before']}
            after = r['after'] if isinstance(r['after'], dict) else {r['field']: r['after']}
            if not all(norm(p.get(k)) == norm(v) for k, v in before.items()):
                refused[os.path.basename(path)[:14] + ':before-mismatch'] += 1
                continue
            plan.append((i, {k: v for k, v in after.items() if norm(v) != norm(before.get(k))}, os.path.basename(path)[:14]))
    print('plan       %d row-edits queued; refusals %s' % (len(plan), dict(refused)))

    fieldc = collections.Counter()
    touched = set()
    for i, fields, src in plan:
        r = pk[i]
        for k, v in fields.items():
            if norm(r.get(k)) != norm(v):
                fieldc[k] += 1
                r[k] = v
                touched.add(i)
    if set(fieldc) - {'options', 'distractors'}:
        raise SystemExit('STOP: fields outside options/distractors moved: %s' % dict(fieldc))
    print('applied    %d distinct ids changed; by field %s' % (len(touched), dict(fieldc)))
    after = collections.Counter(str(r.get('step')) for r in pack)
    if dict(after) != EXPECT:
        raise SystemExit('STOP: post-apply census %s' % dict(after))
    # every row outside the touched set must be byte-identical
    moved = [k for k in pk if norm(pk[k]) != norm(orig[k])]
    if set(moved) != touched:
        raise SystemExit('STOP: %d rows differ, %d were meant to' % (len(moved), len(touched)))
    print('contained  row count %d unchanged, census %s unchanged, %d rows byte-identical, '
          'fields that differ anywhere in the pack: %s' % (len(pack), dict(after), len(pack) - len(moved),
                                                            ' + '.join(sorted(fieldc)).upper()))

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

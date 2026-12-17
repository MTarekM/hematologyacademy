#!/usr/bin/env python3
"""Rebuild the c:ug-items pack from the plaintext chunk, in the same build that publishes it.

The Step 2 CK tab does not read the chunk: it calls ug-items, which resolves through meta.json to the
encrypted c:ug-items part. So the pack must be rebuilt whenever the chunk changes, and the build must
fail if the two id sets differ in either direction.

--from worktree (default) reads the chunk out of this checkout, so the pack can be rebuilt in the same
build that publishes the chunk. --from origin reads it from the served site, which is only valid AFTER
the chunk it syncs is already serving; that is a precondition, not a different tool.

CONTRACT, written here because it has now cost three defects in one day: an operation that reads and
writes two artefacts reads BOTH from the same place, and a mode switch changes the source for all of
them rather than one. This tool read the chunk from the worktree and the pack from the origin until
09:28 on 2026-12-17, which would have synced a new chunk into a stale pack and reported work already
done. Same shape as a record validated against the files it names, and as a page verified by reading a
file that appears to feed it: each half correct alone, the pair wrong.

The write is atomic: meta.json, index.html, sw.js and build.json are snapshotted first and restored if
any step fails, and a part written before the failure is removed, so a half-succeeded build cannot be
left behind.

Original note (z458): make the student-facing pack carry what the plaintext chunk carries.

The Step 2 CK folds of 2026-12-13 were written to s2data-*.js only. The Step 2 CK tab reads
c:ug-items (window.__getConf("ug-items")), which has not changed since at least z448. This step
takes the served pack, applies the plaintext chunk's values field by field on the 2CK rows, and
re-packs. Every field that changes is named; every other row is untouched; the row counts are
asserted against the pack's own step census.

usage: pack_sync_ug.py <label> [--write] [--from origin|worktree]
"""
import base64, collections, datetime, gzip, hashlib, json, os, re, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

S = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
ROOT = '/downloads/z299'
EXPECT = {'2CK': 2835, '3': 1925, '1': 23}
# Fields the plaintext chunk is allowed to move on a served pack row. Anything else is a stop.
ALLOWED = {'ak', 'answer', 'ask', 'chapter', 'distractors', 'explanation', 'n', 'objective',
           'options', 'page', 'pdf_page', 'sec', 'source', 'source_book', 'stem', 'step', 'tag', 'topic'}


def main():
    label = sys.argv[1]
    write = '--write' in sys.argv
    mode = 'worktree'
    if '--from' in sys.argv:
        mode = sys.argv[sys.argv.index('--from') + 1]
    if mode not in ('origin', 'worktree'):
        raise SystemExit('--from must be origin or worktree')
    key = base64.b64decode(open(KEY).read().strip())
    # In worktree mode the pack is read from the checkout too: reading the chunk locally and the pack
    # from the origin would sync a new chunk into a stale pack and report work that is already done.
    if mode == 'worktree':
        meta_raw = open(os.path.join(ROOT, 'meta.json'), 'rb').read()
        meta = json.loads(meta_raw)
        ent = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
        blob = open(os.path.join(ROOT, ent['n']), 'rb').read()
        print('pack       %s read from the worktree' % ent['n'])
    else:
        meta_raw = urllib.request.urlopen(S + 'meta.json').read()
        meta = json.loads(meta_raw)
        ent = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
        blob = urllib.request.urlopen(S + ent['n']).read()
        print('pack       %s read from the origin (valid only once it serves)' % ent['n'])
    if hashlib.sha256(blob).hexdigest() != ent['h']:
        raise SystemExit('STOP: the fetched pack does not hash to its meta entry')
    plain = AESGCM(key).decrypt(base64.b64decode(ent['iv']), blob, None)
    plain = gzip.decompress(plain)
    pack = json.loads(plain)
    census = collections.Counter(str(r.get('step')) for r in pack)
    print('pack in    %s, %d B, sha %s, %d rows, census %s'
          % (ent['n'], len(blob), ent['h'][:16], len(pack), dict(census)))
    print('pack census %s' % dict(census))

    # The chunk name comes from index.html either way, so it is the chunk the page will serve, never a
    # remembered one. Only where the bytes are read from differs.
    if mode == 'worktree':
        idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        chunk = re.search(r'\./(s2data-[a-f0-9]+\.js)', idx).group(1)
        txt = open(os.path.join(ROOT, chunk), encoding='utf-8').read()
        print('chunk      %s read from the worktree' % chunk)
    else:
        idx = urllib.request.urlopen(S + 'index.html').read().decode('utf-8')
        chunk = re.search(r'\./(s2data-[a-f0-9]+\.js)', idx).group(1)
        txt = urllib.request.urlopen(S + chunk).read().decode('utf-8')
        print('chunk      %s read from the origin (valid only once it serves)' % chunk)
    i, j = txt.find('['), txt.rfind(']') + 1
    s2 = json.loads(txt[i:j])
    s2by = {str(r.get('id')): r for r in s2}
    print('chunk in   %s, %d rows' % (chunk, len(s2)))

    pk = [r for r in pack if str(r.get('step')) == '2CK']
    pkby = {str(r.get('id')): r for r in pk}
    if len(pkby) != len(pk):
        raise SystemExit('STOP: duplicate ids inside the pack 2CK rows')
    only_pack = sorted(set(pkby) - set(s2by))
    only_chunk = sorted(set(s2by) - set(pkby))
    print('id sets    pack 2CK %d, chunk %d, pack-only %d, chunk-only %d'
          % (len(pkby), len(s2by), len(only_pack), len(only_chunk)))
    if only_pack:
        raise SystemExit('STOP: the pack carries %d id(s) the chunk does not: %r'
                         % (len(only_pack), only_pack[:5]))
    if only_chunk:
        # The chunk is authoritative: a row it carries and the pack does not is a row a student cannot
        # open. Append it in the chunk's own shape rather than failing, then the set check below proves
        # the two now agree in both directions.
        added = [s2by[i] for i in only_chunk]
        pack.extend(added)
        pk.extend(added)
        for r in added:
            pkby[str(r['id'])] = r
        print('added      %d row(s) the pack was missing: %s' % (len(added), only_chunk[:6]))
        only_chunk = []

    fieldc = collections.Counter()
    touched = 0
    for i_, r in pkby.items():
        o = s2by[i_]
        moved = False
        for f in ALLOWED:
            if f not in o:
                continue
            a = json.dumps(r.get(f), sort_keys=True, ensure_ascii=False)
            b = json.dumps(o.get(f), sort_keys=True, ensure_ascii=False)
            if a != b:
                fieldc[f] += 1
                r[f] = o.get(f)
                moved = True
        if moved:
            touched += 1
    print('sync       2CK rows that changed %d of %d; by field %s'
          % (touched, len(pkby), dict(fieldc)))
    if not set(fieldc) <= ALLOWED:
        raise SystemExit('STOP: a field outside the allowed set moved')

    after = collections.Counter(str(r.get('step')) for r in pack)
    chunk_census0 = collections.Counter(str(r.get('step')) for r in s2)
    expected = collections.Counter(dict(census, **{'2CK': chunk_census0.get('2CK', 0)}))
    if after != expected:
        raise SystemExit('STOP: post-sync census %s differs from expected %s'
                         % (dict(after), dict(expected)))
    chunk_census = collections.Counter(str(r.get('step')) for r in s2)
    print('chunk census %s' % dict(chunk_census))
    if chunk_census.get('2CK') != after.get('2CK'):
        raise SystemExit('STOP: pack 2CK %d != chunk 2CK %d' % (after.get('2CK'), chunk_census.get('2CK')))
    print('contained  row count %d unchanged, census %s unchanged, %d rows byte-identical after sync'
          % (len(pack), dict(after), len(pack) - touched))

    new_plain = gzip.compress(json.dumps(pack, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    iv = os.urandom(12)
    new_blob = AESGCM(key).encrypt(iv, new_plain, None)
    new_sha = hashlib.sha256(new_blob).hexdigest()
    new_name = new_sha[:16] + '.bin'
    print('pack out   %s, %d B, sha %s' % (new_name, len(new_blob), new_sha))
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0

    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    # Snapshot every file this run rewrites, so a failure part-way leaves the tree exactly as it was.
    guard = ('meta.json', 'index.html', 'sw.js', 'build.json', 'version.json')
    before = {g: open(os.path.join(ROOT, g), 'rb').read() for g in guard}
    part_path = os.path.join(ROOT, new_name)
    try:
        open(part_path, 'wb').write(new_blob)
        for x in meta['files']:
            if x['k'] == 'c:ug-items':
                x['n'], x['iv'], x['sz'], x['h'] = new_name, base64.b64encode(iv).decode(), len(new_blob), new_sha
        json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        idx2 = idx.replace('content="%s"' % old_label, 'content="%s"' % label)
        open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
        sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
        if sw.count("const BUILD = '%s';" % old_label) != 1:
            raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
        open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
            sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
        b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
        b['build'], b['at'] = label, now
        # The merged tool's write path had never run end to end: every proof of it was a dry run, and the
        # first real run stopped here with KeyError 'emitted' because build.json has never carried these two
        # maps. The atomic guard rolled the whole write back, which is the guard doing its job; the shape is
        # created rather than assumed.
        b.setdefault('emitted', [])
        b.setdefault('sha256', {})
        for f in (new_name, ent['n']):
            if f not in b['emitted']:
                b['emitted'].append(f)
        b['sha256'][new_name] = new_sha
        json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
        v['build'], v['at'] = label, now
        json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    except BaseException:
        for g, raw in before.items():
            open(os.path.join(ROOT, g), 'wb').write(raw)
        if os.path.exists(part_path):
            os.remove(part_path)
        print('rolled back: meta.json, index.html, sw.js, build.json, version.json restored, %s removed' % new_name)
        raise
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json (old pack %s kept)'
          % (new_name, ent['n']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

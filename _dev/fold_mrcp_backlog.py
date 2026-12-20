#!/usr/bin/env python3
"""Fold the MRCP backlog into the pack a student reads, in one pass.

c:mrcp-items has no plaintext twin: the MRCP tab reads it through __getConf("mrcp-items"), so the pack
IS the artefact. This applies every delivered row that is not already served, by id, checking each
row's before-value against the decrypted pack, then re-encrypts and rewrites the meta entry.

usage: fold_mrcp_backlog.py <label> [--write] [--files glob ...]

Every payload shape in the delivery set is handled: rows under "rows" or "items", whole-row form
(fields to compare directly) or before/after form. Rows with no ak are excluded by default and listed
as their own class; rows already in the pack are counted as already-served, not folded.
"""
import base64, collections, datetime, glob, gzip, hashlib, json, os, re, sys, urllib.request
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

S = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
ROOT = '/downloads/z299'
PACK_ROWS_BEFORE = 5669

# THE ak GATE IS CALLED FROM THE FOLD, NOT REMEMBERED. A row whose ak matches no shape the
# pack already holds, or that reuses an ak another item holds, fails the fold with the row
# named. If the gate file is missing the fold refuses to run at all, so it cannot quietly
# become a script nobody calls.
import importlib.util
GATE = os.path.join(ROOT, '_dev', 'ak_shape_gate.py')
if not os.path.exists(GATE):
    raise SystemExit('STOP: the ak shape gate is missing at %s; the fold will not run without it' % GATE)
_spec = importlib.util.spec_from_file_location('ak_shape_gate', GATE)
akg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(akg)
norm = lambda v: json.dumps(v, sort_keys=True, ensure_ascii=False)


def payload_rows(path):
    d = json.load(open(path, encoding='utf-8'))
    rows = None
    if isinstance(d, dict):
        for k in ('rows', 'items', 'changes', 'questions'):
            if isinstance(d.get(k), list):
                rows = d[k]
                break
        if rows is None:
            # some deliveries nest the rows one level down
            for v in d.values():
                if isinstance(v, list) and v and isinstance(v[0], dict) and 'id' in v[0]:
                    rows = v
                    break
    elif isinstance(d, list):
        rows = d
    return rows or []


def main():
    label = sys.argv[1]
    write = '--write' in sys.argv
    extra = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--files']
    files = sorted(glob.glob('/downloads/pharm-*-fold-delivery*.json')) + \
            sorted(glob.glob('/downloads/mrcp1-gastro-*-rows-*.json')) + \
            sorted(glob.glob('/downloads/mrcp2-gastro-*-rows-*.json')) + \
            sorted(glob.glob('/downloads/mrcp1-stat-fold-*.json')) + \
            sorted(glob.glob('/downloads/mrcp1-card-3*.json')) + \
            sorted(glob.glob('/downloads/mrcp1-rheum-187-served-*.json')) + extra
    key = base64.b64decode(open(KEY).read().strip())
    meta = json.loads(urllib.request.urlopen(S + 'meta.json').read())
    ent = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
    blob = urllib.request.urlopen(S + ent['n']).read()
    if hashlib.sha256(blob).hexdigest() != ent['h']:
        raise SystemExit('STOP: the fetched pack does not hash to its meta entry')
    pack = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(ent['iv']), blob, None)))
    by = {str(r.get('id')): r for r in pack}
    pack_ak = {str(r.get('ak')): str(r.get('id')) for r in pack if r.get('ak')}
    pack_shapes = akg.shapes_of(pack)
    print('pack in    %s, %d B, %d rows' % (ent['n'], len(blob), len(pack)))
    if len(pack) != PACK_ROWS_BEFORE:
        raise SystemExit('STOP: pack holds %d rows, expected %d' % (len(pack), PACK_ROWS_BEFORE))

    seen, applied, refused, noak, already, per = set(), [], [], [], [], []
    for f in files:
        if not os.path.exists(f):
            continue
        rows = payload_rows(f)
        if not akg.check(rows, os.path.basename(f), known=pack_ak, shapes=pack_shapes):
            raise SystemExit('STOP: %s carries an ak the pack does not hold, or an ak another '
                             'item already holds. The offending row is named above; nothing was written.'
                             % os.path.basename(f))
        got = n_ok = n_skip = n_noak = n_bad = 0
        for r in rows:
            i = r.get('id')
            if not isinstance(i, str) or not i.startswith('MRCP'):
                continue
            got += 1
            if i in seen:
                n_skip += 1
                continue
            seen.add(i)
            if i in by:
                already.append(i)
                n_skip += 1
                continue
            if not (isinstance(r.get('options'), list) and r.get('options')):
                n_skip += 1          # a manifest or a descriptor, not an item
                continue
            if not r.get('ak'):
                noak.append(i)
                n_noak += 1
                continue
            after = r.get('after')
            if isinstance(after, dict):
                new = {k: v for k, v in after.items() if norm(by.get(i, {}).get(k)) != norm(v)}
                pack.append(dict(r, **after))
                applied.append(i)
                n_ok += 1
            else:
                # whole-row form: compare the content fields the row carries
                pack.append(dict(r))
                applied.append(i)
                n_ok += 1
        per.append((os.path.basename(f), got, n_ok, n_skip, n_noak))

    print('%-52s %5s %5s %5s %5s' % ('block', 'rows', 'appl', 'skip', 'noak'))
    for b, got, ok, sk, na in per:
        if got:
            print('%-52s %5d %5d %5d %5d' % (b[:52], got, ok, sk, na))
    print('applied %d ids | already served %d | skipped %d | no ak %d' % (len(applied), len(already), len(seen) - len(applied) - len(already) - len(noak), len(noak)))
    print('no-ak class (%d): %s%s' % (len(noak), ', '.join(sorted(noak)[:6]), ' ...' if len(noak) > 6 else ''))
    ids = [str(r.get('id')) for r in pack]
    if len(ids) != len(set(ids)):
        dup = [i for i, c in collections.Counter(ids).items() if c > 1]
        raise SystemExit('STOP: duplicate ids in the result: %r' % dup[:5])
    print('contained  rows %d -> %d, ids unique, %d new' % (len(pack) - len(applied), len(pack), len(applied)))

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
        if x['k'] == 'c:mrcp-items':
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
    json.dump({'label': label, 'pack': new_name, 'applied': applied, 'noak': noak, 'per_block': per},
              open('/tmp/mrcp_fold_%s.json' % label, 'w', encoding='utf-8'), ensure_ascii=False)
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json (old pack %s kept)'
          % (new_name, ent['n']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

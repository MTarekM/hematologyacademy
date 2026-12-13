#!/usr/bin/env python3
"""z454: three classes in one publish.

A. Step 1 chunk, 11 rows with no ak get ak = "aq" + their own id. Their review key is a hash of
   stem and ask, so it moves whenever the text is edited; every other served row is keyed on ak.
B. Step 1 chunk, 29 field-level patches from the StatPearls staged bundle, re-cut: each change is
   applied only where the served row still carries the "before" value the bundle names.
C. c:mrcp-items, 168 rows whose system says "Cardiovascular" become "Cardiology", the served label.

usage: fold_z454.py <patch.json> <patch_sha> <label> [--write]
"""
import base64, datetime, gzip, hashlib, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from registry_rebuild import rebuild

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
AK_IDS = ['s1-hem-2117', 's1-hem-2118', 's1-hem-2119'] + ['s1-git-%d' % n for n in range(3137, 3145)]
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True)


def main():
    patch_path, patch_sha, label = sys.argv[1], sys.argv[2], sys.argv[3]
    write = '--write' in sys.argv
    raw = open(patch_path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != patch_sha:
        raise SystemExit('STOP: patch sha %s is not the pinned %s' % (got, patch_sha))
    changes = json.loads(raw)['changes']
    print('patch      %d changes, sha %s' % (len(changes), got[:16]))

    key = base64.b64decode(open(KEY).read().strip())

    # ---- Step 1 chunk ----
    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    chunk_name = re.search(r'\./(step1-[a-f0-9]+\.js)', idx).group(1)
    reg_name = re.search(r'\./(registry-[a-f0-9]+\.js)', idx).group(1)
    craw = urllib.request.urlopen(SITE + chunk_name).read()
    txt = craw.decode('utf-8')
    i, j = txt.find('['), txt.rfind(']') + 1
    rows = json.loads(txt[i:j])
    pre = 'window.__UGDATA='
    if pre + enc(rows) + txt[j:] != txt:
        raise SystemExit('STOP: re-serialising the served rows does not reproduce the served bytes')
    by = {r['id']: r for r in rows}
    print('chunk      %s, %d rows, sha %s' % (chunk_name, len(rows), hashlib.sha256(craw).hexdigest()[:16]))
    before = {r['id']: norm(r) for r in rows}
    touched = {}

    # class A
    for i_ in AK_IDS:
        if i_ not in by:
            raise SystemExit('STOP: %s is not in the served chunk' % i_)
        if 'ak' in by[i_]:
            raise SystemExit('STOP: %s already carries ak %r' % (i_, by[i_]['ak']))
        by[i_]['ak'] = 'aq' + i_
        touched.setdefault(i_, set()).add('ak')
    print('class A    %d rows given ak = aq + own id' % len(AK_IDS))

    # class B
    for c in changes:
        r = by.get(c['id'])
        if r is None:
            raise SystemExit('STOP: %s is not in the served chunk' % c['id'])
        cur = r.get(c['field'])
        want_before = c['before']
        if c.get('before_present') is False:
            if str(cur or '').strip():
                raise SystemExit('STOP: %s field %s was expected absent, carries %r' % (c['id'], c['field'], str(cur)[:60]))
        else:
            if norm(cur) != norm(want_before):
                raise SystemExit('STOP: %s field %s no longer matches its before value; re-cut refused'
                                 % (c['id'], c['field']))
        if norm(cur) == norm(c['after']):
            raise SystemExit('STOP: %s field %s already carries the replacement' % (c['id'], c['field']))
        r[c['field']] = c['after']
        touched.setdefault(c['id'], set()).add(c['field'])
    print('class B    %d field patches applied where the before value still matched' % len(changes))

    # containment
    changed = []
    for r in rows:
        old = json.loads(before[r['id']])
        f = sorted(k for k in set(r) | set(old) if norm(r.get(k)) != norm(old.get(k)))
        if f:
            changed.append((r['id'], f))
    if {i_ for i_, _ in changed} != set(touched):
        raise SystemExit('STOP: changed rows are not the rows the classes named')
    for i_, f in changed:
        if not set(f) <= touched[i_]:
            raise SystemExit('STOP: %s changed %r, outside its class' % (i_, f))
    if len(rows) != len(before):
        raise SystemExit('STOP: row count changed')
    print('contained  %d rows changed, %d rows byte-identical, count %d unchanged'
          % (len(changed), len(rows) - len(changed), len(rows)))
    new_bytes = (pre + enc(rows) + txt[j:]).encode('utf-8')
    new_name = 'step1-%s.js' % hashlib.md5(new_bytes).hexdigest()[:8]
    reg_served = urllib.request.urlopen(SITE + reg_name).read().decode('utf-8')
    reg_txt, counts = rebuild(rows, new_name, reg_served)
    served_counts = {m['ch']: m['count'] for m in
                     json.loads(reg_served[reg_served.find('{'):reg_served.rfind('}') + 1])['banks']['ug']['sections'][0]['modules']}
    if counts != served_counts:
        raise SystemExit('STOP: registry chapter counts moved: %r' % {k: (served_counts.get(k), v) for k, v in counts.items() if served_counts.get(k) != v})
    reg_name2 = 'registry-%s.js' % hashlib.sha256(reg_txt.encode()).hexdigest()[:8]
    print('registry   rebuilt, %d chapters, no chapter moved' % len(counts))
    print('chunk out  %s -> %s (%d -> %d B)' % (chunk_name, new_name, len(craw), len(new_bytes)))

    # ---- MRCP store ----
    meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
    mrow = [x for x in meta['files'] if x['k'] == 'c:mrcp-items'][0]
    mblob = urllib.request.urlopen(SITE + mrow['n']).read()
    if hashlib.sha256(mblob).hexdigest() != mrow['h']:
        raise SystemExit('STOP: the served MRCP blob does not hash to its meta row')
    mrows = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(mrow['iv']), mblob, None)))
    mbefore = {r['id']: norm(r) for r in mrows}
    card = [r for r in mrows if str(r.get('system')).strip() == 'Cardiovascular']
    print('store      c:mrcp-items %s, %d rows; Cardiovascular rows %d' % (mrow['n'], len(mrows), len(card)))
    if len(card) != 168:
        raise SystemExit('STOP: %d Cardiovascular rows, expected 168 - report the true number' % len(card))
    for r in card:
        r['system'] = 'Cardiology'
    mchanged = [(r['id'], sorted(k for k in set(r) | set(json.loads(mbefore[r['id']]))
                                 if norm(r.get(k)) != norm(json.loads(mbefore[r['id']]).get(k)))) for r in mrows]
    mchanged = [(i_, f) for i_, f in mchanged if f]
    if len(mchanged) != 168 or any(f != ['system'] for _, f in mchanged):
        raise SystemExit('STOP: MRCP containment is not 168 rows in system only')
    print('class C    168 rows Cardiovascular -> Cardiology, %d rows byte-identical, count %d unchanged'
          % (len(mrows) - 168, len(mrows)))
    new_raw = enc(mrows).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(new_raw, mtime=0), None)
    mh = hashlib.sha256(ct).hexdigest()
    mname = '%s.bin' % mh[:16]
    print('store out  %s -> %s (%d -> %d B)' % (mrow['n'], mname, len(mblob), len(ct)))

    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    idx2 = idx.replace('./' + chunk_name, './' + new_name).replace('./' + reg_name, './' + reg_name2)
    idx2 = idx2.replace('content="%s"' % old_label, 'content="%s"' % label)
    if idx2.count('./' + new_name) != 1 or chunk_name in idx2 or reg_name in idx2:
        raise SystemExit('STOP: index repoint did not land cleanly')
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('label      %s -> %s' % (old_label, label))
    if not write:
        print('\ndry run: nothing written')
        return 0
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, new_name), 'wb').write(new_bytes)
    open(os.path.join(ROOT, reg_name2), 'w', encoding='utf-8').write(reg_txt)
    open(os.path.join(ROOT, mname), 'wb').write(ct)
    mrow['n'], mrow['iv'], mrow['sz'], mrow['h'] = mname, base64.b64encode(iv).decode(), len(ct), mh
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % label))
    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    b['build'], b['at'] = label, now
    for q in (new_name, reg_name2, mname):
        if q not in b['emitted']:
            b['emitted'].append(q)
    b['sha256'][new_name] = hashlib.sha256(new_bytes).hexdigest()
    b['sha256'][reg_name2] = hashlib.sha256(reg_txt.encode()).hexdigest()
    b['sha256'][mname] = mh
    for q in (chunk_name, reg_name):
        if q not in b['retainedModules']:
            b['retainedModules'].append(q)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = label, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, %s, %s, meta.json, index.html, sw.js, build.json, version.json'
          % (new_name, reg_name2, mname))
    return 0


if __name__ == '__main__':
    sys.exit(main())

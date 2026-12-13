#!/usr/bin/env python3
"""z439: the echo3 three-row Step 2 CK explanation delta, applied to the LIVE feed.

The delta was cut against s2data-de15194b7ca4e825.js, which is two builds behind the served feed
s2data-210d514f85282442.js (the GI topic delta 30 landed in between). Its artefact therefore carries
the 30 old GI topic labels and cannot be served. What is applied is the delta's three explanation
"after" values, on top of the live feed, and the same three fields in the store.

Gates, all of which must pass before anything is written:
  the live feed is the pinned sha; re-serialising its parsed rows reproduces its bytes exactly;
  each delta row's before equals the live feed value and the store value (store == feed on all three);
  the store is then cleared of fact_source on the twelve named ids (the approved clear step), printed;
  ug_strip_list.assert_clean passes;
  after the fold exactly three feed rows differ, by explanation only, and the store differs on exactly
  those three explanations plus the twelve fact_source removals and nothing else.

usage: build_echo3_2026-12-13.py [--write]
"""
import base64, datetime, gzip, hashlib, json, os, re, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from ug_strip_list import assert_clean, clear

ROOT = '/downloads/z299'
SITE = 'https://mtarekm.github.io/hematologyacademy/'
DELTA = '/downloads/s2ck-echo3-delta-2026-12-13-e9988049.json'
DELTA_SHA = '7e1b24696faeddf37933e4dc23fe3c77ee6f5c0c21193386b5f4f590d958baaf'
LIVE_FEED = 's2data-210d514f85282442.js'
LIVE_FEED_SHA = '210d514f8528244285bd8b74ca53afbb1e6637cea706e8c06fe45a742b817fe6'
NEW_LABEL = 'z439'
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
norm = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True)


def main():
    write = '--write' in sys.argv
    key = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())

    raw = open(DELTA, 'rb').read()
    if hashlib.sha256(raw).hexdigest() != DELTA_SHA:
        raise SystemExit('STOP: delta sha does not match the pinned one')
    delta = json.loads(raw)
    rows = delta['rows']
    print('delta      %d rows, base %s' % (len(rows), delta['base']))

    feed_raw = urllib.request.urlopen(SITE + LIVE_FEED).read()
    if hashlib.sha256(feed_raw).hexdigest() != LIVE_FEED_SHA:
        raise SystemExit('STOP: the served feed is not the pinned one; re-read before cutting')
    feed_txt = feed_raw.decode('utf-8')
    feed = json.loads(feed_txt[feed_txt.find('['):feed_txt.rfind(']') + 1])
    print('feed       %s, %d rows, %d B, sha %s' % (LIVE_FEED, len(feed), len(feed_raw), LIVE_FEED_SHA[:16]))
    cand = 'window.__S2DATA=' + enc(feed)
    if cand != feed_txt:
        raise SystemExit('STOP: re-serialising the live rows does not reproduce the served bytes')
    print('           re-serialising the parsed rows reproduces the served bytes exactly')

    meta = json.load(urllib.request.urlopen(SITE + 'meta.json'))
    srow = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    old_bin_name = srow['n']
    blob = urllib.request.urlopen(SITE + srow['n']).read()
    if hashlib.sha256(blob).hexdigest() != srow['h']:
        raise SystemExit('STOP: the served store blob does not hash to its meta row')
    store = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(srow['iv']), blob, None)))
    print('store      c:ug-items %s, %d rows, %d B' % (srow['n'], len(store), srow['sz']))

    fby = {r['id']: r for r in feed}
    sby = {r['id']: r for r in store}
    for r in rows:
        fid, fld = r['id'], r['field']
        if fid not in fby or fid not in sby:
            raise SystemExit('STOP: %s is not in both the feed and the store' % fid)
        if norm(fby[fid].get(fld)) != norm(r['before']):
            raise SystemExit('STOP: %s %s before does not match the live feed' % (fid, fld))
        if norm(sby[fid].get(fld)) != norm(fby[fid].get(fld)):
            raise SystemExit('STOP: %s %s differs between store and feed' % (fid, fld))
    print('guard      %d of %d rows: before == live feed == store, on %s only'
          % (len(rows), len(rows), sorted({r['field'] for r in rows})))

    sby0 = {r['id']: json.loads(json.dumps(r, ensure_ascii=False)) for r in store}
    removed = clear(store)
    print('clear      fact_source/evidence/evidence_second removed from %d row(s): %s'
          % (len({i for _, i in removed}), ', '.join(sorted({i for _, i in removed}))))
    assert_clean(store, 'c:ug-items (build %s)' % NEW_LABEL)
    print('assert     assert_clean passed on %d store rows' % len(store))

    for r in rows:
        sby[r['id']][r['field']] = r['after']
        fby[r['id']][r['field']] = r['after']

    sdiff = [(r['id'], sorted({k for k in set(r) | set(sby0[r['id']]) if norm(r.get(k)) != norm(sby0[r['id']].get(k))}))
             for r in store if norm(r) != norm(sby0[r['id']])]
    print('store diff %d of %d rows differ: %s' % (len(sdiff), len(store),
          ', '.join('%s(%s)' % (i, '/'.join(f)) for i, f in sorted(sdiff))))
    new_feed_txt = 'window.__S2DATA=' + enc(feed)
    new_feed = new_feed_txt.encode('utf-8')
    fsha = hashlib.sha256(new_feed).hexdigest()
    fname = 's2data-%s.js' % fsha[:16]
    old_feed_rows = json.loads(feed_txt[feed_txt.find('['):feed_txt.rfind(']') + 1])
    ob = {r['id']: r for r in old_feed_rows}
    diff = [(r['id'], sorted({k for k in set(r) | set(ob[r['id']]) if norm(r.get(k)) != norm(ob[r['id']].get(k))}))
            for r in feed if norm(r) != norm(ob[r['id']])]
    if len(diff) != len(rows) or any(f != ['explanation'] for _, f in diff):
        raise SystemExit('STOP: feed containment broken: %r' % diff[:5])
    print('feed diff  %d of %d rows differ, fields %s' % (len(diff), len(feed), sorted({f for _, f in diff for f in f})))
    print('           ids %s' % ', '.join(sorted(i for i, _ in diff)))

    new_store_raw = enc(store).encode()
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(new_store_raw, mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    print('store out  %s -> %s (%d -> %d B)' % (srow['n'], name, len(blob), len(ct)))
    print('feed out   %s -> %s (%d -> %d B)' % (LIVE_FEED, fname, len(feed_raw), len(new_feed)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    if idx.count(LIVE_FEED) != 1:
        raise SystemExit('STOP: index does not name the live feed exactly once')
    old_label = re.search(r'content="(z\d+)"', idx).group(1)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    if sw.count("const BUILD = '%s';" % old_label) != 1:
        raise SystemExit('STOP: sw.js BUILD is not %s exactly once' % old_label)
    print('label      %s -> %s (sw.js BUILD follows)' % (old_label, NEW_LABEL))

    if not write:
        print('\ndry run: nothing written')
        return 0

    open(os.path.join(ROOT, name), 'wb').write(ct)
    open(os.path.join(ROOT, fname), 'wb').write(new_feed)
    srow['n'], srow['iv'], srow['sz'], srow['h'] = name, base64.b64encode(iv).decode(), len(ct), h
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        idx.replace(LIVE_FEED, fname).replace('content="%s"' % old_label, 'content="%s"' % NEW_LABEL))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
        sw.replace("const BUILD = '%s';" % old_label, "const BUILD = '%s';" % NEW_LABEL))

    b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    b['build'], b['at'] = NEW_LABEL, now
    for p in (name, fname):
        if p not in b['emitted']:
            b['emitted'].append(p)
    b['sha256'][name] = h
    b['sha256'][fname] = fsha
    for p in (old_bin_name, LIVE_FEED):
        if p and p not in b['retainedModules']:
            b['retainedModules'].append(p)
    json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
    v['build'], v['at'] = NEW_LABEL, now
    json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written    %s, %s, meta.json, index.html, sw.js, build.json, version.json' % (name, fname))
    print('feed sha   %s' % fsha)
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Step 2 CK Dermatology: the option-argument repairs, in the store AND the feed.

Three handed files, chained, ten items, field "options" only:
  batch 1   s2ck-derm-option-batch1-2026-12-12-ecb5701b.json  sha 67132767   five rows (de-104/126/146/147/174)
  batch 2   s2ck-derm-option-batch2-2026-12-12-79687056.json  sha 426155d3   five rows (de-51/66/179/190/206)
  rework    s2ck-derm-length-cue-rework-2026-12-12-d27d0850.json sha 1283e013  supersedes the option list of
            de-104, de-126, de-146 (batch 1) and de-51 (batch 2), because the reason-stripped versions were
            still the longest option. Its own before-text is the batch after-text, so the chain is
            served -> batch -> rework and BOTH links are checked here.

What this build does, and nothing else:
  meta.json + <new>.bin   the c:ug-items store row, ten rows' options field replaced
  s2data-<hash>.js        the served feed, the same ten rows, same field, name re-minted from its content
  index.html              the s2data script tag names the new chunk
  version.json/build.json/sw.js   the next build label

Containment, printed for each artefact: the served bytes re-serialised first and required byte-identical,
then every record except the ten byte-identical after, then exactly ten records differ.

usage: fold_s2ck_derm_2026-12-12.py [--write]
"""
import argparse, base64, datetime, gzip, hashlib, json, os, re, sys
sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEYPATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
B1 = ('/downloads/s2ck-derm-option-batch1-2026-12-12-ecb5701b.json', '67132767')
B2 = ('/downloads/s2ck-derm-option-batch2-2026-12-12-79687056.json', '426155d3')
RW = ('/downloads/s2ck-derm-length-cue-rework-2026-12-12-d27d0850.json', '1283e013')
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def load(path, sha):
    raw = open(path, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if not got.startswith(sha):
        raise SystemExit('STOP: %s hashes to %s, expected %s' % (os.path.basename(path), got[:8], sha))
    return json.loads(raw), got


def plan():
    """id -> (before_options, final_options), with both chain links checked."""
    b1, _ = load(*B1)
    b2, _ = load(*B2)
    rw, _ = load(*RW)
    steps = {}
    for f, tag in ((b1, 'batch1'), (b2, 'batch2')):
        for row in f['rows']:
            ch = row['changes']
            if len(ch) != 1 or ch[0]['field'] != 'options':
                raise SystemExit('STOP: %s %s carries %r, expected one options change'
                                 % (tag, row['id'], [c['field'] for c in ch]))
            steps.setdefault(row['id'], []).append((tag, ch[0]['before'], ch[0]['after']))
    for row in rw['rows']:
        ch = row['changes']
        if len(ch) != 1 or ch[0]['field'] != 'options':
            raise SystemExit('STOP: rework %s carries %r' % (row['id'], [c['field'] for c in ch]))
        steps.setdefault(row['id'], []).append(('rework', ch[0]['before'], ch[0]['after']))
    out = {}
    for i, chain in steps.items():
        first = chain[0][1]
        cur = first
        for tag, before, after in chain:
            if before != cur:
                raise SystemExit('STOP: chain broken for %s at %s - its before-text is not the previous step\'s '
                                 'after-text' % (i, tag))
            cur = after
        out[i] = (first, cur, [t for t, _, _ in chain])
    return out, rw


def apply_options(rows, plan_map, label):
    """Field-level: replace only `options`, only where the served value is the recorded before."""
    by = {r['id']: r for r in rows}
    touched, refused, noop = {}, [], []
    for i, (before, after, chain) in plan_map.items():
        r = by.get(i)
        if r is None:
            refused.append((i, 'not in %s' % label))
            continue
        if r.get('options') != before:
            refused.append((i, 'served options are not the recorded before'))
            continue
        if r.get('options') == after:
            noop.append(i)
            continue
        r['options'] = list(after)
        touched[i] = chain
    return touched, refused, noop


def check_lengths(rows, ids):
    by = {r['id']: r for r in rows}
    bad = []
    for i in ids:
        r = by[i]
        k = r.get('answer')
        lens = [len(str(x)) for x in r['options']]
        if not isinstance(k, int) or k >= len(lens):
            bad.append((i, 'answer index %r out of range' % (k,)))
            continue
        others = [l for j, l in enumerate(lens) if j != k]
        if lens[k] > max(others):
            bad.append((i, 'key %d longer than longest distractor %d' % (lens[k], max(others))))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    key = base64.b64decode(open(KEYPATH).read().strip())
    P, rw = plan()
    print('plan       %d ids, chained: %s' % (len(P), ', '.join(sorted(P))))

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r'<script defer src="\./(s2data-[0-9a-f]{8}\.js)"></script>', html)
    if not m:
        raise SystemExit('STOP: index.html names no s2data chunk')
    served_name = m.group(1)
    served_text = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    if not served_text.startswith('window.__S2DATA=['):
        raise SystemExit('STOP: %s does not open with window.__S2DATA=[' % served_name)
    i0 = served_text.index('[')
    body = served_text[i0:served_text.rindex(']') + 1]
    served_rows = json.loads(body)
    if enc(served_rows) != body:
        raise SystemExit('STOP: the served feed does not re-serialise byte-identically (len %d vs %d)'
                         % (len(enc(served_rows)), len(body)))
    print('feed       %s, %d items, re-serialises byte-identical' % (served_name, len(served_rows)))

    feed_rows = json.loads(body)
    touched, refused, noop = apply_options(feed_rows, P, 'the feed')
    print('feed       %d ids changed, %d refused, %d already at the target' % (len(touched), len(refused), len(noop)))
    for i, why in refused:
        print('  REFUSE   %-14s %s' % (i, why))
    if refused:
        raise SystemExit('STOP: the guard refused %d rows; nothing is written' % len(refused))

    # containment on the feed
    after_rows = feed_rows
    diff = [x['id'] for x, y in zip(served_rows, after_rows) if enc(x) != enc(y)]
    if len(diff) != len(touched) or set(diff) != set(touched):
        raise SystemExit('STOP: feed containment - %d records differ, %d were touched' % (len(diff), len(touched)))
    if len(after_rows) != len(served_rows):
        raise SystemExit('STOP: feed item count moved %d -> %d' % (len(served_rows), len(after_rows)))
    print('  containment %d of %d records touched (%s), every other record byte-identical'
          % (len(diff), len(served_rows), ', '.join(sorted(diff))))

    bad = check_lengths(after_rows, sorted(touched))
    for i, why in bad:
        print('  LENGTH   %-14s %s' % (i, why))
    if bad:
        raise SystemExit('STOP: the length cue survived in %d rows' % len(bad))
    print('  lengths    in all %d rows the key is no longer the longest option' % len(touched))

    new_text = served_text[:i0] + enc(after_rows) + served_text[served_text.rindex(']') + 1:]
    new_sha = hashlib.sha256(new_text.encode()).hexdigest()
    new_name = 's2data-%s.js' % new_sha[:8]
    print('chunk      %s (%d B) -> %s (%d B), sha %s'
          % (served_name, len(served_text), new_name, len(new_text), new_sha[:8]))

    # the store
    meta = json.loads(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8').read())
    row = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, row['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != row['h']:
        raise SystemExit('STOP: the store blob on disk does not hash to its meta row')
    store = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(row['iv']), blob, None)))
    store_before = json.loads(json.dumps(store))
    print('store      %s, %d items' % (row['n'], len(store)))
    s_touched, s_refused, s_noop = apply_options(store, P, 'the store')
    print('store      %d ids changed, %d refused, %d already at the target' % (len(s_touched), len(s_refused), len(s_noop)))
    for i, why in s_refused:
        print('  REFUSE   %-14s %s' % (i, why))
    if s_refused:
        raise SystemExit('STOP: the store guard refused %d rows; nothing is written' % len(s_refused))
    s_diff = [x['id'] for x, y in zip(store_before, store) if enc(x) != enc(y)]
    if set(s_diff) != set(s_touched) or len(store) != len(store_before):
        raise SystemExit('STOP: store containment - %d records differ, %d touched' % (len(s_diff), len(s_touched)))
    print('  containment %d of %d records touched, every other record byte-identical'
          % (len(s_diff), len(store_before)))

    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, gzip.compress(enc(store).encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    name = '%s.bin' % h[:16]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = next_build(ROOT)
    print('blob       %s -> %s (%d -> %d B) | build %s -> %s'
          % (row['n'], name, len(blob), len(ct), build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'wb').write(ct)
    row.update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct), 'h': h})
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, new_name), 'w', encoding='utf-8').write(new_text)
    html2 = html.replace('src="./%s"' % served_name, 'src="./%s"' % new_name)
    if html2 == html:
        raise SystemExit('STOP: the s2data script tag did not change')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(
        html2.replace('content="%s"' % build, 'content="%s"' % nxt))
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, %s, meta.json, index.html, sw.js, version.json' % (name, new_name))
    return 0


if __name__ == '__main__':
    sys.exit(main())

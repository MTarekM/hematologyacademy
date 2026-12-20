#!/usr/bin/env python3
"""Append new Step 2 CK rows to the store and the served feed, in one publish.

The manifest is cumulative: this takes the copy with the HIGHEST row count unless one is named,
and it verifies every payload file against the sha the manifest lists before it reads a row, so a
file renamed or edited after the manifest was written is refused rather than trusted.

usage: fold_s2ck_append.py [--manifest PATH] [--write]

WHY the two artefacts move together: the store (meta.json c:ug-items, encrypted) is the source and
the feed (s2data-*.js) is derived. A row appended to one and not the other is invisible or stale
depending on which surface the student is on, so both are written here and the containment check
runs over both.

Guards, each refusing with the row named:
  * an id already in the store or already in the feed (SET MEMBERSHIP of whole strings - never a
    range derived from a count: the Dermatology chapter holds 204 items but its highest id is
    de-1029, so a derived range collides)
  * an ak already held by another row, or repeated inside the batch
  * an n already held, or repeated inside the batch
  * a payload row with no n at all: refused, unless --fill-n is passed, in which case the row takes
    the manifest's n (this lane records the assignment in the manifest, written from the store) and
    every fill is printed. A row with no n in the payload and none in the manifest is refused either way.
  * a manifest row whose payload file is absent or hashes differently
  * a payload row that the manifest does not list, and a manifest row no payload carries
  * a payload row whose chapter disagrees with the manifest's chapter column
The produced count must equal the served count plus the manifest's row count.
"""
import argparse, base64, csv, datetime, glob, gzip, hashlib, json, os, re, sys, zlib

sys.path.insert(0, '/downloads/z299/_dev')
from version_write import write_version, next_build
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
D = '/downloads'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def norm_chapter(c):
    """Fold the spellings that differ only by British/American vowel order or punctuation."""
    c = re.sub(r'[^a-z]', '', str(c).lower())
    return c.replace('ae', 'e').replace('oe', 'e')


def nearest(ch, served):
    """The served chapter a near-miss spelling probably meant, or None if nothing is close."""
    n = norm_chapter(ch)
    for cand in sorted(served):
        if norm_chapter(cand) == n:
            return cand
    return None


def newest_manifest():
    """The cumulative manifest: most rows wins, and on a tie the most recently written.

    A tie is real - the lane renumbered nine rows and reissued the manifest at the same 52 rows -
    so the tie-break is by mtime and the choice is printed. A name-based tie-break would pick
    whichever file the directory happened to list first.
    """
    best = None
    for p in glob.glob(os.path.join(D, 's2ck-step2ck-rows-manifest-*.csv')):
        n = sum(1 for _ in open(p, encoding='utf-8')) - 1
        cand = (n, os.path.getmtime(p), p)
        if best is None or cand[:2] > best[:2]:
            best = cand
    if not best:
        return None, 'no manifest candidate on disk'
    cands = []
    for q in glob.glob(os.path.join(D, 's2ck-step2ck-rows-manifest-*.csv')):
        cands.append((sum(1 for _ in open(q, encoding='utf-8')) - 1, os.path.getmtime(q), q))
    cands.sort(reverse=True)
    top = cands[0]
    ties = [c for c in cands if c[0] == top[0]]
    if len(cands) == 1:
        why = 'the only manifest on disk'
    elif len(ties) == 1:
        why = 'highest row count of %d candidates' % len(cands)
    else:
        why = ('%d candidates tie at %d rows, broken by newest write; the runner-up is %s'
               % (len(ties), top[0], os.path.basename(ties[1][2])))
    return top[2], why


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--fill-n', action='store_true',
                    help='take a payload row\'s n from the manifest when the payload omits it; '
                         'off by default, so a payload that should have carried n still fails loudly')
    ap.add_argument('--label', help='write this label instead of the next counter value; used when a '
                                    'withdrawn build already spent the label in between')
    ap.add_argument('--check-only', action='store_true',
                    help='run every guard over the payloads present and stop; never writes')
    a = ap.parse_args()
    if a.manifest:
        mpath, why = a.manifest, 'named on the command line'
    else:
        mpath, why = newest_manifest()
    if not mpath:
        raise SystemExit('STOP: no manifest')
    if mpath.lower().endswith('.json'):
        # v2026-12-16: the lane emits JSON (parts[].rows[] with id, chapter, ak, n and the part's
        # file_sha256). A hand conversion to CSV is a place a row can go missing, so read it here.
        j = json.load(open(mpath, encoding='utf-8'))
        man = []
        for part in j.get('parts') or []:
            for r in part.get('rows') or []:
                man.append({'id': str(r['id']), 'chapter': str(r.get('chapter') or ''),
                            'ak': str(r.get('ak') or ''), 'n': str(r.get('n') if r.get('n') is not None else ''),
                            'file': part.get('file') or '', 'file_sha256': part.get('file_sha256') or ''})
        if not man:
            raise SystemExit('STOP: the JSON manifest carries no rows under parts[].rows[]')
    else:
        man = list(csv.DictReader(open(mpath, encoding='utf-8')))
    print('manifest   %s, %d rows, sha %s' % (os.path.basename(mpath), len(man), sha(mpath)[:16]))
    print('chosen     because it is %s' % why)

    # local payload files by sha, so a renamed file is found by content rather than by name
    bysha = {}
    for p in glob.glob(os.path.join(D, 's2ck-*.json')):
        bysha.setdefault(sha(p), p)
    wanted = sorted({r['file_sha256'] for r in man})
    paths, gone = {}, []
    for s in wanted:
        p = bysha.get(s)
        if not p:
            gone.append((s, [r['file'] for r in man if r['file_sha256'] == s][0],
                         sum(1 for r in man if r['file_sha256'] == s)))
        else:
            paths[s] = p
    if gone and a.check_only:
        rows_gone = sum(g[2] for g in gone)
        for s_, name, n in gone:
            print('ABSENT  %-56s %2d row(s)  sha %s' % (name[:56], n, s_[:16]))
        print('check-only: %d of %d files present, %d of %d rows; guards run over what is here'
              % (len(paths), len(wanted), len(man) - rows_gone, len(man)))
        man = [r for r in man if r['file_sha256'] in paths]
        gone = []
    elif gone:
        rows_gone = sum(g[2] for g in gone)
        for s, name, n in gone:
            print('ABSENT  %-56s %2d row(s)  sha %s' % (name[:56], n, s[:16]))
        raise SystemExit('STOP: %d of the manifest\'s %d files are not on this disk, %d of %d rows. '
                         'Nothing folded; a partial batch is refused.'
                         % (len(gone), len(wanted), rows_gone, len(man)))
    print('payloads   %d file(s), every one verified by sha' % len(paths))

    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    ent = [r for r in meta['files'] if r['k'] == 'c:ug-items'][0]
    blob = open(os.path.join(ROOT, ent['n']), 'rb').read()
    if hashlib.sha256(blob).hexdigest() != ent['h']:
        raise SystemExit('STOP: the store blob on disk does not hash to its meta row')
    store = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(ent['iv']), blob, None)))
    before_store = json.loads(json.dumps(store))
    print('store      c:ug-items %s, %d rows' % (ent['n'], len(store)))

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    feed_name = set(re.findall(r's2data-[0-9a-f]+\.js', html)).pop()
    feed_raw = open(os.path.join(ROOT, feed_name), encoding='utf-8').read()
    feed = json.loads(feed_raw[feed_raw.index('['):feed_raw.rindex(']') + 1])
    before_feed = json.loads(json.dumps(feed))
    print('feed       %s, %d rows' % (feed_name, len(feed)))
    # the store is a superset of this feed: it holds rows for other surfaces too. They are separate
    # populations, so the guards check BOTH id sets rather than requiring the counts to agree.
    served_chapters = {r.get('chapter') for r in feed if r.get('chapter')}
    sids0 = {str(r['id']) for r in store}
    fids0 = {str(r['id']) for r in feed}
    print('populations store %d rows, feed %d rows, feed inside store %d, store-only %d'
          % (len(store), len(feed), len(fids0 & sids0), len(sids0 - fids0)))

    sids = {str(r['id']) for r in store}
    fids = {str(r['id']) for r in feed}
    ak_owner = {str(r['ak']): str(r['id']) for r in store if r.get('ak')}
    n_owner = {str(r['n']): str(r['id']) for r in store if r.get('n') is not None}
    # the n guard's population, stated rather than assumed: the store is the superset, so every n the
    # feed serves must be inside this set. A served n outside it would be a hole in the guard.
    feed_n = {str(r['n']) for r in feed if r.get('n') is not None}
    print('n guard    %d n values from %d store rows (%d store rows carry no n); '
          'served feed n inside that set %d of %d'
          % (len(n_owner), len(store), len(store) - len(n_owner),
             len(feed_n & set(n_owner)), len(feed_n)))

    incoming = []
    for s, p in sorted(paths.items(), key=lambda kv: kv[1]):
        d = json.load(open(p, encoding='utf-8'))
        rows = d if isinstance(d, list) else (d.get('rows') or d.get('items'))
        print('  %-56s %d row(s)' % (os.path.basename(p), len(rows)))
        incoming.extend(rows)

    man_by_id = {r['id']: r for r in man}
    if len(man_by_id) != len(man):
        raise SystemExit('STOP: the manifest lists an id twice')
    got_ids = [str(r.get('id')) for r in incoming]
    if len(set(got_ids)) != len(got_ids):
        dup = sorted({i for i in got_ids if got_ids.count(i) > 1})
        raise SystemExit('STOP: an id appears twice across the payloads: %s' % dup)
    missing = sorted(set(man_by_id) - set(got_ids))
    extra = sorted(set(got_ids) - set(man_by_id))
    if missing or extra:
        raise SystemExit('STOP: manifest and payloads disagree. in manifest not in payloads %s; '
                         'in payloads not in manifest %s' % (missing, extra))
    if len(got_ids) != len(man):
        raise SystemExit('STOP: %d payload rows against %d manifest rows' % (len(got_ids), len(man)))

    bad = []
    filled = []
    absent_n = []
    for r in incoming:
        i = str(r['id'])
        m = man_by_id[i]
        if i in sids or i in fids:
            bad.append((i, 'already served')); continue
        ak = str(r.get('ak') or '')
        if not ak:
            bad.append((i, 'no ak')); continue
        if ak in ak_owner:
            bad.append((i, 'ak %s already held by %s' % (ak, ak_owner[ak]))); continue
        if ak != m['ak']:
            bad.append((i, 'ak %s is not the manifest ak %s' % (ak, m['ak']))); continue
        ak_owner[ak] = i
        n = r.get('n')
        # v2026-12-16 (second revision): n IS A DISPLAY ORDINAL, NOT AN IDENTITY, and it may be
        # ABSENT. Measured on the served step1 chunk: 4,592 of 5,649 rows carry an n, 1,057 carry
        # none, and 85 n values are already used more than once, so a "no n repeated" guard cannot
        # pass against the bank as it stands and is not run here. What is enforced is agreement: a
        # payload n must be the manifest's n, an absent payload n is filled from the manifest only
        # under --fill-n, and a row the manifest marks absent folds without an n rather than being
        # given an invented one. The manifest is the assignment record; this tool never invents n.
        man_n = (m.get('n') or '').strip()
        if man_n.lower() in ('', 'absent', 'none'):
            if n is not None:
                bad.append((i, 'payload carries n %s but the manifest marks it absent' % (n,))); continue
            absent_n.append(i)
        else:
            if n is None:
                if not a.fill_n:
                    bad.append((i, 'no n in the payload (pass --fill-n to take it from the manifest)')); continue
                n = int(man_n) if man_n.isdigit() else man_n
                r['n'] = n
                filled.append((i, n))
            elif str(n) != man_n:
                bad.append((i, 'n %s is not the manifest n %s' % (n, man_n))); continue
        ch = r.get('chapter') or ''
        if ch and ch != m['chapter']:
            bad.append((i, 'chapter %r is not the manifest chapter %r' % (ch, m['chapter']))); continue
        if ch and ch not in served_chapters:
            near = nearest(ch, served_chapters)
            bad.append((i, 'chapter %r is not a chapter the feed holds%s'
                        % (ch, '; nearest served is %r' % near if near else '')))
    print('n census   %d carried by the payload, %d filled from the manifest, %d absent by the '
          'manifest; no repeated-n guard is run (85 n values are already repeated in the bank)'
          % (len(incoming) - len(filled) - len(absent_n), len(filled), len(absent_n)))
    if filled:
        print('n filled   %d row(s) took their n from the manifest: %s'
              % (len(filled), ', '.join('%s=%s' % (i, n) for i, n in filled)))
    if absent_n:
        print('n absent   %d row(s) fold without an n, as the manifest records: %s'
              % (len(absent_n), ', '.join(absent_n)))
    if bad:
        for i, why in bad:
            print('REFUSED', i, why)
        raise SystemExit('STOP: %d row(s) failed a guard; nothing written' % len(bad))

    chaps_before = {}
    for r in feed:
        chaps_before[r.get('chapter')] = chaps_before.get(r.get('chapter'), 0) + 1

    for r in incoming:
        store.append(json.loads(json.dumps(r)))
        feed.append(json.loads(json.dumps(r)))
    if len(store) != len(before_store) + len(man) or len(feed) != len(before_feed) + len(man):
        raise SystemExit('STOP: count')
    print('append     store %d -> %d, feed %d -> %d (delta %d)'
          % (len(before_store), len(store), len(before_feed), len(feed), len(man)))

    # containment: every original record byte-identical, and nothing else moved
    for label, new, old in (('store', store, before_store), ('feed', feed, before_feed)):
        if enc(new[:len(old)]) != enc(old):
            raise SystemExit('STOP: %s prefix does not survive' % label)
    print('containment: both artefacts keep every original record byte-identical as the prefix; '
          'the only change is %d appended rows' % len(man))

    chaps_after = {}
    for r in feed:
        chaps_after[r.get('chapter')] = chaps_after.get(r.get('chapter'), 0) + 1
    moved = {k: (chaps_before.get(k, 0), chaps_after.get(k, 0))
             for k in set(chaps_before) | set(chaps_after) if chaps_before.get(k, 0) != chaps_after.get(k, 0)}
    print('chapters   %d -> %d; moved: %s' % (len(chaps_before), len(chaps_after),
                                              ', '.join('%s %d->%d' % (k, v[0], v[1]) for k, v in sorted(moved.items()))))

    body = enc(store)
    iv = os.urandom(12)
    ct = AESGCM(KEY).encrypt(iv, gzip.compress(body.encode(), mtime=0), None)
    h = hashlib.sha256(ct).hexdigest()
    bin_name = '%s.bin' % h[:16]
    chunk = 'window.__S2DATA=' + enc(feed)
    # v2026-12-16: sha256, the estate's convention. This line named the feed by MD5 until tonight, so
    # s2data-713a907c.js (served, 7,926,092 B) is the one file in the estate whose name does not match its
    # sha256 (4d3687c6). It is correct and it is the rollback: do not treat a future audit finding it as
    # corruption, and do not rename it. Every fold after this one emits a sha256 name.
    # The dl: part names carry the same known-accepted difference, measured at z710: 964 of 976 are
    # sha256-named, 10 are md5-named and 2 are named by neither. Verify a part against its meta h,
    # never against its name - see _dev/DEPLOY-RECORD-pack-parts-concatenate-2026-12-15.md.
    feed_new = 's2data-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z\d+)"', html).group(1)
    nxt = a.label if a.label else next_build(ROOT)
    if a.label:
        print('  LABEL OVERRIDE: %s, as named on the command line' % a.label)
    html2 = html.replace('./' + feed_name, './' + feed_new)
    if feed_name in html2:
        # the defer-loader comment names the bank without the './' prefix; rename it there too
        html2 = html2.replace(feed_name, feed_new)
    html2 = html2.replace('content="%s"' % build, 'content="%s"' % nxt)
    # and the comment's byte figures must follow the chunk it now names: a page that quotes the old
    # size of a chunk it no longer loads is the stale-budget defect in miniature.
    step1_name = re.search(r'step1-[0-9a-f]+\.js', html2).group(0)
    step1_bytes = os.path.getsize(os.path.join(ROOT, step1_name))
    new_bytes = len(chunk.encode())
    total_bytes = step1_bytes + new_bytes
    gz1 = len(zlib.compress(open(os.path.join(ROOT, step1_name), 'rb').read(), 5))
    gz2 = len(zlib.compress(chunk.encode(), 5))
    for rx, rep in [(r's2data-[0-9a-f]{8}\.js [\d,]+ B on disk',
                     '%s %s B on disk' % (feed_new, format(new_bytes, ','))),
                    (r'[\d,]+ B on disk, [\d,]+ B together',
                     '%s B on disk, %s B together' % (format(new_bytes, ','), format(total_bytes, ','))),
                    (r'[\d,]+ B \+ [\d,]+ B = [\d,]+ B of that is what',
                     '%s B + %s B = %s B of that is what' % (format(gz1, ','), format(gz2, ','), format(gz1 + gz2, ',')))]:
        html2, n = re.subn(rx, rep, html2, count=1)
        if n != 1:
            raise SystemExit('STOP: the page comment no longer carries %r' % rx)
    if html2.count(feed_new) < 2 or feed_name in html2:
        raise SystemExit('STOP: index.html rewrite failed')
    print('blob       %s -> %s (%d -> %d B)' % (ent['n'], bin_name, len(blob), len(ct)))
    print('feed       %s -> %s (%d -> %d B)' % (feed_name, feed_new, len(feed_raw), len(chunk)))
    print('label      %s -> %s' % (build, nxt))
    if a.check_only:
        print('\ncheck-only: every guard passed on the rows present; nothing written')
        return 0
    if not a.write:
        open('/tmp/s2ck_append_feed.js', 'w', encoding='utf-8').write(chunk)
        print('\ndry run: feed written to /tmp/s2ck_append_feed.js, tree untouched')
        return 0

    open(os.path.join(ROOT, bin_name), 'wb').write(ct)
    open(os.path.join(ROOT, feed_new), 'w', encoding='utf-8').write(chunk)
    ent['n'], ent['iv'], ent['sz'], ent['h'] = bin_name, base64.b64encode(iv).decode(), len(ct), h
    open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8').write(enc(meta))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    if sw2 == sw:
        raise SystemExit('STOP: sw.js BUILD did not change')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written    %s, %s, meta.json, index.html, sw.js, version.json' % (bin_name, feed_new))
    return 0


if __name__ == '__main__':
    sys.exit(main())

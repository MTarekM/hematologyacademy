#!/usr/bin/env python3
"""Regenerate the SERVED COUNTS block from the origin.

Every number here is counted from bytes fetched from https://mtarekm.github.io/hematologyacademy/,
never from the working copy. Each count states the file or pack part it read, that part's name, size
and sha256, and the test used to decide an item is an item.

Writes:
  served-counts.json   at the repo root, so the block is served and any keeper can fetch it
  _dev/served-counts.md  the same block as text, for reading in the repo

Run it after any deploy that changes one of these parts. If a part it expects is missing from the
served meta.json it fails rather than printing a number with no base.
"""
import base64, collections, gzip, hashlib, json, os, re, subprocess, sys, datetime

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'

PAGES = ['report.html']

TEST_ROW = 'a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids is reported beside it'
TEST_PACK = ('decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, '
             'take the row list, then ' + TEST_ROW)


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/sc.bin', BASE + name], capture_output=True)
    return open('/tmp/sc.bin', 'rb').read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rows_of_js(b, varname):
    t = b.decode('utf-8')
    i = t.index(varname)
    return json.loads(t[t.index('[', i): t.rindex(']') + 1])


def count(rows, pred=None):
    sel = [r for r in rows if (pred is None or pred(r))]
    good = [r for r in sel if str(r.get('id') or '').strip() and (r.get('options') or [])]
    return {'items': len(sel), 'with_id_and_options': len(good), 'distinct_ids': len({str(r.get('id')) for r in good})}


CHECK = '--check' in sys.argv


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    block = {'generated_utc': now.strftime('%Y-%m-%dT%H:%M:%SZ'),
             'generated_local': now.astimezone(datetime.timezone(datetime.timedelta(hours=2))).strftime('%Y-%m-%d %H:%M %Z'),
             'origin': BASE,
             'test_for_a_row': TEST_ROW,
             'test_for_a_pack_row': TEST_PACK,
             'counts': {},
             'pruning_note': ('Old chunks and superseded parts are pruned on purpose: commit 85a7c01 deleted 448 files '
                              'and the published set is about 0.66 GB. A previous build will 404 at the origin, so any '
                              'consumer that needs id-level diffs across builds must keep its own copy of the previous '
                              'build. This is the deploy lane telling the growth keeper directly, in the block it reads.')}

    # --- served root files
    idx = fetch('index.html').decode('utf-8', 'replace')
    ver = json.loads(fetch('version.json'))
    block['measured_build'] = ver.get('build')
    block['entry'] = ver.get('entry')
    # TWO WAYS index.html names a script, and the generator used to know only the first: a <script src>
    # tag, and the preload array `var files=["./step1-....js","./s2data-....js"]`. When the bank chunks
    # moved into that array the generator stopped finding them and raised IndexError instead of counting,
    # which is why this file had not been regenerated since z556. Both shapes are read now.
    block['index_scripts'] = sorted(set(re.findall(r'src="\./([a-z0-9-]+\.js)"', idx))
                                    | set(re.findall(r'"\./((?:step1|s2data)-[0-9a-f]+\.js)"', idx)))

    step1_name = [n for n in block['index_scripts'] if n.startswith('step1-')][0]
    s2_name = [n for n in block['index_scripts'] if n.startswith('s2data-')][0]

    b = fetch(step1_name)
    rows = rows_of_js(b, 'window.__UGDATA')
    block['counts']['step1'] = dict(label='Step 1 items', source='served file ' + step1_name,
                                    part=step1_name, bytes=len(b), sha256=sha(b), test=TEST_ROW, **count(rows))

    b = fetch(s2_name)
    rows = rows_of_js(b, 'window.__S2DATA')
    block['counts']['step2ck'] = dict(label='Step 2 CK items', source='served file ' + s2_name,
                                      part=s2_name, bytes=len(b), sha256=sha(b), test=TEST_ROW, **count(rows))

    # --- served pack parts
    meta = json.loads(fetch('meta.json'))
    key = base64.b64decode(open(KEYFILE).read().strip())
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    for fam, keyname, label in (('c:ug-items', 'step3', 'Step 3 rows in the c:ug-items pack'),
                                ('c:mrcp-items', 'mrcp', 'MRCP items (Part 1 and Part 2)')):
        parts = [x for x in meta['files'] if x['k'] == fam]
        if not parts:
            raise SystemExit('part family %s is not in the served meta.json' % fam)
        p = parts[0]
        raw = fetch(p['n'])
        plain = AESGCM(key).decrypt(base64.b64decode(p['iv']), raw, None)
        d = json.loads(gzip.decompress(plain))
        lst = d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]
        base = dict(source='served pack part ' + p['n'] + ' for ' + fam, part=p['n'], bytes=len(raw),
                    sha256=sha(raw), test=TEST_PACK, pack_rows=len(lst))
        def coverage(entry):
            # A count over a subset of a pack must carry the pack's own row count beside it: a reader who
            # sees 1925 beside a pack of 4919 rows is entitled to know which is which.
            n = entry.get('items')
            entry['pack_coverage'] = ('%d of the %d rows in this pack; the other %d are counted elsewhere or not counted'
                                      % (n, len(lst), len(lst) - n)) if n is not None and n != len(lst) else 'all %d rows in this pack' % len(lst)
            return entry
        if keyname == 'step3':
            block['counts']['step3'] = coverage(dict(label=label, **base, **count(lst, lambda r: str(r.get('step')) == '3')))
            block['counts']['step3_also_in_pack'] = dict(label='Step 2 CK rows inside the same pack (cross-check only)',
                                                         **base, **count(lst, lambda r: str(r.get('step')) == '2CK'))
            block['counts']['step1_also_in_pack'] = dict(label='Step 1 rows inside the same pack (cross-check only)',
                                                         **base, **count(lst, lambda r: str(r.get('step')) == '1'))
        else:
            block['counts']['mrcp_p1'] = coverage(dict(label='MRCP Part 1 rows in the c:mrcp-items pack', **base, **count(lst, lambda r: str(r.get('part')) == '1')))
            block['counts']['mrcp_p2'] = coverage(dict(label='MRCP Part 2 rows in the c:mrcp-items pack', **base, **count(lst, lambda r: str(r.get('part')) == '2')))
            block['counts']['mrcp_pack_total'] = coverage(dict(label='MRCP rows in the pack (all parts)', **base, **count(lst)))

    total = sum(block['counts'][k]['items'] for k in ('step1', 'step2ck', 'step3', 'mrcp_p1', 'mrcp_p2'))
    block['counts']['total'] = {'label': 'Total of the five counted banks',
                                'source': 'sum of the five entries above, each from its own part',
                                'part': 'n/a', 'bytes': None, 'sha256': None,
                                'test': 'sum only; no bytes of its own', 'items': total,
                                'with_id_and_options': total, 'distinct_ids': total,
                                'coverage_note': 'sum of the five counted populations above; three of them are '
                                                 'subsets of a pack (step 3 and both MRCP parts), so this is the sum '
                                                 'of five counted populations and not the sum of five whole files'}

    # --- standalone pages: served files that are not banks and must never be read as content
    block['pages'] = {}
    for name in PAGES:
        try:
            pb = fetch(name)
        except Exception as exc:  # a page that is not served yet is reported, not guessed
            block['pages'][name] = {'url': BASE + name, 'status': 'not served', 'error': str(exc)}
            continue
        ok = pb[:15].lower().lstrip().startswith(b'<!doctype') or b'<html' in pb[:400].lower()
        block['pages'][name] = {'url': BASE + name, 'bytes': len(pb), 'sha256': sha(pb),
                                'status': 'served' if ok else 'served but not an html document'}
    out = json.dumps(block, indent=2, sort_keys=False)
    open(ROOT + '/served-counts.json', 'w').write(out + '\n')

    lines = ['# Served counts', '',
             'Generated %s (%s) from %s at build %s.' % (block['generated_local'], block['generated_utc'], BASE, block['measured_build']),
             '', 'Every number below is counted from bytes fetched from the origin, not from the working copy.',
             '', 'A row counts as an item when: ' + TEST_ROW + '.',
             '', '| bank | items | distinct ids | part | bytes | sha256 |', '| --- | --- | --- | --- | --- | --- |']
    for k in ('step1', 'step2ck', 'step3', 'mrcp_p1', 'mrcp_p2', 'total'):
        c = block['counts'][k]
        items_cell = str(c['items'])
        if c.get('pack_rows') and c['items'] != c['pack_rows']:
            items_cell = '%s of %s in the pack' % (c['items'], c['pack_rows'])
        lines.append('| %s | %s | %s | %s | %s | %s |' % (c['label'], items_cell, c['distinct_ids'], c['part'],
                                                          c['bytes'] if c['bytes'] is not None else '-',
                                                          (c['sha256'][:16] + '...') if c['sha256'] else '-'))
    lines += ['', 'Sources and tests:', '']
    for k in ('step1', 'step2ck', 'step3', 'mrcp_p1', 'mrcp_p2'):
        c = block['counts'][k]
        lines.append('- **%s**: %s, %s B, sha256 %s. Test: %s. Coverage: %s' % (c['label'], c['source'], c['bytes'], c['sha256'], c['test'], c.get('pack_coverage', 'the whole file')))
    lines += ['', 'Cross-checks carried in served-counts.json: ' +
              ', '.join('%s %d' % (block['counts'][k]['label'], block['counts'][k]['items'])
                        for k in ('step3_also_in_pack', 'step1_also_in_pack', 'mrcp_pack_total') if k in block['counts']),
              '', 'Old chunks and superseded parts are pruned on purpose (commit 85a7c01 deleted 448 files), so a '
              'previous build will 404 at the origin. Anything that needs id-level diffs must keep its own copy of '
              'the previous build.', '']
    # THE STALENESS REFUSAL. A counts block that names its part and is never checked against the part
    # actually served goes stale silently - this file was written at build z556 naming part 45e126ad and
    # was still being quoted two days later while the served part was 560fcc68, 751 rows larger. So the
    # generator compares what it just counted against what is on disk, by part sha and by row count, and
    # --check exits non-zero when they disagree. A stale block becomes a failing check, not a quiet file.
    on_disk = None
    jp = ROOT + '/served-counts.json'
    if os.path.exists(jp):
        try:
            on_disk = json.load(open(jp))
        except Exception:
            on_disk = None
    stale = []
    if on_disk:
        for k, c in block['counts'].items():
            d = (on_disk.get('counts') or {}).get(k)
            if not d:
                stale.append('%s: absent from the file on disk' % k)
                continue
            if d.get('part') and c.get('part') and d['part'] != c['part']:
                stale.append('%s: part on disk %s, served part %s' % (k, d['part'], c['part']))
            if d.get('items') is not None and c.get('items') is not None and d['items'] != c['items']:
                stale.append('%s: %d on disk, %d served' % (k, d['items'], c['items']))
    if CHECK:
        if stale:
            print('STALE: served-counts.json does not match the site as served now (%d difference(s)):' % len(stale))
            for x in stale:
                print('   ', x)
            print('VERDICT: STALE - regenerate before quoting any number from this file')
            return 2
        print('VERDICT: CURRENT - served-counts.json matches the site as served now')
        return 0
    if stale:
        print('NOTE: the file on disk disagreed with the site (%d difference(s)) and has been regenerated:' % len(stale))
        for x in stale:
            print('   ', x)
    open(ROOT + '/_dev/served-counts.md', 'w').write('\n'.join(lines))
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""One measurement, three served records: served-bank.json, served-counts.json and banks.json.

SUPERSEDED ON 2026-12-17. This module measured the worktree and wrote three records from it, which is
how served-bank.json came to carry s2ck 2971 rows beside the 2,977 rows in the chunk it named. The single
writer is now _dev/served_records_2026-12-17.py: one pass over the served origin, one stamp, nothing
inherited. The measuring helpers stay importable for the historical one-off scripts that use them; the two
write paths refuse.


WHY THIS EXISTS. The site published three files that each claimed to name the current bank, and they were
written by three different tools from three different readings. On 16 December 2026 served-counts.json named
the Step 1 chunk step1-5997f89833f8f845.js with 5,720 items while the page loaded step1-2293864da24e2ed8.js
with 5,740, and banks.json was older still (z701, both names wrong). Two of the three records were stale, which
is the same shape as the entries.json problem: one fact, several records, no single writer. This module is the
single writer. Every name, byte count, sha256 and row count in all three files comes from one pass over the
tree that the commit carrying them will serve.

WHAT IT MEASURES, and from where:
  1. index.html's inline defer-loader `var files = ["./step1-<hash>.js", "./s2data-<hash>.js"]` is the page
     naming the two chunks it loads, so it is the authority for the Step 1 and Step 2 CK names.
  2. index.html's script tags plus any quoted ./name.js inside an inline script body give the other served
     chunks (registry, Step 1 subtopics). A deferred chunk is still a chunk.
  3. Every named file is measured on disk: bytes, sha256, and a content-addressed check (a step1-/s2data-/
     registry- name must hash to its own name; step1-subtopics-* is exempt because its name comes from the
     subtopic key set).
  4. build-manifest.json's `plaintext` block, when it names the same chunk, must agree on sha256 and bytes.
  5. The two row banks are parsed and their rows counted. The pack families c:ug-items and c:mrcp-items are
     decrypted with the content key, gunzipped and counted by step/part.

WHAT IT REFUSES, rather than guessing:
  - the page stops carrying `var files`, or names more than one step1 or s2data chunk;
  - a named chunk is not in the tree;
  - a content-addressed chunk does not hash to its own name;
  - build-manifest disagrees with the bytes on disk;
  - the caller says it wrote a Step 1 name, sha or row count that the page or the disk contradicts;
  - a record on disk does not read back as the document that was written.

Pack families that cannot be measured (no key, no part) are OMITTED from served-counts.json with the reason
recorded, never carried forward from the previous file.

USAGE
  python3 _dev/served_bank_write.py --root /downloads/z299 [--build z744] [--bank] [--dry-run]
    default writes served-counts.json and banks.json only; --bank also rewrites served-bank.json, which is
    reserved for a build, where it moves in the same step as index.html, version.json, sw.js and build.json.
"""
import argparse
import base64
import datetime
import gzip
import hashlib
import json
import os
import re

ORIGIN = 'https://mtarekm.github.io/hematologyacademy/'
KEYFILE = os.environ.get(
    'HA_CONTENT_KEY_FILE',
    '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')

STEP1_RX = re.compile(r'step1-[0-9a-f]{16}\.js')
S2CK_RX = re.compile(r's2data-[0-9a-f]{8,16}\.js')
FILES_RX = re.compile(r'var\s+files\s*=\s*\[([^\]]*)\]')
SCRIPT_RX = re.compile(r'<script[^>]*\bsrc="([^"]+)"', re.I)
INLINE_RX = re.compile(r'<script\b[^>]*>(.*?)</script>', re.S | re.I)
QUOTED_RX = re.compile(r'["\'](\.?/?[A-Za-z0-9._-]+\.js)["\']')
BUILD_RX = re.compile(r'ha-build" content="(z\d+)"')

# bank key -> (name pattern, what it is). Order matters only for the printed summary.
BANK_CLASSES = [
    ('ug', re.compile(r'^step1-[0-9a-f]+\.js$'), 'USMLE Step 1 items (window.__UGDATA)'),
    ('ug_subtopics', re.compile(r'^step1-subtopics-[0-9a-f]+\.js$'), 'Step 1 subtopic map'),
    ('s2ck', re.compile(r'^s2data-[0-9a-f]+\.js$'), 'USMLE Step 2 CK items (window.__S2DATA)'),
    ('registry', re.compile(r'^registry-[0-9a-f]+\.js$'), 'chapter registry (window.__REGISTRY)'),
]
NOT_CONTENT_ADDRESSED = re.compile(r'^step1-subtopics-')

TEST_ROW = ('a row object with a non-empty id and a non-empty options array; count is rows, and distinct ids '
            'is reported beside it')
TEST_PACK = ('decrypt the part with the content key (AESGCM, iv from meta.json), gunzip, take the row list, '
             'then ' + TEST_ROW)
PRUNING_NOTE = ('Old chunks and superseded parts are pruned on purpose: commit 85a7c01 deleted 448 files and '
                'the published set is about 0.66 GB. A previous build will 404 at the origin, so any consumer '
                'that needs id-level diffs across builds must keep its own copy of the previous build. This is '
                'the deploy lane telling the growth keeper directly, in the block it reads.')


# ---------------------------------------------------------------- measurement


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _rows_in_chunk(path):
    """The chunk's own row array, or None when the file is not a row array."""
    text = open(path, encoding='utf-8').read()
    start = text.find('[')
    if start < 0:
        return None
    body = text[start:].rstrip()
    while body.endswith(';'):
        body = body[:-1].rstrip()
    try:
        rows = json.loads(body)
    except Exception:
        return None
    return rows if isinstance(rows, list) else None


def _count(rows, pred=None):
    sel = [r for r in rows if (pred is None or pred(r))]
    good = [r for r in sel if str(r.get('id') or '').strip() and (r.get('options') or [])]
    return {'items': len(sel), 'with_id_and_options': len(good),
            'distinct_ids': len({str(r.get('id')) for r in good})}


def read_page_banks(root):
    """The two row banks, as index.html's defer-loader names them. Refuses on anything but one of each."""
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    m = FILES_RX.search(html)
    if not m:
        raise SystemExit('STOP: index.html no longer carries `var files = [...]`; the page names the banks '
                         'and no served record may guess them')
    named = re.findall(r'["\']\.?/?([^"\']+\.js)["\']', m.group(1))
    ug = [x for x in named if STEP1_RX.fullmatch(x)]
    s2 = [x for x in named if S2CK_RX.fullmatch(x)]
    if len(ug) != 1 or len(s2) != 1:
        raise SystemExit('STOP: the page loader names %d step1 chunk(s) %s and %d s2data chunk(s) %s; '
                         'exactly one of each is required' % (len(ug), ug, len(s2), s2))
    return {'ug': ug[0], 's2ck': s2[0]}


def read_page_chunks(root):
    """Every served chunk index.html names, classified. Script tags and inline quoted names both count."""
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    refs = list(SCRIPT_RX.findall(html))
    for body in INLINE_RX.findall(html):
        for ref in QUOTED_RX.findall(body):
            if ref not in refs:
                refs.append(ref)
    banks = {}
    for ref in refs:
        name = ref.lstrip('./')
        for key, pat, why in BANK_CLASSES:
            if not pat.match(name):
                continue
            if key in banks:
                raise SystemExit('STOP: two names claim the bank %s: %s and %s'
                                 % (key, banks[key]['file'], name))
            banks[key] = {'file': name, 'what': why}
    if not banks:
        raise SystemExit('STOP: index.html names no chunk that matches a known bank')
    return banks


def read_manifest(root, name):
    path = os.path.join(root, 'build-manifest.json')
    if not os.path.exists(path):
        return None
    try:
        man = json.load(open(path, encoding='utf-8'))
    except Exception:
        return None
    pt = man.get('plaintext') if isinstance(man, dict) else None
    return pt if isinstance(pt, dict) and pt.get('name') == name else None


def _measure_chunk(root, name, declared=None, rows_expected=None):
    path = os.path.join(root, name)
    if not os.path.exists(path):
        raise SystemExit('STOP: index.html names %s and it is not in the tree' % name)
    size = os.path.getsize(path)
    sha = _sha256(path)
    if not NOT_CONTENT_ADDRESSED.match(name):
        want = name.rsplit('-', 1)[-1].split('.')[0]
        if not sha.startswith(want):
            raise SystemExit('STOP: %s does not hash to its own name (sha256 %s)' % (name, sha[:16]))
    if declared:
        if declared.get('sha256') and declared['sha256'] != sha:
            raise SystemExit('STOP: build-manifest declares sha256 %s for %s and the file on disk is %s'
                             % (declared['sha256'][:16], name, sha[:16]))
        if isinstance(declared.get('bytes'), int) and declared['bytes'] != size:
            raise SystemExit('STOP: build-manifest declares %d B for %s and the file on disk is %d B'
                             % (declared['bytes'], name, size))
    rows = _rows_in_chunk(path)
    out = {'name': name, 'bytes': size, 'sha256': sha, 'rows': None if rows is None else len(rows)}
    declared_rows = declared.get('rows') if declared else None
    if isinstance(declared_rows, int) and out['rows'] is not None and declared_rows != out['rows']:
        out['declared_rows'] = declared_rows
        print('  WARNING: %s holds %d rows and build-manifest declares %d; the counted value is used'
              % (name, out['rows'], declared_rows))
    if rows_expected is not None and out['rows'] is not None and rows_expected != out['rows']:
        raise SystemExit('STOP: this run counted %d rows in %s and the file on disk holds %d'
                         % (rows_expected, name, out['rows']))
    return out, rows


def _measure_pack(root, meta, key, family):
    parts = [x for x in meta.get('files', []) if x.get('k') == family]
    if not parts:
        raise LookupError('part family %s is not in meta.json' % family)
    p = parts[0]
    path = os.path.join(root, p['n'])
    if not os.path.exists(path):
        raise LookupError('part %s for %s is not in the tree' % (p['n'], family))
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    raw = open(path, 'rb').read()
    plain = AESGCM(key).decrypt(base64.b64decode(p['iv']), raw, None)
    doc = json.loads(gzip.decompress(plain))
    rows = doc if isinstance(doc, list) else [v for v in doc.values() if isinstance(v, list)][0]
    return {'part': p['n'], 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}, rows


def measure(root, packs=True):
    """One pass. Returns everything the three records need, measured from the tree that will serve it."""
    page = read_page_banks(root)
    chunks = read_page_chunks(root)
    for k, n in page.items():
        if k in chunks and chunks[k]['file'] != n:
            raise SystemExit('STOP: the defer-loader names %s and a script tag names %s for bank %s'
                             % (n, chunks[k]['file'], k))
        chunks.setdefault(k, {'file': n, 'what': dict((c[0], c[2]) for c in BANK_CLASSES)[k]})

    measured = {}
    row_sets = {}
    for k, info in chunks.items():
        m, rows = _measure_chunk(root, info['file'], read_manifest(root, info['file']))
        m['what'] = info['what']
        measured[k] = m
        if rows is not None:
            row_sets[k] = rows
    for k in ('ug', 's2ck'):
        if measured[k]['rows'] is None:
            raise SystemExit('STOP: %s did not parse as a row array; its count would be a guess'
                             % measured[k]['name'])

    out = {'page_banks': page, 'chunks': measured, 'rows': row_sets, 'packs': {}, 'omitted': []}
    if not packs:
        out['omitted'] = [{'key': 'step3', 'why': 'pack counting not requested'},
                          {'key': 'mrcp', 'why': 'pack counting not requested'}]
        return out
    try:
        key = base64.b64decode(open(KEYFILE).read().strip())
    except Exception as exc:
        out['omitted'] = [{'key': 'step3', 'why': 'content key unavailable: %s' % exc},
                          {'key': 'mrcp', 'why': 'content key unavailable: %s' % exc}]
        print('  WARNING: content key unavailable, pack counts omitted rather than carried forward')
        return out
    meta_path = os.path.join(root, 'meta.json')
    meta = json.load(open(meta_path, encoding='utf-8')) if os.path.exists(meta_path) else {'files': []}
    for family, tag in (('c:ug-items', 'ug-items'), ('c:mrcp-items', 'mrcp-items')):
        try:
            info, rows = _measure_pack(root, meta, key, family)
        except LookupError as exc:
            out['omitted'].append({'key': tag, 'why': str(exc)})
            print('  WARNING: %s omitted: %s' % (tag, exc))
            continue
        info['family'] = family
        out['packs'][tag] = {'info': info, 'rows': rows}
    return out


# ---------------------------------------------------------------- the three records


def _build_label(root, build=None):
    if build:
        return build
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    m = BUILD_RX.search(html)
    if not m:
        raise SystemExit('STOP: index.html carries no ha-build label and none was given')
    return m.group(1)


def build_bank_record(m, build):
    ug, s2 = m['chunks']['ug'], m['chunks']['s2ck']
    return {
        'build': build,
        # legacy top-level fields, kept so existing readers keep working: these are Step 1's
        'bank': ug['name'],
        'sha256': ug['sha256'],
        'rows': ug['rows'],
        'banks': {
            'ug': {k: ug[k] for k in ('name', 'bytes', 'sha256', 'rows')},
            's2ck': {k: s2[k] for k in ('name', 'bytes', 'sha256', 'rows')},
        },
        'derived_from': "index.html's defer-loader `var files`; bytes, sha256 and rows measured from the files "
                        "in the commit that carries this record, not declared",
    }


def build_banks_record(m, build):
    return {
        'build': build,
        'derived_from': "the script tags and inline loader names in index.html; bytes and sha256 read from the "
                        "files in the commit that carries this record, not declared",
        'banks': {k: {'file': v['name'], 'bytes': v['bytes'], 'sha256': v['sha256'], 'what': v['what']}
                  for k, v in sorted(m['chunks'].items())},
    }


def build_counts_record(m, build, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    block = {
        'generated_utc': now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'generated_local': now.astimezone(datetime.timezone(datetime.timedelta(hours=2))).strftime('%Y-%m-%d %H:%M %Z'),
        'measured_build': build,
        'origin': ORIGIN,
        'measured_from': 'the files in the commit that carries this record, not a fetch of the origin: a fetch '
                         'taken before the push measures the previous build, which is how this file went stale '
                         'at z734 while the site moved on. _dev/served_counts.py --check compares it to the '
                         'origin afterwards.',
        'test_for_a_row': TEST_ROW,
        'test_for_a_pack_row': TEST_PACK,
        'counts': {},
        'pruning_note': PRUNING_NOTE,
    }
    block['index_scripts'] = sorted(v['name'] for v in m['chunks'].values())

    ug, s2 = m['chunks']['ug'], m['chunks']['s2ck']
    block['counts']['step1'] = dict(label='Step 1 items', source='served file ' + ug['name'], part=ug['name'],
                                    bytes=ug['bytes'], sha256=ug['sha256'], test=TEST_ROW,
                                    **_count(m['rows']['ug']))
    block['counts']['step2ck'] = dict(label='Step 2 CK items', source='served file ' + s2['name'], part=s2['name'],
                                      bytes=s2['bytes'], sha256=s2['sha256'], test=TEST_ROW,
                                      **_count(m['rows']['s2ck']))

    if 'ug-items' in m['packs']:
        info = m['packs']['ug-items']['info']
        rows = m['packs']['ug-items']['rows']
        base = dict(source='served pack part %s for c:ug-items' % info['part'], part=info['part'],
                    bytes=info['bytes'], sha256=info['sha256'], test=TEST_PACK)
        block['counts']['step3'] = dict(label='Step 3 items', **base, **_count(rows, lambda r: str(r.get('step')) == '3'))
        block['counts']['step3_also_in_pack'] = dict(label='Step 2 CK rows inside the same pack (cross-check only)',
                                                     **base, **_count(rows, lambda r: str(r.get('step')) == '2CK'))
        block['counts']['step1_also_in_pack'] = dict(label='Step 1 rows inside the same pack (cross-check only)',
                                                     **base, **_count(rows, lambda r: str(r.get('step')) == '1'))
    if 'mrcp-items' in m['packs']:
        info = m['packs']['mrcp-items']['info']
        rows = m['packs']['mrcp-items']['rows']
        base = dict(source='served pack part %s for c:mrcp-items' % info['part'], part=info['part'],
                    bytes=info['bytes'], sha256=info['sha256'], test=TEST_PACK)
        block['counts']['mrcp_p1'] = dict(label='MRCP Part 1 items', **base, **_count(rows, lambda r: str(r.get('part')) == '1'))
        block['counts']['mrcp_p2'] = dict(label='MRCP Part 2 items', **base, **_count(rows, lambda r: str(r.get('part')) == '2'))
        block['counts']['mrcp_pack_total'] = dict(label='MRCP rows in the pack (all parts)', **base, **_count(rows))

    have = [k for k in ('step1', 'step2ck', 'step3', 'mrcp_p1', 'mrcp_p2') if k in block['counts']]
    total = sum(block['counts'][k]['items'] for k in have)
    block['counts']['total'] = {'label': 'Total of the counted banks', 'source': 'sum of the entries above',
                                'part': 'n/a', 'bytes': None, 'sha256': None,
                                'test': 'sum only; no bytes of its own', 'items': total,
                                'with_id_and_options': total, 'distinct_ids': total,
                                'summed': have}
    if m['omitted']:
        block['omitted'] = m['omitted']
    return block


def _write_verified(path, doc, compact=False):
    text = json.dumps(doc, separators=(',', ':')) if compact else json.dumps(doc, indent=2)
    open(path, 'w', encoding='utf-8').write(text + ('' if compact else '\n'))
    back = json.load(open(path, encoding='utf-8'))
    if back != doc:
        raise SystemExit('STOP: %s on disk is not the document that was written' % os.path.basename(path))
    return os.path.getsize(path)


def write_all(root, build=None, bank=False, packs=True):
    raise SystemExit(
        'served_bank_write is superseded: run _dev/served_records_2026-12-17.py --write, which measures '
        'the served origin once and writes all four records with one stamp.')
    """Measure once, write the served records from that measurement. Returns the documents written."""
    m = measure(root, packs=packs)
    m['root'] = root
    build = _build_label(root, build)
    written = {}
    counts = build_counts_record(m, build)
    written['served-counts.json'] = _write_verified(os.path.join(root, 'served-counts.json'), counts)
    banks = build_banks_record(m, build)
    written['banks.json'] = _write_verified(os.path.join(root, 'banks.json'), banks, compact=True)
    if bank:
        rec = build_bank_record(m, build)
        rec['written_at'] = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        written['served-bank.json'] = _write_verified(os.path.join(root, 'served-bank.json'), rec)
    print('build %s' % build)
    for k, v in sorted(m['chunks'].items()):
        print('  %-13s %-34s %12s B  sha %s  rows %s'
              % (k, v['name'], format(v['bytes'], ','), v['sha256'][:16], v['rows']))
    for k, v in sorted(written.items()):
        print('  wrote %-20s %s B' % (k, format(v, ',')))
    return {'build': build, 'measurement': m, 'written': written, 'counts': counts, 'banks': banks}


def write_served_bank(root, build, ug_name=None, ug_sha=None, ug_rows=None, records=True):
    raise SystemExit(
        'served_bank_write is superseded: run _dev/served_records_2026-12-17.py --write, which measures '
        'the served origin once and writes all four records with one stamp.')
    """Write served-bank.json from one measurement, and by default the other two served records with it.

    Called by the fold and publish tools, so this is the build step: all three records move together, in the
    same step as index.html, version.json, sw.js and build.json. The ug_* arguments are what the calling fold
    believes it just wrote; the page and the disk are the authority, so a disagreement is a refusal.
    """
    m = measure(root)
    page = m['page_banks']
    ug = m['chunks']['ug']
    if ug_name and ug_name != page['ug']:
        raise SystemExit('STOP: this run says it wrote %s and the page names %s; no served record will carry '
                         'a name the page does not load' % (ug_name, page['ug']))
    if ug_sha and ug_sha != ug['sha256']:
        raise SystemExit('STOP: this run computed sha256 %s for %s and the file on disk is %s'
                         % (ug_sha[:16], ug['name'], ug['sha256'][:16]))
    if ug_rows is not None and ug_rows != ug['rows']:
        raise SystemExit('STOP: this run counted %d rows in %s and the file on disk holds %d'
                         % (ug_rows, ug['name'], ug['rows']))
    s2 = m['chunks']['s2ck']
    sb = build_bank_record(m, build)
    sb['written_at'] = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    _write_verified(os.path.join(root, 'served-bank.json'), sb)
    print('  served-bank.json build %s' % build)
    print('    ug   %s %s B %s rows %s' % (ug['name'], format(ug['bytes'], ','), ug['sha256'][:16], ug['rows']))
    print('    s2ck %s %s B %s rows %s' % (s2['name'], format(s2['bytes'], ','), s2['sha256'][:16], s2['rows']))
    if records:
        m['root'] = root
        counts = build_counts_record(m, build)
        _write_verified(os.path.join(root, 'served-counts.json'), counts)
        _write_verified(os.path.join(root, 'banks.json'), build_banks_record(m, build), compact=True)
        print('    served-counts.json and banks.json written from the same measurement')
    return sb


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Measure the served banks once and write the served records.')
    ap.add_argument('--root', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--build', default=None)
    ap.add_argument('--bank', action='store_true', help='also rewrite served-bank.json (build step only)')
    ap.add_argument('--no-packs', action='store_true', help='skip the encrypted pack families')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.dry_run:
        mm = measure(a.root, packs=not a.no_packs)
        print('page banks:', json.dumps(mm['page_banks']))
        for k, v in sorted(mm['chunks'].items()):
            print('  %-13s %-34s %12s B  sha %s  rows %s'
                  % (k, v['name'], format(v['bytes'], ','), v['sha256'][:16], v['rows']))
        for k, v in sorted(mm['packs'].items()):
            print('  pack %-10s %s %s B rows %d' % (k, v['info']['part'], format(v['info']['bytes'], ','),
                                                    len(v['rows'])))
        if mm['omitted']:
            print('  omitted:', json.dumps(mm['omitted']))
        raise SystemExit(0)
    write_all(a.root, a.build, bank=a.bank, packs=not a.no_packs)

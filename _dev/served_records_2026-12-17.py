#!/usr/bin/env python3
"""One pass over the served origin that writes every served record, with one stamp.

Three records were written by three paths on three schedules, and on 2026-12-17 all three disagreed with
the origin at the same time and in three different directions:

  served-bank.json  stamped build z871 and measured_build z871, carrying s2ck rows 2971 while the chunk
                    it named in the same object held 2,977 rows. The writer updated file, bytes and sha
                    from index.html and never recounted rows, so the count was inherited and then
                    stamped with the current build: a record asserting a measurement nobody made.
  served-counts.json  not regenerated since z867, naming s2data-717b7242b1b31c28.js at 8,073,449 B and
                    pack part 2675993752aa4ebe.bin at 2,969,635 B, neither of which the origin served.
  meta.json         stamped measured_build z857 while its own file list had changed at z871.

Repairing those three files repairs today. This repairs the structure: one tool, one pass, one stamp.
Everything written here is measured in this pass - a byte count from the bytes fetched, a sha256 from
those bytes, a row count from those bytes, a build from the origin's own version.json - or it is
refused. Nothing is inherited, because a stamp, a size, a sha and a file name are all measurements.

Refusals (exit 1, nothing written):
  - the origin's version.json has no usable build, or index.html does not name exactly one file of each
    kind the records describe;
  - any part in the served meta.json does not answer 200, or answers with a length that disagrees with
    the size the loader was given;
  - a pack part the counts read does not match the sha256 the loader was given, or will not decrypt;
  - a chunk will not parse into rows, or a count comes out zero.

usage:
  served_records_2026-12-17.py            # dry run: measure, print, write nothing
  served_records_2026-12-17.py --write    # measure and write the four records
"""
import argparse, base64, datetime, gzip, hashlib, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
KEYFILE = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
PAGES = ['report.html']

TEST_ROW = ('a row object with a non-empty id and a non-empty options array; count is rows, and distinct '
            'ids is reported beside it')
TEST_PACK = ('decrypt the part with the content key (AESGCM, iv from the served meta.json), gunzip, take '
             'the row list, then ' + TEST_ROW)

# What each page-named file is. Labels only: every number beside them is measured in this pass.
BANKS = [
    ('registry', r'registry-[0-9a-f]{16}\.js', 'chapter registry (window.__REGISTRY)', None),
    ('s2ck', r's2data-[0-9a-f]{16}\.js', 'USMLE Step 2 CK items (window.__S2DATA)', 'window.__S2DATA'),
    ('ug', r'step1-[0-9a-f]{16}\.js', 'USMLE Step 1 items (window.__UGDATA)', 'window.__UGDATA'),
    ('ug_subtopics', r'step1-subtopics-[0-9a-f]{8}\.js', 'Step 1 subtopic map', None),
]


def die(msg):
    print('served_records: ' + msg, file=sys.stderr)
    raise SystemExit(1)


def local_path(path):
    return os.path.join(ROOT, path.split('?')[0].lstrip('./'))


def fetch(path, attempts=3):
    """Bytes from the origin, retried on a transport error. A 404 is an answer, not a retry.

    With --source local the same bytes come from the BUILT TREE on disk instead, which is what a pass
    that runs before a push must read: the origin still serves the previous build at that moment, so an
    origin pass before a push measures the old chunk and stamps it with the new build - the exact fault
    that made served-bank.json describe z906 while z908 was served. One measurement, one source, named.
    """
    if SOURCE == 'local':
        f = local_path(path)
        if not os.path.exists(f):
            die('the built tree has no %s (--source local)' % path)
        with open(f, 'rb') as fh:
            return fh.read()
    last = None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(BASE + path, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            raise SystemExit('served_records: the origin answered %d for %s' % (e.code, path))
        except Exception as e:  # transport, not an answer
            last = e
            time.sleep(1 + i)
    die('could not fetch %s: %s' % (path, last))


def head(path, attempts=5):
    """(status, content-length) for one origin file. A HEAD that cannot be read is a refusal.

    A 5xx is retried: the CDN answers 503 when a sweep asks for a thousand parts at once, and two parts
    did exactly that on the first run of this tool while answering 200 on every manual retry. Retrying
    keeps that apart from a real fault - a 404 is returned at once, and a 5xx that survives every attempt
    is refused rather than reported as missing, because 'could not verify' is not 'not served'.
    """
    if SOURCE == 'local':
        f = local_path(path)
        return (200, str(os.path.getsize(f))) if os.path.exists(f) else (404, None)
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(BASE + path, method='HEAD')
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.headers.get('Content-Length')
        except urllib.error.HTTPError as e:
            if e.code < 500:
                return e.code, None
            last = 'HTTP %d' % e.code
            time.sleep(1.0 + 2 * i)
        except Exception as e:
            last = e
            time.sleep(0.5 + i)
    die('could not HEAD %s after %d attempts: %s' % (path, attempts, last))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rows_of_js(b, varname, name):
    t = b.decode('utf-8')
    try:
        i = t.index(varname)
        return json.loads(t[t.index('[', i): t.rindex(']') + 1])
    except Exception as e:
        die('%s does not parse into a row list: %s' % (name, e))


def count(rows, pred=None):
    sel = [r for r in rows if (pred is None or pred(r))]
    good = [r for r in sel if str(r.get('id') or '').strip() and (r.get('options') or [])]
    return {'items': len(sel), 'with_id_and_options': len(good),
            'distinct_ids': len({str(r.get('id')) for r in good})}


ap = argparse.ArgumentParser()
ap.add_argument('--write', action='store_true')
ap.add_argument('--source', choices=('origin', 'local'), default='origin',
                help="where the bytes are measured. 'origin' (default) is a pass over what is served now. "
                     "'local' reads the built tree on disk, which is the only correct source for a pass that "
                     "runs BEFORE a push: the origin at that moment still serves the previous build, so an "
                     "origin pass would measure the old chunk and stamp it with the new build.")
ap.add_argument('--build', default=None,
                help='the build label these records will SHIP in; defaults to the origin build. The records\'\n                     build field must equal the build that serves them, so a pass that runs before a push\n                     names the build the push will create, and measured_from_build keeps the provenance of\n                     the bytes. Two records of one fact with nothing comparing them is what drifted today.')
a = ap.parse_args()
SOURCE = a.source

ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

# --- one pass: the origin's own account of itself ------------------------------------------------
ver = json.loads(fetch('version.json'))
build = ver.get('build')
if not isinstance(build, str) or not build.strip():
    die('the origin version.json has no usable build: %r' % (ver,))
idx = fetch('index.html').decode('utf-8', 'replace')

# WHAT THE PAGE LOADS, not every name the document prints. The size comment beside the loader also names a
# chunk, and on 2026-12-17 09:47 it still named the previous one while the loader named the new one: scanning
# the whole document for a chunk name therefore saw two served chunks and refused. A name in the comment is a
# claim about a file, not a reference the page fetches, so the reference set is the loader array plus the
# script tags, and nothing else.
_load = re.search(r'var files = \[([^\]]*)\]', idx)
_load_seg = _load.group(1) if _load else ''
_src_seg = ' '.join(re.findall(r'src="\./([a-z0-9.\-]+\.js)"', idx))
REFS = _load_seg + ' ' + _src_seg
if not _load_seg:
    die('index.html carries no loader file list')

names = {}
for key, pat, what, var in BANKS:
    found = sorted(set(re.findall(pat, REFS)))
    if len(found) != 1:
        die('index.html names %d %s file(s): %s' % (len(found), key, found))
    names[key] = found[0]

# --- the chunks the page names: bytes, sha256 and rows, all from the fetched bytes ----------------
measured = {}
for key, pat, what, var in BANKS:
    b = fetch(names[key])
    m = {'file': names[key], 'bytes': len(b), 'sha256': sha(b), 'what': what}
    if var:
        c = count(rows_of_js(b, var, names[key]))
        if c['with_id_and_options'] == 0:
            die('%s parses but holds no row with an id and options' % names[key])
        m['rows'] = c['with_id_and_options']
        m['array_rows'] = c['items']
        m['distinct_ids'] = c['distinct_ids']
    measured[key] = m

# --- the served meta.json: every part it names must answer, at the size the loader was given ------
meta = json.loads(fetch('meta.json'))
files = meta.get('files')
if not isinstance(files, list) or not files:
    die('the served meta.json has no file list')

def check_part(f):
    st, ln = head(f['n'])
    return f['n'], st, ln, f.get('sz')

with ThreadPoolExecutor(max_workers=6) as ex:
    results = list(ex.map(check_part, files))

missing = [(n, s) for n, s, ln, sz in results if s != 200 and s is not None]
if missing:
    die('%d of %d parts in the served meta.json do not answer 200: %s'
        % (len(missing), len(files), ', '.join('%s (%s)' % (n, s) for n, s in missing[:10])))
nolength = [n for n, s, ln, sz in results if ln is None]
if nolength:
    die('%d of %d parts answered without a Content-Length, so their size could not be measured: %s'
        % (len(nolength), len(files), ', '.join(nolength[:10])))
wrong = [(n, int(ln), sz) for n, s, ln, sz in results if sz is not None and int(ln) != int(sz)]
if wrong:
    die('%d of %d parts answer at a size that disagrees with the meta.json the loader reads: %s'
        % (len(wrong), len(files),
           ', '.join('%s serves %d, meta says %s' % (n, ln, sz) for n, ln, sz in wrong[:10])))

# --- the pack parts the counts read: sha256 against the loader's value, then decrypt --------------
key_bytes = base64.b64decode(open(KEYFILE).read().strip())
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

packs = {}
for fam, label in (('c:ug-items', 'c:ug-items'), ('c:mrcp-items', 'c:mrcp-items')):
    parts = [x for x in files if x.get('k') == fam]
    if len(parts) != 1:
        die('%d parts carry %s in the served meta.json: %s' % (len(parts), fam, [p['n'] for p in parts]))
    p = parts[0]
    raw = fetch(p['n'])
    if p.get('h') and sha(raw) != p['h']:
        die('%s answers with sha256 %s, the loader was given %s' % (p['n'], sha(raw)[:16], str(p['h'])[:16]))
    try:
        plain = AESGCM(key_bytes).decrypt(base64.b64decode(p['iv']), raw, None)
        d = json.loads(gzip.decompress(plain))
    except Exception as e:
        die('%s will not decrypt with the content key: %s' % (p['n'], e))
    lst = d if isinstance(d, list) else [v for v in d.values() if isinstance(v, list)][0]
    if not lst:
        die('%s decrypts to an empty row list' % p['n'])
    packs[fam] = {'part': p['n'], 'bytes': len(raw), 'sha256': sha(raw), 'rows': len(lst)}

# --- served-counts.json, counted from the bytes fetched above ------------------------------------
counts = {}
for key, label in (('ug', 'Step 1 items'), ('s2ck', 'Step 2 CK items')):
    m = measured[key]
    counts['step1' if key == 'ug' else 'step2ck'] = dict(
        label=label, source='served file ' + m['file'], part=m['file'], bytes=m['bytes'],
        sha256=m['sha256'], test=TEST_ROW, items=m['array_rows'],
        with_id_and_options=m['rows'], distinct_ids=m['distinct_ids'])

ugpack = packs['c:ug-items']
def coverage(entry, pack_rows):
    n = entry.get('items')
    entry['pack_coverage'] = ('%d of the %d rows in this pack; the other %d are counted elsewhere or not counted'
                              % (n, pack_rows, pack_rows - n)) if n != pack_rows else 'all %d rows in this pack' % pack_rows
    return entry

ug_rows = json.loads(gzip.decompress(AESGCM(key_bytes).decrypt(
    base64.b64decode([x for x in files if x['k'] == 'c:ug-items'][0]['iv']),
    fetch(ugpack['part']), None)))
ug_list = ug_rows if isinstance(ug_rows, list) else [v for v in ug_rows.values() if isinstance(v, list)][0]
base = dict(source='served pack part %s for c:ug-items' % ugpack['part'], part=ugpack['part'],
            bytes=ugpack['bytes'], sha256=ugpack['sha256'], test=TEST_PACK, pack_rows=len(ug_list))
counts['step3'] = coverage(dict(label='Step 3 rows in the c:ug-items pack', **base,
                                **count(ug_list, lambda r: str(r.get('step')) == '3')), len(ug_list))
counts['step3_also_in_pack'] = dict(label='Step 2 CK rows inside the same pack (cross-check only)', **base,
                                    **count(ug_list, lambda r: str(r.get('step')) == '2CK'))
counts['step1_also_in_pack'] = dict(label='Step 1 rows inside the same pack (cross-check only)', **base,
                                    **count(ug_list, lambda r: str(r.get('step')) == '1'))

mrcp = packs['c:mrcp-items']
mp = [x for x in files if x['k'] == 'c:mrcp-items'][0]
mrows = json.loads(gzip.decompress(AESGCM(key_bytes).decrypt(base64.b64decode(mp['iv']), fetch(mrcp['part']), None)))
mlist = mrows if isinstance(mrows, list) else [v for v in mrows.values() if isinstance(v, list)][0]
mbase = dict(source='served pack part %s for c:mrcp-items' % mrcp['part'], part=mrcp['part'],
             bytes=mrcp['bytes'], sha256=mrcp['sha256'], test=TEST_PACK, pack_rows=len(mlist))
counts['mrcp_p1'] = coverage(dict(label='MRCP Part 1 rows in the c:mrcp-items pack', **mbase,
                                  **count(mlist, lambda r: str(r.get('part')) == '1')), len(mlist))
counts['mrcp_p2'] = coverage(dict(label='MRCP Part 2 rows in the c:mrcp-items pack', **mbase,
                                  **count(mlist, lambda r: str(r.get('part')) == '2')), len(mlist))
counts['mrcp_pack_total'] = coverage(dict(label='MRCP rows in the pack (all parts)', **mbase,
                                          **count(mlist)), len(mlist))

total = sum(counts[k]['items'] for k in ('step1', 'step2ck', 'step3', 'mrcp_p1', 'mrcp_p2'))
counts['total'] = {'label': 'Total of the five counted banks',
                   'source': 'sum of the five entries above, each from its own part',
                   'part': 'n/a', 'bytes': None, 'sha256': None,
                   'test': 'sum only; no bytes of its own', 'items': total,
                   'with_id_and_options': total, 'distinct_ids': total,
                   'coverage_note': ('sum of the five counted populations above; three of them are subsets '
                                     'of a pack (step 3 and both MRCP parts), so this is the sum of five '
                                     'counted populations and not the sum of five whole files')}

pages = {}
for name in PAGES:
    try:
        pb = fetch(name)
    except SystemExit:
        pages[name] = {'url': BASE + name, 'status': 'not served'}
        continue
    ok = pb[:15].lower().lstrip().startswith(b'<!doctype') or b'<html' in pb[:400].lower()
    pages[name] = {'url': BASE + name, 'bytes': len(pb), 'sha256': sha(pb),
                   'status': 'served' if ok else 'served but not an html document'}

# --- the four records, one stamp -----------------------------------------------------------------
# TWO NAMES, TWO FACTS. `build` is the build that carries these records, and must equal the build serving
# them, which is what a reader compares against version.json. `measured_from_build` is the build whose bytes
# were fetched and counted. On 2026-12-17 served-bank.json read z874 while version.json read z876 and neither
# file could say which publish was live; the pair had no check comparing them.
ship_build = a.build or build
stamp = {'build': ship_build, 'measured_from_build': build, 'written_at': ts}
derived = ('one pass over %s at build %s: bytes, sha256 and row counts measured from the fetched bytes, '
           'file names taken from the served index.html and meta.json, nothing inherited' % (BASE, build))

meta_out = {
    'v': meta.get('v', 4),
    'files': files,
    'build': ship_build,
    'measured_from_build': build,
    'measured_at': ts,
    'verified_against': BASE,
    'verified_utc': ts,
    'verified_entries': len(files),
    'verified_note': ('every entry above answered 200 at the origin at this length; the two pack parts the '
                      'counts read also matched the sha256 recorded here'),
}

banks_out = {
    'build': build,
    'derived_from': derived,
    'banks': {k: {'file': v['file'], 'bytes': v['bytes'], 'sha256': v['sha256'], 'what': v['what']}
              for k, v in measured.items()},
    'build': ship_build,
    'measured_from_build': build,
    'written_at': ts,
}

served_bank_out = {
    'build': build,
    'bank': measured['ug']['file'],
    'sha256': measured['ug']['sha256'],
    'rows': measured['ug']['rows'],
    'banks': {k: {'name': measured[k]['file'], 'bytes': measured[k]['bytes'],
                  'sha256': measured[k]['sha256'], 'rows': measured[k]['rows'],
                  'distinct_ids': measured[k]['distinct_ids']} for k in ('ug', 's2ck')},
    'test_for_a_row': TEST_ROW,
    'derived_from': derived,
    'build': ship_build,
    'measured_from_build': build,
    'written_at': ts,
}

counts_out = {
    'generated_utc': ts,
    'generated_local': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime('%Y-%m-%d %H:%M UTC+02:00'),
    'origin': BASE,
    'test_for_a_row': TEST_ROW,
    'test_for_a_pack_row': TEST_PACK,
    'counts': counts,
    'pruning_note': ('Old chunks and superseded parts are pruned on purpose: commit 85a7c01 deleted 448 files '
                     'and the published set is about 0.66 GB. A previous build will 404 at the origin, so any '
                     'consumer that needs id-level diffs across builds must keep its own copy of the previous '
                     'build.'),
    'build': ship_build,
    'measured_from_build': build,
    'written_at': ts,
    'entry': ver.get('entry'),
    'index_scripts': sorted(set(re.findall(r'src="\./([a-z0-9-]+\.js)"', idx))
                            | set(re.findall(r'"\./((?:step1|s2data|step1-subtopics)-[0-9a-f]+\.js)"', _load_seg))),
    'pages': pages,
}

summary = {
    'build': ship_build, 'measured_from_build': build, 'written_at': ts,
    'chunks': {k: {kk: v[kk] for kk in ('file', 'bytes', 'sha256', 'rows', 'distinct_ids') if kk in v}
               for k, v in measured.items()},
    'packs': packs,
    'parts_verified': '%d of %d answered 200 at the recorded size' % (len(files), len(files)),
    'counts': {k: {'items': v['items'], 'distinct_ids': v['distinct_ids'], 'part': v['part']}
               for k, v in counts.items() if k != 'total'},
    'total': total,
}
print(json.dumps(summary, indent=1))

if not a.write:
    print('dry run: nothing written')
    raise SystemExit(0)

def record_text(name, rec):
    """The served byte shape each record already has, so a regeneration is a stamp change and not a reflow.

    meta.json is fetched by every page load and is one compact line per part: written with indent=1 it grew
    from 154,316 B to 184,879 B (+30,563 B, +19.8%) for the same content, which is a cost on the student's
    page. served-counts.json was indent=2. A record is a document with a shape, not just a dict.
    """
    if name == 'meta.json':
        files_txt = ','.join(json.dumps(f, ensure_ascii=False, separators=(',', ':')) for f in rec['files'])
        tail = ''.join(',%s:%s' % (json.dumps(k), json.dumps(v, ensure_ascii=False))
                       for k, v in rec.items() if k not in ('v', 'files'))
        return '{"v":%s,"files":[%s]%s}\n' % (json.dumps(rec['v']), files_txt, tail)
    if name == 'served-counts.json':
        return json.dumps(rec, ensure_ascii=False, indent=2) + '\n'
    return json.dumps(rec, ensure_ascii=False, indent=1) + '\n'


for name, rec in (('meta.json', meta_out), ('banks.json', banks_out),
                  ('served-bank.json', served_bank_out), ('served-counts.json', counts_out)):
    text = record_text(name, rec)
    if json.loads(text) != rec:
        die('%s does not read back as the document that was written' % name)
    with open(os.path.join(ROOT, name), 'w', encoding='utf-8') as fh:
        fh.write(text)
    print('written %s (%d B)' % (name, len(text.encode('utf-8'))))

# --- the record must describe the page it ships with ---------------------------------------------
# Runs after the write, against the files on disk, and reads the page rather than a variable: the page
# on disk is the last word. Three records today named something other than what was served, each time
# because a value was captured before the thing it described existed. If this fails, the records were
# written and the exit code is 1 - so the caller must not commit them.
if a.write:
    page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    named = sorted(set(re.findall(r'step1-[0-9a-f]{16}\.js', page)))
    bank = json.load(open(os.path.join(ROOT, 'served-bank.json'), encoding='utf-8'))
    counts = json.load(open(os.path.join(ROOT, 'served-counts.json'), encoding='utf-8'))
    rec_name = bank.get('bank')
    rec_bytes = bank.get('banks', {}).get('ug', {}).get('bytes')
    rec_sha = bank.get('banks', {}).get('ug', {}).get('sha256')
    disk = open(os.path.join(ROOT, rec_name or ''), 'rb').read() if rec_name else b''
    print('ASSERT page names        %s' % (named,))
    print('ASSERT record names      %s at %s B sha %s' % (rec_name, rec_bytes, (rec_sha or '')[:16]))
    ok = (named == [rec_name] and len(disk) == rec_bytes
          and hashlib.sha256(disk).hexdigest() == rec_sha
          and counts.get('counts', {}).get('step1', {}).get('part') == rec_name)
    print('ASSERT record == page on name, size, sha and the counts record: %s' % ('PASS' if ok else 'FAIL'))
    if not ok:
        raise SystemExit('served_records: the records do not describe the page on disk; do not commit them')

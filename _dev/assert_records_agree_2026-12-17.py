#!/usr/bin/env python3
"""One assertion that the served records and the served page are the same story.

The records are now written by one tool in one pass (_dev/served_records_2026-12-17.py), so this check
exists to catch the next thing that writes one of them by another path. It reads the served page, the
served meta.json and the four records, and fails naming the disagreement when:

  - the four records do not carry one identical measured_build (they drifted on three schedules today:
    one stamped current with a carried-forward count, one not regenerated for four builds, one stamped
    older than the list it stamps);
  - the file set the records name is not the file set the served page names, in either direction;
  - a named file does not answer 200, or answers at a size or sha256 the records do not claim;
  - a row count in a record disagrees with the rows in the bytes that file serves now (served-bank said
    s2ck 2971 against 2,977 in the chunk it named);
  - a pack part a count was taken from is not in the served meta.json.

A record stamped with the build that measured it, shipped by a later build, is the honest case: the
stamp says which build was measured, and the file set assertion proves the bytes did not move between.
So the stamp is required to agree across the records, not with the served version.json, and the pair is
printed. Everything else is required to agree with the origin.

usage:
  assert_records_agree_2026-12-17.py            # read the records from the worktree
  assert_records_agree_2026-12-17.py --origin   # read the records from the origin (post-deploy)
"""
import argparse, hashlib, json, re, sys, urllib.error, urllib.request

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
RECORDS = ['meta.json', 'banks.json', 'served-bank.json', 'served-counts.json']
BANK_PATS = {'registry': r'registry-[0-9a-f]{16}\.js', 's2ck': r's2data-[0-9a-f]{16}\.js',
             'ug': r'step1-[0-9a-f]{16}\.js', 'ug_subtopics': r'step1-subtopics-[0-9a-f]{8}\.js'}


def fetch(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=180) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        return None if e.code == 404 else (_ for _ in ()).throw(SystemExit(
            'assert_records: the origin answered %d for %s' % (e.code, path)))
    except Exception as e:
        raise SystemExit('assert_records: could not fetch %s: %s' % (path, e))


ap = argparse.ArgumentParser()
ap.add_argument('--origin', action='store_true')
a = ap.parse_args()

fails = []
passes = []
def fail(msg):
    fails.append(msg)
    print('FAIL ' + msg)

def ok(msg):
    passes.append(msg)
    print('ok   ' + msg)

idx = (fetch('index.html').decode('utf-8', 'replace') if a.origin
       else open(ROOT + '/index.html', encoding='utf-8').read())
ver = json.loads(fetch('version.json'))
served_build = ver.get('build')
page_banks = {}
for key, pat in BANK_PATS.items():
    found = sorted(set(re.findall(pat, idx)))
    if len(found) != 1:
        fail('the served index.html names %d %s file(s): %s' % (len(found), key, found))
    else:
        page_banks[key] = found[0]
served_meta = json.loads(fetch('meta.json'))
meta_parts = {f['n'] for f in served_meta.get('files', [])}

recs = {}
for name in RECORDS:
    raw = fetch(name) if a.origin else open(ROOT + '/' + name, 'rb').read()
    if raw is None:
        fail('%s does not answer at the origin' % name)
        continue
    try:
        recs[name] = json.loads(raw)
    except Exception as e:
        fail('%s does not parse: %s' % (name, e))
    else:
        ok('%s read from %s' % (name, 'the origin' if a.origin else 'the worktree'))

# 1. one stamp, and it must be the build that serves these records. The page is read from the same source
# as the records - worktree before a push, origin with --origin - so the pair is always comparable.
page_build = served_build if a.origin else json.load(open(ROOT + '/version.json', encoding='utf-8')).get('build')
stamps = {n: r.get('build') for n, r in recs.items()}
if len(set(stamps.values())) != 1 or not list(stamps.values())[0]:
    fail('the records do not carry one build: %s' % stamps)
elif list(stamps.values())[0] != page_build:
    fail('the records name build %s; the page names %s' % (list(stamps.values())[0], page_build))
else:
    ok('one build on all %d records and it is the page\'s: %s' % (len(stamps), page_build))
measured = {n: r.get('measured_from_build') for n, r in recs.items()}
if len(set(measured.values())) != 1 or not list(measured.values())[0]:
    fail('the records do not carry one measured_from_build: %s' % measured)
else:
    ok('one measured_from_build on all %d records: %s' % (len(measured), list(measured.values())[0]))

# 2. the file set, both directions
named = {}
if 'banks.json' in recs:
    named['banks.json'] = {v['file'] for v in recs['banks.json'].get('banks', {}).values()}
if 'served-bank.json' in recs:
    sb = recs['served-bank.json']
    named['served-bank.json'] = {v['name'] for v in sb.get('banks', {}).values()}
if 'served-counts.json' in recs:
    named['served-counts.json'] = {v['part'] for v in recs['served-counts.json'].get('counts', {}).values()
                                   if v.get('part') not in (None, 'n/a')}
want = set(page_banks.values())
row_banks = {page_banks['ug'], page_banks['s2ck']}
# What each record is required to cover. A record is not wrong for covering less than the page - 
# served-bank.json is about the two row banks - but every file it names must be one the origin serves,
# either as a page script or as a part in the served meta.json, and the row banks must be covered.
required = {'banks.json': want, 'served-bank.json': row_banks, 'served-counts.json': row_banks}
for name, got in named.items():
    unserved = {f for f in got if f not in want and f not in meta_parts}
    if unserved:
        fail('%s names %d file(s) the origin does not serve as a page script or a meta.json part: %s'
             % (name, len(unserved), sorted(unserved)))
    uncovered = required.get(name, set()) - got
    if uncovered:
        fail('%s does not cover %s' % (name, sorted(uncovered)))
    if not unserved and not uncovered:
        ok('%s names %d files, every one served, and covers the %d it must'
           % (name, len(got), len(required.get(name, set()))))
if 'meta.json' in recs:
    rec_parts = {f['n'] for f in recs['meta.json'].get('files', [])}
    if rec_parts != meta_parts:
        fail('meta.json names %d parts, the served meta.json names %d; extra %s, missing %s'
             % (len(rec_parts), len(meta_parts), sorted(rec_parts - meta_parts)[:5], sorted(meta_parts - rec_parts)[:5]))
    else:
        ok('meta.json names the same %d parts the served meta.json names' % len(rec_parts))
for name in ('served-counts.json',):
    for k, v in recs.get(name, {}).get('counts', {}).items():
        p = v.get('part')
        if p and p not in ('n/a',) and p not in want and p not in meta_parts:
            fail('%s count %s was taken from %s, which is neither a page script nor in the served meta.json'
                 % (name, k, p))

# 3. sizes, shas and rows measured now against what the records claim
def measure(path):
    b = fetch(path)
    return None if b is None else (len(b), hashlib.sha256(b).hexdigest())

claims = {}
for k, f in page_banks.items():
    claims.setdefault(f, []).append(('banks.json', k))
if 'banks.json' in recs:
    for k, v in recs['banks.json'].get('banks', {}).items():
        if v['file'] != page_banks.get(k):
            fail('banks.json bank %s names %s, the page names %s' % (k, v['file'], page_banks.get(k)))
        m = measure(v['file'])
        if m is None:
            fail('banks.json names %s, which the origin does not serve' % v['file'])
        elif (m[0], m[1]) != (v['bytes'], v['sha256']):
            fail('banks.json says %s is %d B sha %s; the origin serves %d B sha %s'
                 % (v['file'], v['bytes'], str(v['sha256'])[:16], m[0], m[1][:16]))
        else:
            ok('banks.json %s: %d B sha %s measured at the origin' % (k, m[0], m[1][:16]))
if 'served-bank.json' in recs:
    for k, v in recs['served-bank.json'].get('banks', {}).items():
        m = measure(v['name'])
        if m is None:
            fail('served-bank.json names %s, which the origin does not serve' % v['name'])
        elif (m[0], m[1]) != (v['bytes'], v['sha256']):
            fail('served-bank.json says %s is %d B sha %s; the origin serves %d B sha %s'
                 % (v['name'], v['bytes'], str(v['sha256'])[:16], m[0], m[1][:16]))
        else:
            ok('served-bank.json %s: %d B sha %s measured at the origin' % (k, m[0], m[1][:16]))
    # rows: the count must match the bytes the file serves now
    for k, v in recs['served-bank.json'].get('banks', {}).items():
        b = fetch(v['name'])
        t = b.decode('utf-8')
        var = 'window.__UGDATA' if k == 'ug' else 'window.__S2DATA'
        rows = json.loads(t[t.index('[', t.index(var)): t.rindex(']') + 1])
        good = [r for r in rows if str(r.get('id') or '').strip() and (r.get('options') or [])]
        if v.get('rows') != len(good):
            fail('served-bank.json says %s has %s rows; the bytes it names hold %d'
                 % (k, v.get('rows'), len(good)))
        else:
            ok('served-bank.json %s: %d rows counted in the bytes it names' % (k, len(good)))

# 4. the counts record against the served meta.json parts
if 'served-counts.json' in recs:
    for k, v in recs['served-counts.json'].get('counts', {}).items():
        p = v.get('part')
        if p in meta_parts:
            m = measure(p)
            if m is None:
                fail('served-counts.json count %s names %s, which does not answer' % (k, p))
            elif (m[0], m[1]) != (v['bytes'], v['sha256']):
                fail('served-counts.json says %s is %d B sha %s; the origin serves %d B sha %s'
                     % (p, v['bytes'], str(v['sha256'])[:16], m[0], m[1][:16]))
            else:
                ok('served-counts.json %s: part %s %d B sha %s measured at the origin' % (k, p, m[0], m[1][:16]))

print()

# 5. the page comment's figures are claims about the files it names. A byte count printed beside a file
# has the same standing as a file name: on 2026-12-17 the comment still printed 8,073,449 B for a chunk
# the origin served at 8,073,347 B, one build after it had been verified exact.
import subprocess
cblock = re.search(r'Sizes measured from the served files.*?gzip-compressed\.', idx, re.S)
if not cblock:
    fail('the served index.html carries no bank size comment to check')
else:
    ctext = cblock.group(0)
    loader = re.search(r'var files = \[([^\]]+)\]', idx)
    load_names = [x.strip().strip('"\'').lstrip('./') for x in loader.group(1).split(',') if x.strip()] if loader else []
    # The comment no longer names files - each file is named once, in the loader - so the figures are
    # matched to the loader's chunks by position: Step 1 chunk first, Step 2 CK chunk second.
    pairs = [(n, b, g) for n, (b, g) in zip(load_names,
             re.findall(r'(?:chunk) ([\d,]+) B, ([\d,]+) B gzipped', ctext))]
    if not pairs:
        fail('the page comment prints no file figures')
    disk = gz = 0
    for name, b_txt, g_txt in pairs:
        if load_names and name not in load_names:
            fail('the page comment prints %s, which the loader does not load (%s)' % (name, load_names))
        b = fetch(name)
        if b is None:
            fail('the page comment prints %s, which the origin does not serve' % name)
            continue
        r = subprocess.run(['curl', '-s', '--compressed', '-o', '/dev/null', '-w', '%{size_download}',
                            BASE + name], capture_output=True, text=True)
        served_gz = int(r.stdout or 0)
        claimed_b, claimed_gz = int(b_txt.replace(',', '')), int(g_txt.replace(',', ''))
        disk += len(b)
        gz += served_gz
        if claimed_b != len(b):
            fail('the page comment prints %s at %s B; the origin serves %d B' % (name, b_txt, len(b)))
        elif claimed_gz != served_gz:
            fail('the page comment prints %s at %s B gzipped; the origin sends %d B' % (name, g_txt, served_gz))
        else:
            ok('page comment %s: %s B and %s B gzipped, both measured at the origin' % (name, b_txt, g_txt))
    tot = re.search(r'Together ([\d,]+) B on disk and ([\d,]+) B as the browser downloads', ctext)
    if not tot:
        fail('the page comment prints no total')
    elif (int(tot.group(1).replace(',', '')), int(tot.group(2).replace(',', ''))) != (disk, gz):
        fail('the page comment prints totals %s B / %s B; the origin measures %d B / %d B'
             % (tot.group(1), tot.group(2), disk, gz))
    else:
        ok('page comment totals %s B on disk and %s B gzipped, both measured at the origin'
           % (tot.group(1), tot.group(2)))

# 6. the service worker's build stamp. sw.js states its own rule in its header - BUILD is baked in at
# publish and must equal the build in version.json - and it had drifted three builds (z871 against z873).
sw = fetch('sw.js')
if sw is None:
    fail('sw.js does not answer at the origin')
else:
    m2 = re.search(rb"const BUILD = '([^']*)';", sw)
    if not m2:
        fail('sw.js carries no const BUILD')
    elif m2.group(1).decode() != served_build:
        fail('sw.js says BUILD %s; version.json says %s' % (m2.group(1).decode(), served_build))
    else:
        ok('sw.js BUILD %s matches version.json' % served_build)

print()
if fails:
    print('assert_records: %d disagreement(s)' % len(fails))
    raise SystemExit(1)
print('assert_records: the served records and the served page agree (%d checks passed)' % len(passes))
raise SystemExit(0)

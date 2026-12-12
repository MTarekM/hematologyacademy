#!/usr/bin/env python3
"""Write the struct fields the strip removed and nothing else: ch on every row that lacks it.

A strip list names the fields it removes AND the fields the writer is responsible for writing back.
This build is the write-back for ch (derived from chapter, which every row carries), and it fails if
any row it writes would leave ch or sec absent.

usage: repair_ch_2026-12-12.py [--write]
"""
import collections, hashlib, json, os, re, datetime
ROOT = '/downloads/z299'
WRITE = '--write' in __import__('sys').argv

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
served_name = names.pop()
raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
print('served chunk %s, items %d' % (served_name, len(items)))
missing = [x for x in items if not x.get('ch')]
print('rows without ch: %d' % len(missing))
nochap = [x['id'] for x in missing if not x.get('chapter')]
if nochap:
    raise SystemExit('REFUSING: %d rows have no chapter to derive ch from: %s' % (len(nochap), nochap[:5]))
for x in missing:
    x['ch'] = x['chapter']
bad = [x['id'] for x in missing if not x.get('ch') or not x.get('sec')]
if bad:
    raise SystemExit('REFUSING: rows this build writes would still lack ch or sec: %s' % bad[:5])
print('set ch on %d rows; every one of them carries sec too' % len(missing))
print('after: rows without ch %d, rows without sec %d' % (sum(1 for x in items if not x.get('ch')), sum(1 for x in items if not x.get('sec'))))
print('ch == chapter on %d of %d' % (sum(1 for x in items if x.get('ch') == x.get('chapter')), len(items)))

body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
chunk = 'window.__UGDATA=' + body
name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
ch_count = collections.Counter(x.get('chapter') for x in items)
mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
reg = {'generated_by': 'dev/repair_ch_2026-12-12.py', 'items': len(items),
       'banks': {'ug': {'bank': name, 'items': len(items),
                        'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                        'packed_by': 'dev/repair_ch_2026-12-12.py'}}}
regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
nxtbuild = 'z%d' % (int(build[1:]) + 1)
oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname).replace('content="%s"' % build, 'content="%s"' % nxtbuild)
assert name in html2 and served_name not in html2 and build not in html2
sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxtbuild)
assert sw2 != sw
entry = re.search(r'name="ha-entry" content="([^"]+)"', html).group(1)
print('build %s -> %s | chunk %s -> %s | registry %s -> %s | entry %s' % (build, nxtbuild, served_name, name, oldreg[0], regname, entry))
if not WRITE:
    print('dry run'); raise SystemExit(0)
open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
# version.json carries build, at AND entry: the entry field is read by other lanes' gates, so a
# shape change here is a change to a contract, not a tidy-up
json.dump({'build': nxtbuild, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
json.dump({'build': nxtbuild, 'entry': entry, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
print('written %s, %s, index.html, sw.js, version.json (build+entry+at), build.json' % (name, regname))

#!/usr/bin/env python3
"""Write the build stamps in index.html from version.json, so they cannot lag the build.

The page carries meta name="ha-build" and meta name="ha-entry". The entry chunk reads ha-build
into the fingerprint it uses as the namespace on persisted state, so a stale value is a record
asserting a build that is not the one being served. It was typed by hand until 2026-12-17 and
lagged five builds; this writes it instead.

Fails loudly and exits non-zero, changing nothing, if version.json cannot be read, if either key
is missing, or if either meta tag is absent from index.html. A silent skip is the failure mode
this script exists to remove.
"""
import json, re, sys

ROOT = '/downloads/z299'
IDX = ROOT + '/index.html'
VER = ROOT + '/version.json'

def die(msg):
    print('stamp_build_meta: ' + msg, file=sys.stderr)
    raise SystemExit(1)

try:
    ver = json.load(open(VER, encoding='utf-8'))
except Exception as e:
    die('cannot read %s: %s' % (VER, e))
build = ver.get('build')
entry = ver.get('entry')
if not isinstance(build, str) or not build.strip():
    die('version.json has no usable "build"')
if not isinstance(entry, str) or not entry.strip():
    die('version.json has no usable "entry"')

try:
    html = open(IDX, encoding='utf-8').read()
except Exception as e:
    die('cannot read %s: %s' % (IDX, e))

wrote = {}
for name, want in (('ha-build', build), ('ha-entry', './' + entry.lstrip('./'))):
    # A real tag only: the document also contains JS selectors and a regex literal that spell
    # meta name="ha-build", so the tag must be preceded by a '>' or by a line start. Since 18 December
    # the two stamps sit on their own lines, so the tag follows a newline rather than </script>, and a
    # lookbehind of '>' alone silently stopped matching - which is what this tool exists to prevent.
    pat = re.compile(r'(?:(?<=>)|(?<=\n))(<meta\s+name="%s"\s+content=")([^"]*)(")' % re.escape(name))
    hits = pat.findall(html)
    if len(hits) != 1:
        die('expected exactly one meta name="%s" in index.html, found %d' % (name, len(hits)))
    old = hits[0][1]
    html = pat.sub(lambda m: m.group(1) + want + m.group(3), html, count=1)
    wrote[name] = {'was': old, 'now': want}

out = open(IDX, 'w', encoding='utf-8')
out.write(html)
out.close()

# sw.js states the same contract in its own header - "BUILD is baked in at publish and must equal the
# build in version.json" - and it had drifted three builds behind (z871 while version.json said z873),
# which is the same defect as the page comment and the records: a stamp written by its own path on its
# own schedule. One stamping tool writes both.
SW = ROOT + '/sw.js'
try:
    sw = open(SW, encoding='utf-8').read()
except Exception as e:
    die('cannot read %s: %s' % (SW, e))
swpat = re.compile(r"(const BUILD = ')([^']*)(';)")
hits = swpat.findall(sw)
if len(hits) != 1:
    die('expected exactly one const BUILD in sw.js, found %d' % len(hits))
was = hits[0][1]
sw = swpat.sub(lambda m: m.group(1) + build + m.group(3), sw, count=1)
open(SW, 'w', encoding='utf-8').write(sw)
print(json.dumps({'sw_js_bytes': len(sw.encode('utf-8')), 'sw_BUILD': {'was': was, 'now': build}}, indent=1))
print(json.dumps({'index_html_bytes': len(html.encode('utf-8')), 'wrote': wrote, 'version': ver}, indent=1))

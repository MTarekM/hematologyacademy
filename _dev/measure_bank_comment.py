#!/usr/bin/env python3
"""Rewrite the USMLE bank size comment in index.html from bytes fetched from the origin.

The comment used to be typed by hand, which is why it once carried the previous chunk's size
next to the current chunk's name. This reads the two file names the page actually loads out of
the loader line, fetches each one from the served site with gzip accepted, and writes the sizes
it measured in the same run. Idempotent: run it after any deploy that changes either bank.
"""
import json, re, subprocess, sys, datetime

ROOT = '/downloads/z299'
ORIGIN = 'https://mtarekm.github.io/hematologyacademy/'
IDX = ROOT + '/index.html'

def fetch(name):
    url = ORIGIN + name.lstrip('./')
    # %{size_download} is the transferred (gzip) bytes; the file on disk is the decoded body.
    r = subprocess.run(['curl', '-s', '--compressed', '-o', '/tmp/_bank_probe.bin',
                        '-w', '%{size_download} %{http_code}', url],
                       capture_output=True, text=True)
    sent, code = r.stdout.split()
    body = open('/tmp/_bank_probe.bin', 'rb').read()
    import hashlib
    return {'name': name.lstrip('./'), 'bytes': len(body), 'gzip': int(sent),
            'sha256': hashlib.sha256(body).hexdigest(), 'http': int(code)}

html = open(IDX, encoding='utf-8').read()
m = re.search(r'var files = \[([^\]]+)\]', html)
if not m:
    raise SystemExit('loader file list not found in index.html')
names = [x.strip().strip('"\'') for x in m.group(1).split(',') if x.strip()]
if len(names) != 2:
    raise SystemExit('expected two bank files in the loader, found %d' % len(names))
rows = [fetch(n) for n in names]
for r in rows:
    if r['http'] != 200 or r['bytes'] < 1000:
        raise SystemExit('fetch failed for %s: http %s, %d B' % (r['name'], r['http'], r['bytes']))
total = sum(r['bytes'] for r in rows)
gztotal = sum(r['gzip'] for r in rows)
# The stamp names the build that SERVED these bytes, so it comes from the origin, not from the worktree:
# a comment written before a push with the worktree's next build would claim a measurement of a build that
# had not served yet. The figures are measured from the served files either way; the stamp says which build.
subprocess.run(['curl', '-s', '--max-time', '60', '-o', '/tmp/_bank_ver.json', ORIGIN + 'version.json'],
               capture_output=True, text=True)
try:
    build = json.load(open('/tmp/_bank_ver.json', encoding='utf-8')).get('build')
except Exception as e:
    raise SystemExit('cannot read the origin version.json: %s' % e)
if not build:
    raise SystemExit('the origin version.json has no build; refusing to stamp the comment')
stamp = datetime.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')
# NO FILENAMES IN THE COMMENT. A page that names a hashed file twice is a grep trap: on 2026-12-17 the
# loader named step1-13d9a490 and this comment still named step1-6b380b4f, both 19 MB with the same row
# count, so a lane grepping for the first match picked the stale name and could not tell. Each file is
# named exactly once, in the place that loads it; the build-to-file mapping lives in served-bank.json,
# which is the record that exists for it. The sizes stay, labelled by which chunk they belong to, in the
# loader's order.
# NO NUMBERS IN THE COMMENT (main, 2026-12-17 10:49). A size printed in a comment is a second copy of a
# fact that has a home: served-bank.json carries every chunk's byte count and sha256, and it is asserted.
# The copy in this comment went stale by 26 bytes within one build (z880 printed 19,031,430 B for the Step 1
# chunk; the served chunk at z885 is 19,031,456 B) and a stale number reads exactly like a right one. So the
# comment keeps the build it was last checked at and the two banks' labels, and nothing a build can measure.
new = ('     Bank sizes are not printed here. A number in a comment is a second copy of a fact that has a home\n'
       '     in served-bank.json, which carries every chunk byte count and sha256 and is asserted; this copy went\n'
       '     stale by 26 bytes within one build. Last checked against the served files at build %s (%s).\n'
       % (build, stamp))
pat = re.compile(r'     Sizes measured from the served files[^\n]*\n     Step 1 chunk[^\n]*\n     Together [^\n]*\n     These are the two banks[^\n]*\n')
if not pat.search(html):
    raise SystemExit('comment block not found; refusing to guess its shape')
out = pat.sub(lambda _: new, html, count=1)
if out != html:
    open(IDX, 'w', encoding='utf-8').write(out)
print(json.dumps({'changed': out != html, 'rows': rows, 'total': total, 'gzip_total': gztotal,
                  'build': build}, indent=1))

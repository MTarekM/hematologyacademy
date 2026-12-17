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
build = json.load(open(ROOT + '/version.json'))['build']
stamp = datetime.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')
new = ('     Sizes measured from the served files by _dev/measure_bank_comment.py at %s (build %s):\n'
       '     %s %s B, %s B gzipped; %s %s B, %s B gzipped.\n'
       '     Together %s B on disk and %s B as the browser downloads them, gzip-compressed.\n'
       % (stamp, build, rows[0]['name'], format(rows[0]['bytes'], ','), format(rows[0]['gzip'], ','),
          rows[1]['name'], format(rows[1]['bytes'], ','), format(rows[1]['gzip'], ','),
          format(total, ','), format(gztotal, ',')))
pat = re.compile(r'     Sizes measured from the served files[^\n]*\n     [^\n]*gzipped\.\n     Together [^\n]*\n')
if not pat.search(html):
    raise SystemExit('comment block not found; refusing to guess its shape')
out = pat.sub(lambda _: new, html, count=1)
if out != html:
    open(IDX, 'w', encoding='utf-8').write(out)
print(json.dumps({'changed': out != html, 'rows': rows, 'total': total, 'gzip_total': gztotal,
                  'build': build}, indent=1))

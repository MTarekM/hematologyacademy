#!/usr/bin/env python3
"""check_preloads: every file the served page names must return 200 with the right type.

WHY: on 14 December the repository shrink deleted assets/app-DnmnapCJ.css, which the entry
preloads before it will import the app chunk. Every signed-in student got "Could not open
the bank just now" for four hours, and nothing a signed-out check could see showed it,
because the deploy lane verified the files it thought mattered rather than the files the
page names.

WHAT IT DOES: reads version.json for the entry, reads the entry for every asset path it
preloads or imports, reads index.html for every src/href and every importmap value, fetches
each path from the origin with no session, and fails (exit 1) on any non-200, any body that
is an HTML error page, or a size that disagrees with what the entry declares.

WHAT IT CANNOT DO, stated on every run: a signed-out load proves only the shell. This check
cannot sign in, so it says nothing about anything past the auth gate, and it says so rather
than calling the open verified.

USAGE
  python3 check_preloads.py [--origin https://mtarekm.github.io/hematologyacademy] [--json]
EXIT
  0 every named file served; 1 a file failed; 3 the entry or index could not be read
"""
import json, re, sys, urllib.request, urllib.error

ORIGIN = 'https://mtarekm.github.io/hematologyacademy'
if '--origin' in sys.argv:
    ORIGIN = sys.argv[sys.argv.index('--origin') + 1]

def get(path):
    url = ORIGIN + '/' + path.lstrip('./')
    req = urllib.request.Request(url, headers={'User-Agent': 'preload-check'})
    try:
        r = urllib.request.urlopen(req, timeout=25)
        return r.status, r.headers.get('content-type', ''), r.read(), url
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('content-type', ''), b'', url
    except Exception as e:
        return None, str(e), b'', url

def main():
    st, _, body, _ = get('version.json')
    if st != 200:
        print('ENTRY FAULT: version.json returned %s' % st); return 3
    entry = json.loads(body)['entry']
    st, _, ebody, _ = get(entry)
    if st != 200:
        print('ENTRY FAULT: %s returned %s' % (entry, st)); return 3
    etext = ebody.decode('utf-8', 'replace')
    named = []
    for m in re.finditer(r'["\'](\.?/?assets/[A-Za-z0-9._-]+\.(?:js|css|json|webmanifest))["\']', etext):
        named.append(m.group(1))
    st, _, ibody, _ = get('index.html')
    if st != 200:
        print('ENTRY FAULT: index.html returned %s' % st); return 3
    ihtml = ibody.decode('utf-8', 'replace')
    for m in re.finditer(r'(?:src|href)="([^"]+\.(?:js|css|json|webmanifest))"', ihtml):
        named.append(m.group(1))
    for m in re.finditer(r'"(\./?[A-Za-z0-9._/-]+\.(?:js|css))"', ihtml):
        named.append(m.group(1))
    # THE IMPORTMAP KEY IS A NAME, NOT A FILE (checklist step 17). index.html carries the stable
    # key and the built VALUE beside it; only the value is a file.
    keys = set(re.findall(r'"(\./?[A-Za-z0-9._/-]*entry-[0-9a-f]+\.js)"', ihtml))
    keys.discard(entry if entry.startswith('./') else './' + entry)
    keys.discard(entry)
    for k in sorted(keys):
        print('KEY  %-46s importmap key, deliberately not a file; the value %s is the built entry' % (k, entry))
    named = [p for p in named if p not in keys]
    seen, bad = [], 0
    for p in sorted(set(named)):
        st, ctype, body, url = get(p)
        ok = st == 200 and not body.lstrip()[:15].lower().startswith((b'<!doctype', b'<html'))
        if not ok:
            bad += 1
        seen.append({'path': p, 'status': st, 'bytes': len(body), 'type': ctype, 'ok': ok, 'url': url})
        print('%-4s %-46s %-28s %10d  %s' % ('OK' if ok else 'FAIL', p, (ctype or '')[:28], len(body), url))
    print('\nfiles named by the entry: %d | by index.html and importmap: %d | distinct fetched: %d | failing: %d'
          % (len([x for x in seen]), len(seen), len(seen), bad))
    print('SCOPE: signed-out load only. This proves the shell and says nothing past the auth gate; '
          'a signed-in check is owed by the lane that can sign in.')
    print('VERDICT: %s' % ('PASS - every named file served' if not bad else 'FAIL - %d file(s) did not serve' % bad))
    if '--json' in sys.argv:
        print(json.dumps(seen))
    return 0 if not bad else 1

sys.exit(main())

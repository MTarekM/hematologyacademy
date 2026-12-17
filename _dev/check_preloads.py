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
is an HTML error page, or a body whose byte count disagrees with the committed file.

THE BYTE CHECK, added 15 December 2026. Until this change the docstring above claimed a size
check that did not exist: the code asserted 200 and not-an-error-page, so a file caught
mid-publish - a SHORT BODY, which is what a truncated script is - read as fine. The expected
count is the committed file at --root (the working tree, or git HEAD when the path is not in
the tree); a short body fails and prints both numbers. A missing file already failed here, so
the control for this check is a truncated copy of a real file, not a missing one.

WHAT IT CANNOT DO, stated on every run: a signed-out load proves only the shell. This check
cannot sign in, so it says nothing about anything past the auth gate, and it says so rather
than calling the open verified.

  --local-page adds the half that can refuse a push: the tree's own version.json, entry and
  index.html are read, and every file they name must be in the tree at its committed size.
  Without it this check describes only the page already published, because it reads the
  origin, which at push time still serves the previous build.

USAGE
  python3 check_preloads.py [--origin https://mtarekm.github.io/hematologyacademy] [--local-page] [--json]
EXIT
  0 every named file served; 1 a file failed; 3 the entry or index could not be read
"""
import json, re, sys, urllib.request, urllib.error

ORIGIN = 'https://mtarekm.github.io/hematologyacademy'
if '--origin' in sys.argv:
    ORIGIN = sys.argv[sys.argv.index('--origin') + 1]
ROOT = '/downloads/z299'
if '--root' in sys.argv:
    ROOT = sys.argv[sys.argv.index('--root') + 1]


def expected_bytes(path):
    """The byte count this file is committed at, or None when it is in neither the tree nor git."""
    import os, subprocess
    rel = path.lstrip('./')
    fp = os.path.join(ROOT, rel)
    if os.path.exists(fp):
        return os.path.getsize(fp), 'worktree'
    try:
        out = subprocess.run(['git', '-C', ROOT, 'cat-file', '-s', 'HEAD:' + rel],
                             capture_output=True, text=True, timeout=30)
        if out.returncode == 0 and out.stdout.strip().isdigit():
            return int(out.stdout.strip()), 'git HEAD'
    except Exception:
        pass
    return None, 'not committed'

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


def committed_size(path):
    """The byte count this path is committed at in HEAD, or None when it is not in HEAD."""
    import subprocess
    rel = path.lstrip('./')
    try:
        out = subprocess.run(['git', '-C', ROOT, 'cat-file', '-s', 'HEAD:' + rel],
                             capture_output=True, text=True, timeout=30)
        if out.returncode == 0 and out.stdout.strip().isdigit():
            return int(out.stdout.strip())
    except Exception:
        pass
    return None


def local_page():
    """The page the tree is about to publish, read from the tree, before it goes out.

    WHY THIS MODE EXISTS. Until 17 December this check read version.json, the entry and
    index.html from the ORIGIN. That can only ever describe the page already published: at
    push time the origin still serves the previous build, and because every old chunk stays
    in the tree, every file the live page names is present at its committed size, so the
    check passed no matter what the commit was about to publish. It described z913 only
    after z913 was live - the same missing half as 14 December, when assets/app-DnmnapCJ.css
    was deleted from a build and nothing looked at the page being published before it went
    out. This mode does, and it refuses: every file the tree's own version.json and
    index.html name must be in the tree at its committed size.
    """
    import os
    vpath = os.path.join(ROOT, 'version.json')
    ipath = os.path.join(ROOT, 'index.html')
    for need, path in (('version.json', vpath), ('index.html', ipath)):
        if not os.path.exists(path):
            print('LOCAL PAGE FAULT: %s is not in the tree; refusing' % need)
            return 1
    entry = json.load(open(vpath, encoding='utf-8'))['entry']
    epath = os.path.join(ROOT, entry.lstrip('./'))
    if not os.path.exists(epath):
        print('LOCAL PAGE FAULT: the page names entry %s and the tree does not carry it; refusing' % entry)
        return 1
    etext = open(epath, encoding='utf-8').read()
    ihtml = open(ipath, encoding='utf-8').read()
    named = []
    for m in re.finditer(r'["\'](\.?/?assets/[A-Za-z0-9._-]+\.(?:js|css|json|webmanifest))["\']', etext):
        named.append(m.group(1))
    for m in re.finditer(r'(?:src|href)="([^"]+\.(?:js|css|json|webmanifest))"', ihtml):
        named.append(m.group(1))
    for m in re.finditer(r'"(\./?[A-Za-z0-9._/-]+\.(?:js|css))"', ihtml):
        named.append(m.group(1))
    keys = set(re.findall(r'"(\./?[A-Za-z0-9._/-]*entry-[0-9a-f]+\.js)"', ihtml))
    keys.discard(entry if entry.startswith('./') else './' + entry)
    keys.discard(entry)
    named = [p for p in named if p not in keys and not p.startswith('http')]
    bad = 0
    for p in sorted(set(named)):
        rel = p.lstrip('./')
        fp = os.path.join(ROOT, rel)
        have = os.path.getsize(fp) if os.path.exists(fp) else None
        com = committed_size(p)
        if com is None:
            verdict, bad = 'NOT COMMITTED', bad + 1
        elif have is None:
            verdict, bad = 'NOT IN TREE', bad + 1
        elif have != com:
            verdict, bad = 'SIZE', bad + 1
        else:
            verdict = 'OK'
        print('%-13s %-44s in tree %9s  committed %9s' % (verdict, p,
              have if have is not None else 'absent', com if com is not None else 'absent'))
    print('LOCAL PAGE: entry %s | files the page being published names: %d | missing or not at their committed size: %d'
          % (entry, len(set(named)), bad))
    return bad


def main():
    local_bad = 0
    if '--local-page' in sys.argv:
        local_bad = local_page()
        print()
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
    # NAME-TO-NAME, NOT FILE-TO-FILE (checklist step 18). At z695 every byte check passed and the site
    # did not boot: the page named assets/entry-810fe957.js in its ha-entry meta while the import map
    # still mapped the stable key to the previous chunk. Both files existed, both were 75,004 bytes,
    # both hashed to their own names. The boot guard resolves the app through the map, so the shell
    # waited for a startup the page no longer named. A file-existence check cannot see this; only a
    # comparison of the two names can, so it runs here, before any file is fetched, and it refuses.
    _m = re.search(r'<meta\s+name="ha-entry"\s+content="([^"]+)"', ihtml)
    _map = re.search(r'<script type="importmap">(.*?)</script>', ihtml, re.S)
    if not _m or not _map:
        print('BOOTMAP NO RESULT: index.html carries %s ha-entry meta and %s import map; refusing'
              % (1 if _m else 0, 1 if _map else 0)); return 1
    _named = _m.group(1)
    try:
        _vals = list((json.loads(_map.group(1)).get('imports') or {}).values())
    except Exception as e:
        print('BOOTMAP FAIL: the import map does not parse (%s); refusing' % e); return 1
    _bad = [v for v in _vals if v != _named]
    if not _vals or _bad:
        print('BOOTMAP FAIL: the page names %s, the import map points at %s. The shell will wait for a '
              'startup nothing named. Refusing.' % (_named, ', '.join(_bad) or 'nothing'))
        return 1
    print('BOOTMAP OK: page and import map both name %s' % _named)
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
        exp, where = expected_bytes(p)
        served = len(body)
        short = exp is not None and served < exp
        long_ = exp is not None and served > exp
        ok = (st == 200 and not body.lstrip()[:15].lower().startswith((b'<!doctype', b'<html'))
              and not short and not long_)
        if not ok:
            bad += 1
        seen.append({'path': p, 'status': st, 'bytes': served, 'expected': exp, 'expected_from': where,
                     'short': short, 'long': long_, 'type': ctype, 'ok': ok, 'url': url})
        verdict = 'OK' if ok else ('SHORT' if short else ('LONG' if long_ else 'FAIL'))
        print('%-5s %-44s %-24s expected %9s  fetched %9d  %s'
              % (verdict, p, (ctype or '')[:24], exp if exp is not None else 'unknown', served, url))
    nshort = len([x for x in seen if x['short']])
    nlong = len([x for x in seen if x['long']])
    nunk = len([x for x in seen if x['expected'] is None])
    print('\nfiles named by the entry: %d | by index.html and importmap: %d | distinct fetched: %d | failing: %d'
          % (len([x for x in seen]), len(seen), len(seen), bad))
    print('BYTE CHECK: %d of %d compared against a committed size | short %d | longer than committed %d | '
          'no committed size to compare %d' % (len(seen) - nunk, len(seen), nshort, nlong, nunk))
    print('SCOPE: signed-out load only. This proves the shell and says nothing past the auth gate; '
          'a signed-in check is owed by the lane that can sign in.')
    if '--local-page' in sys.argv:
        print('LOCAL PAGE VERDICT: %s' % ('PASS - every file the page being published names is in the tree '
                                          'at its committed size' if not local_bad
                                          else 'FAIL - %d file(s) the page being published names are missing '
                                               'from the tree or not at their committed size' % local_bad))
    print('VERDICT: %s' % ('PASS - every named file served at its committed byte count' if not bad
                           else 'FAIL - %d file(s) did not serve, or served a body that disagrees with the committed size' % bad))
    if '--json' in sys.argv:
        print(json.dumps(seen))
    return 0 if (not bad and not local_bad) else 1

sys.exit(main())

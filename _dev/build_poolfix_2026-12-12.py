#!/usr/bin/env python3
"""Mint the image-bank answer fix: one app chunk and one entry, as a consistent pair.

What changes, and nothing else:
  assets/<new app>.js     the served app-263df911.js with (1) the stray second
                          window.__poolExtra assignment deleted so the one that reads the row's
                          real answer stands, and (2) __sbaG's title regex no longer stopping at
                          an apostrophe inside the title
  assets/<new entry>.js   the served entry chunk, rewritten to import the new app chunk
  index.html              meta ha-entry and meta ha-build only; the startup handler is untouched
  version.json/build.json/sw.js  the entry and the build label, in line

usage: build_poolfix_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, subprocess, sys

ROOT = '/downloads/z299'
SERVED_APP = 'app-263df911.js'
SERVED_ENTRY = 'index-6f38ad90.js'
OLD_BUILD = 'z312'
NEW_BUILD = 'z313'
OLD_REGEX = b"/title for this image is '([^']+)'/"
NEW_REGEX = b"/title for this image is '(.+?)'(?=[.,;:]|\\s|$)/"
WRITE = '--write' in sys.argv


def md5(b):
    return hashlib.md5(b).hexdigest()


def brace_end(d, start):
    """End offset (exclusive) of the arrow function body that starts at `start`."""
    s = d.index(b'=>', start) + 2
    if d[s:s + 1] != b'{':
        raise SystemExit('STOP: assignment at %d is not an arrow body' % start)
    depth = 0
    for j in range(s, len(d)):
        c = d[j:j + 1]
        if c == b'{':
            depth += 1
        elif c == b'}':
            depth -= 1
            if depth == 0:
                return j + 1
    raise SystemExit('STOP: unbalanced braces from %d' % start)


def main():
    app_path = os.path.join(ROOT, 'assets', SERVED_APP)
    A = open(app_path, 'rb').read()
    cdn = '/downloads/appfix/' + SERVED_APP
    if os.path.exists(cdn):
        c = open(cdn, 'rb').read()
        if c != A:
            raise SystemExit('STOP: the tree copy of %s is not the served bytes' % SERVED_APP)
    print('app chunk     %d B sha %s (identical to the CDN copy)' % (len(A), hashlib.sha256(A).hexdigest()[:16]))

    starts = [m.start() for m in re.finditer(rb'window\.__poolExtra\s*=', A)]
    if len(starts) != 2:
        raise SystemExit('STOP: found %d __poolExtra assignments, expected 2' % len(starts))
    ends = [brace_end(A, s) for s in starts]
    # the statement's own semicolon
    for i, e in enumerate(ends):
        if A[e:e + 1] == b';':
            ends[i] = e + 1
    good = A[starts[0]:ends[0]]
    bad = A[starts[1]:ends[1]]
    if b'__sbaG' not in good or b'__sbaG' in bad:
        raise SystemExit('STOP: the first assignment does not carry the read, or the second does')
    if b'answer:0' not in bad or b'options:o.options' not in bad:
        raise SystemExit('STOP: the second assignment is not the answer:0 stub')
    if good.find(bad) >= 0:
        raise SystemExit('STOP: unexpected containment of one statement in the other')
    print('poolExtra     two assignments: %d..%d (%d B, carries the __sbaG read) and %d..%d (%d B, answer:0 stub)'
          % (starts[0], ends[0], len(good), starts[1], ends[1], len(bad)))

    if A.count(OLD_REGEX) != 1:
        raise SystemExit('STOP: the title regex appears %d times' % A.count(OLD_REGEX))

    B = A[:starts[1]] + A[ends[1]:]
    B = B.replace(OLD_REGEX, NEW_REGEX)
    print('patched       %d -> %d B (%+d): statement removed, regex replaced' % (len(A), len(B), len(B) - len(A)))

    # containment: put both back and the served chunk returns byte for byte
    undone = B.replace(NEW_REGEX, OLD_REGEX)          # undo in the reverse order it was applied
    undone = undone[:starts[1]] + bad + undone[starts[1]:]
    if undone != A:
        raise SystemExit('STOP: undoing the two edits does not reproduce the served app chunk')
    if len([m for m in re.finditer(rb'window\.__poolExtra\s*=', B)]) != 1:
        raise SystemExit('STOP: the new chunk does not carry exactly one __poolExtra assignment')
    print('guard         undoing both edits reproduces the served app chunk byte for byte')

    E = open(os.path.join(ROOT, 'assets', SERVED_ENTRY), encoding='utf-8').read()
    if B.count(('./' + SERVED_ENTRY).encode()) != 1:
        raise SystemExit('STOP: patched app does not import the served entry exactly once')
    if E.count('./' + SERVED_APP) != 2:
        raise SystemExit('STOP: served entry imports the app %d times' % E.count('./' + SERVED_APP))

    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E.replace('./' + SERVED_APP, './APPNAME') + stamp).encode())[:8]
    B2 = B.replace(('./' + SERVED_ENTRY).encode(), ('./' + entry_name).encode())
    app_name = 'app-%s.js' % md5(B2)[:8]
    E2 = E.replace('./' + SERVED_APP, './' + app_name)
    if B2.count(('./' + entry_name).encode()) != 1 or SERVED_ENTRY.encode() in B2:
        raise SystemExit('STOP: app chunk import rewrite failed')
    if E2.count('./' + app_name) != 2 or SERVED_APP in E2:
        raise SystemExit('STOP: entry chunk import rewrite failed')
    print('pair          %s (%d B) <- imports -> %s (%d B)' % (app_name, len(B2), entry_name, len(E2)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    idx2 = idx.replace('content="./assets/%s"' % SERVED_ENTRY, 'content="./assets/%s"' % entry_name)
    idx2 = idx2.replace('content="%s"' % OLD_BUILD, 'content="%s"' % NEW_BUILD)
    if idx2.count(entry_name) != 1 or SERVED_ENTRY in idx2 or OLD_BUILD in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    # the startup handler must be untouched
    h = lambda t: re.search(r'<script>(window\.__errs=\[\];.*?)</script>', t, re.S).group(0)
    if h(idx) != h(idx2):
        raise SystemExit('STOP: the startup handler changed')
    print('index.html    ha-entry -> %s, ha-build -> %s, handler byte-identical' % (entry_name, NEW_BUILD))

    ver = json.load(open(os.path.join(ROOT, 'version.json')))
    bld = json.load(open(os.path.join(ROOT, 'build.json')))
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    ver2 = {'build': NEW_BUILD, 'entry': 'assets/' + entry_name, 'at': at}
    bld2 = {'build': NEW_BUILD, 'at': at, 'entry': 'assets/' + entry_name}
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % re.search(r"const BUILD = '([^']+)'", sw).group(1),
                     "const BUILD = '%s';" % NEW_BUILD)
    if "const BUILD = '%s';" % NEW_BUILD not in sw2:
        raise SystemExit('STOP: sw.js BUILD not rewritten')
    print('version/build sw.js BUILD -> %s at %s' % (NEW_BUILD, at))

    if not WRITE:
        print('would write   assets/%s, assets/%s, index.html, version.json, build.json, sw.js' % (app_name, entry_name))
        print('DRY RUN')
        return
    open(os.path.join(ROOT, 'assets', app_name), 'wb').write(B2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    json.dump(ver2, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(bld2, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    print('written       assets/%s, assets/%s, index.html, version.json, build.json, sw.js' % (app_name, entry_name))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Deploy the s2data fold as its own commit: new content-addressed file, index.html re-point, label bump.

Touches nothing else. The app chunk and the entry keep their names; the morphology table is untouched.
"""
import datetime, hashlib, os, re, shutil, subprocess, sys

ROOT = '/downloads/z299'
SRC = '/downloads/s2data-fold-2026-12-14-64b209a0.js'
NEW_LABEL = 'z484'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    digest = sha256(SRC)
    name = 's2data-%s.js' % digest[:16]
    dst = os.path.join(ROOT, name)
    shutil.copyfile(SRC, dst)
    print('wrote', name, os.path.getsize(dst), 'B sha', digest)
    assert sha256(dst) == digest

    idx = os.path.join(ROOT, 'index.html')
    s = open(idx, encoding='utf-8').read()
    assert s.count('./s2data-66cd424b.js') == 1, s.count('./s2data-66cd424b.js')
    assert s.count('content="z483"') == 1, s.count('content="z483"')
    s = s.replace('./s2data-66cd424b.js', './' + name)
    s = s.replace('<meta name="ha-build" content="z483"/>', '<meta name="ha-build" content="%s"/>' % NEW_LABEL)
    open(idx, 'w', encoding='utf-8').write(s)
    print('index.html: s2data re-pointed, ha-build', NEW_LABEL)

    sw = os.path.join(ROOT, 'sw.js')
    t = open(sw, encoding='utf-8').read()
    assert t.count("const BUILD = 'z483';") == 1
    t = t.replace("const BUILD = 'z483';", "const BUILD = '%s';" % NEW_LABEL)
    open(sw, 'w', encoding='utf-8').write(t)
    print('sw.js BUILD', NEW_LABEL)

    ver = os.path.join(ROOT, 'version.json')
    v = open(ver, encoding='utf-8').read()
    assert '"build":"z483"' in v
    v = v.replace('"build":"z483"', '"build":"%s"' % NEW_LABEL)
    v = re.sub(r'"at":"[^"]*"', '"at":"%s"' % datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), v)
    open(ver, 'w', encoding='utf-8').write(v)
    print('version.json', v.strip())

    # the app chunk and entry must be untouched
    print('app chunk present:', os.path.exists(os.path.join(ROOT, 'assets/app-8aa95b89ffcb5f1b.js')))
    print('old s2data retained:', os.path.exists(os.path.join(ROOT, 's2data-66cd424b.js')))


if __name__ == '__main__':
    main()

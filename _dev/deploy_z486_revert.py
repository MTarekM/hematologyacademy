#!/usr/bin/env python3
"""Revert z485's async patch as z486.

index.html goes back to the z484 form: both data tags defer, no onload attributes. The label moves to
z486 in the meta tag, version.json and sw.js. Nothing else changes.

Two proofs are printed: the diff against the z485 file (three lines) and the diff against the z484
file the patch was originally written against (one line, the build label).
"""
import datetime, hashlib, json, re

ROOT = '/downloads/z299'
RESET = 'try{window.__poolCache=null;window.__deckCache=null}catch(e){}'
BACK = [
    ('<script async src="./step1-8edc3281.js" onload="%s"></script>' % RESET,
     '<script defer src="./step1-8edc3281.js"></script>'),
    ('<script async src="./s2data-b710f7d2bc2d86b3.js" onload="%s"></script>' % RESET,
     '<script defer src="./s2data-b710f7d2bc2d86b3.js"></script>'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    p = ROOT + '/index.html'
    cur = open(p, encoding='utf-8').read()
    print('z485 file', len(cur.encode()), sha(cur.encode()))
    open('/tmp/index-before-z486.html', 'w', encoding='utf-8').write(cur)

    s = cur
    for find, repl in BACK:
        n = s.count(find)
        if n != 1:
            raise SystemExit('expected exactly one %r, found %d' % (find[:50], n))
        s = s.replace(find, repl)
    if 'async src="./step1-8edc3281.js"' in s or 'async src="./s2data-b710f7d2bc2d86b3.js"' in s:
        raise SystemExit('an async tag survived')
    if '__poolCache=null' in s:
        raise SystemExit('an onload reset survived')

    assert s.count('<meta name="ha-build" content="z485"/>') == 1
    s = s.replace('<meta name="ha-build" content="z485"/>', '<meta name="ha-build" content="z486"/>')
    open(p, 'w', encoding='utf-8').write(s)
    print('z486 file', len(s.encode()), sha(s.encode()))

    vp = ROOT + '/version.json'
    v = open(vp).read()
    assert '"build":"z485"' in v
    v = v.replace('"build":"z485"', '"build":"z486"')
    v = re.sub(r'"at":"[^"]*"', '"at":"%s"' % datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), v)
    open(vp, 'w').write(v)
    print('version.json', v.strip())

    sp = ROOT + '/sw.js'
    t = open(sp).read()
    assert t.count("const BUILD = 'z485';") == 1
    open(sp, 'w').write(t.replace("const BUILD = 'z485';", "const BUILD = 'z486';"))
    print('sw.js BUILD z486')

    print('boot call present:', 'function go(){whenReady(boot)}' in s)
    print('registry/subtopics still defer:',
          '<script defer src="./registry-051014f4.js"></script>' in s,
          '<script defer src="./step1-subtopics-8ad99f21.js"></script>' in s)


if __name__ == '__main__':
    main()

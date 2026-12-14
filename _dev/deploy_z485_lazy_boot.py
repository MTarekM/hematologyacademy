#!/usr/bin/env python3
"""Apply the lazy-boot patch to index.html and bump the label to z485.

Two hunks only, both in head, as delivered. The boot call stays where it is. After the two hunks the
file must hash to the after-sha in the patch file (814d60a7...) with the build still reading z484;
then the label moves to z485 in the meta tag, version.json and sw.js, which changes that hash.
"""
import hashlib, json, re, sys

ROOT = '/downloads/z299'
BEFORE_SHA = 'c75690e71bcd5589685eb2c4076abb5aff55183a8b8f007203aa48765f6abf89'
AFTER_SHA = '814d60a7dc83c5d99c16e56cbd8e8916087f59ad1e67d130ecba5170a008ff42'
RESET = 'try{window.__poolCache=null;window.__deckCache=null}catch(e){}'

HUNKS = [
    ('<script defer src="./step1-8edc3281.js"></script>',
     '<script async src="./step1-8edc3281.js" onload="%s"></script>' % RESET),
    ('<script defer src="./s2data-b710f7d2bc2d86b3.js"></script>',
     '<script async src="./s2data-b710f7d2bc2d86b3.js" onload="%s"></script>' % RESET),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    p = ROOT + '/index.html'
    raw = open(p, 'rb').read()
    print('before', len(raw), sha(raw))
    if sha(raw) != BEFORE_SHA:
        raise SystemExit('index.html is not the z484 file the patch was written against')

    s = raw.decode('utf-8')
    for find, repl in HUNKS:
        n = s.count(find)
        if n != 1:
            raise SystemExit('find string occurs %d times, not once: %s' % (n, find[:60]))
        s = s.replace(find, repl)
    patched = s.encode('utf-8')
    print('after hunks', len(patched), sha(patched))
    if sha(patched) != AFTER_SHA:
        raise SystemExit('patched file does not match the after-sha in the patch file')
    print('after-sha matches the patch file')

    # label bump
    assert s.count('<meta name="ha-build" content="z484"/>') == 1
    s = s.replace('<meta name="ha-build" content="z484"/>', '<meta name="ha-build" content="z485"/>')
    open(p, 'w', encoding='utf-8').write(s)
    print('index.html now', len(s.encode()), sha(s.encode()))

    vp = ROOT + '/version.json'
    v = open(vp).read()
    assert '"build":"z484"' in v
    v = v.replace('"build":"z484"', '"build":"z485"')
    import datetime
    v = re.sub(r'"at":"[^"]*"', '"at":"%s"' % datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), v)
    open(vp, 'w').write(v)
    print('version.json', v.strip())

    sp = ROOT + '/sw.js'
    t = open(sp).read()
    assert t.count("const BUILD = 'z484';") == 1
    t = t.replace("const BUILD = 'z484';", "const BUILD = 'z485';")
    open(sp, 'w').write(t)
    print('sw.js BUILD z485')


if __name__ == '__main__':
    main()

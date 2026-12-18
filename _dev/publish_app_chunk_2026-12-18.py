#!/usr/bin/env python3
"""Publish a delivered app chunk as the next build: new chunk, new entry, page and stamps moved.

Modelled on _dev/publish_next_build.py, which assumes 16-hex names; this tree names its chunks with
the first 8 characters of the sha256, so the naming is derived from the tree rather than assumed.
The import map KEY never changes, the old chunk and old entry stay unless --prune-old is given, and
nothing is called served until the origin returns the bytes.

usage: publish_app_chunk_2026-12-18.py --chunk FILE --prune-old [--write]
"""
import argparse, datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunk', required=True)
    ap.add_argument('--prune-old', action='store_true')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    b = open(a.chunk, 'rb').read()
    new_chunk = 'assets/app-%s.js' % sha(b)[:8]
    ver = json.load(open(os.path.join(ROOT, 'version.json')))
    old_entry = ver['entry']
    label = ver['build']
    m = re.match(r'^z(\d+)$', label)
    if not m:
        sys.exit('REFUSED: label %r is not zNNN' % label)
    new_label = 'z%d' % (int(m.group(1)) + 1)
    print('delivered  %s (%d B, sha %s)' % (new_chunk, len(b), sha(b)[:16]))

    ent = open(os.path.join(ROOT, old_entry), 'rb').read()
    old_chunks = sorted(set(re.findall(rb'app-([0-9a-f]{8})\.js', ent)))
    if len(old_chunks) != 1:
        sys.exit('REFUSED: the entry names %d distinct app chunks: %r' % (len(old_chunks), old_chunks))
    old_bare = b'app-' + old_chunks[0] + b'.js'
    if ent.count(old_bare) != 3:
        sys.exit('REFUSED: the entry references %s %d times, expected 3' % (old_bare.decode(), ent.count(old_bare)))
    new_bare = new_chunk.split('/', 1)[1].encode()
    ne = ent.replace(old_bare, new_bare)
    if ne.count(('./' + new_bare.decode()).encode()) != 3 or b'assets/app-' in ne:
        sys.exit('REFUSED: the rewritten entry does not carry ./%s exactly three times' % new_bare.decode())
    if sha(ne) == sha(ent):
        sys.exit('REFUSED: the entry did not change')
    new_entry = 'assets/index-%s.js' % sha(ne)[:8]
    print('entry      %s (%d B) -> %s, old chunk %s and old entry %s %s'
          % (old_entry, len(ne), new_entry, old_bare.decode(), old_entry,
             'removed' if a.prune_old else 'kept'))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    # the page names the entry as a VALUE three times: the ha-entry meta and two import-map values
    # (the boot-guard probe key and the older index-wi9VAw-A key both point at it). All three move.
    path = './' + old_entry
    if idx.count(path) != 3:
        sys.exit('REFUSED: index.html names the entry %d times, expected 3 (meta + 2 import-map values)' % idx.count(path))
    if idx.count('content="%s"' % label) != 1:
        sys.exit('REFUSED: index.html does not carry ha-build %s exactly once' % label)
    idx = idx.replace(path, './' + new_entry)
    idx = idx.replace('content="%s"' % label, 'content="%s"' % new_label, 1)

    swp = os.path.join(ROOT, 'sw.js')
    sw = open(swp, encoding='utf-8').read()
    if sw.count("const BUILD = '%s'" % label) != 1:
        sys.exit('REFUSED: sw.js does not carry BUILD %s once' % label)
    sw = sw.replace("const BUILD = '%s'" % label, "const BUILD = '%s'" % new_label, 1)

    if not a.write:
        print('dry run: label would become %s, nothing written' % new_label)
        return
    open(os.path.join(ROOT, new_chunk), 'wb').write(b)
    open(os.path.join(ROOT, new_entry), 'wb').write(ne)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx)
    open(swp, 'w', encoding='utf-8').write(sw)
    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump({'build': new_label, 'entry': new_entry}, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump({'build': new_label, 'entry': new_entry, 'at': at}, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    if a.prune_old:
        os.remove(os.path.join(ROOT, 'assets/app-%s.js' % old_chunks[0].decode()))
        print('pruned     assets/app-%s.js from the tree (git rm stages the deletion)' % old_chunks[0].decode())
    print('written    %s, %s, index.html, sw.js, version.json, build.json -> %s' % (new_chunk, new_entry, new_label))


if __name__ == '__main__':
    main()

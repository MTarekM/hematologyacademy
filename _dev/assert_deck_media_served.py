#!/usr/bin/env python3
"""assert_deck_media_served: a re-rendered deck must not change slides, media count or media bytes.

WHY. On 15 December 2026 a geometry re-render of 199 lecture decks passed a text-and-geometry
gate on 10,492 slides - 0 cut sentences, 0 promoted captions, 0 split cases, 0 overlaps - and
seven of the 199 had lost every embedded figure: fl.pptx media 4 -> 0, 1,291,930 bytes -> 0, and
six more the same way. Slide counts were identical, so a slide-count check would also have
passed. A geometry gate measures geometry; it cannot see content it was not built to look at.

WHAT IT PRINTS. One line per deck: slides before/after, media count before/after, media bytes
before/after, and a verdict per deck. Any change in the three is a content change and exits 1
unless --allow-content-change is given, in which case the line still prints and the commit must
state it.

USAGE
  python3 _dev/assert_deck_media_served.py --dir /downloads/wave [--root /downloads/z299] [--allow-content-change]
"""
import argparse, base64, glob, io, json, os, sys, zipfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ap = argparse.ArgumentParser()
ap.add_argument('--dir', required=True)
ap.add_argument('--root', default='/downloads/z299')
ap.add_argument('--allow-content-change', action='store_true')
a = ap.parse_args()
KEY = base64.b64decode(open(os.environ.get('HAP_CONTENT_KEY', '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')).read().strip())
meta = json.load(open(os.path.join(a.root, 'meta.json')))
by = {f['k']: f for f in meta['files']}

def stats(b):
    import hashlib
    z = zipfile.ZipFile(io.BytesIO(b))
    slides = sum(1 for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml'))
    media = [i for i in z.infolist() if i.filename.startswith('ppt/media/')]
    # the sha multiset catches a figure swapped for another and a figure re-encoded at the same
    # count, neither of which a count or a byte total can see
    shas = tuple(sorted(hashlib.sha256(z.read(i.filename)).hexdigest() for i in media))
    return slides, len(media), sum(i.file_size for i in media), shas

files = sorted(glob.glob(os.path.join(a.dir, '**', '*.pptx'), recursive=True))
print('decks to check %d' % len(files))
changed = []; missing = 0
for fp in files:
    name = os.path.basename(fp)
    part = by.get('dl:' + name)
    if not part:
        print('  %-26s NO SERVED PART' % name); missing += 1; continue
    old = AESGCM(KEY).decrypt(base64.b64decode(part['iv']), open(os.path.join(a.root, part['n']), 'rb').read(), None)
    os_, om, ob, osh = stats(old)
    ns, nm, nb, nsh = stats(open(fp, 'rb').read())
    flag = 'OK' if (os_, om, ob, osh) == (ns, nm, nb, nsh) else 'CONTENT CHANGE'
    why = ''
    if flag != 'OK':
        if osh != nsh and (om, ob) == (nm, nb): why = ' (same count and bytes, different media)'
        elif om != nm: why = ' (media count %d -> %d)' % (om, nm)
        elif ob != nb: why = ' (media bytes %d -> %d)' % (ob, nb)
        elif os_ != ns: why = ' (slides %d -> %d)' % (os_, ns)
    print('  %-26s slides %3d/%3d | media %2d/%2d | bytes %8d/%8d | %s%s' % (name, os_, ns, om, nm, ob, nb, flag, why))
    if flag != 'OK':
        changed.append((name, os_, ns, om, nm, ob, nb))
print('\nTESTED: %d deck(s); content changes %d; no served part %d' % (len(files), len(changed), missing))
if changed:
    print('VERDICT: FAIL - %d deck(s) change slides, media count or media bytes; state each one in the commit or re-render with its media' % len(changed))
    sys.exit(0 if a.allow_content_change else 1)
if missing:
    print('VERDICT: FAIL - %d deck(s) have no served part to compare against' % missing); sys.exit(1)
print('VERDICT: PASS - every deck keeps its slide count, media count and media bytes')

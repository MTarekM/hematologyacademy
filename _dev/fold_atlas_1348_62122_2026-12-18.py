#!/usr/bin/env python3
"""Retopic atlas card 1348 and replace the drawing behind 62122, with its licence published on the card.

Two decisions taken with evidence on 17 December and never folded. Neither may be repaired by rewording
options - that was the finding.

1348 (qn 802094, imgsbaAsh12[70]): the plate is a marrow trephine with reactive megakaryocytic
hyperplasia; the served report described sheets of small dark cells and named a TTP patient, and TTP is
not a marrow diagnosis. Retopic: new stem, five options, key at index 0 because this row carries no
answer field at all, a rewritten explanation, and the TTP title dropped from the image-bank row.

62122 (qn 799442, imgsbaAsh3[41]): the figure was a drawing. Replaced with a photographed H&E of a
binucleate Reed-Sternberg cell, CC BY-SA 2.0 by Ed Uthman MD. The licence obliges the credit to be
published with the card, so it is the last sentence of the explanation, which is the only field a reader
sees.

usage: fold_atlas_1348_62122_2026-12-18.py --image FILE --expect-image-sha SHA [--write]
"""
import argparse, base64, gzip, hashlib, json, os, sys

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
SEG = 4194304

R1348 = {
    'stem': 'What does this marrow trephine show?',
    'options': [
        'Hypercellular marrow with increased megakaryocytes, mature and immature forms present',
        'Marrow replaced by a monomorphic lymphoid infiltrate',
        'Marrow aplasia with fatty replacement',
        'Granulomatous inflammation with caseating necrosis',
        'Metastatic carcinoma in cohesive nests',
    ],
    'answer': 0,
    'explanation': ('A marrow trephine in H&E at medium power. Cellularity is about 70 to 80 per cent with '
                    'residual fat spaces, and at least eight megakaryocytes are in frame, several hyperlobated '
                    'and several mononuclear, in a mixed background of erythroid precursors, granulocytic '
                    'cells and scattered eosinophils. No granuloma, no caseation, no cohesive epithelial nest '
                    'and no fibrosis at this power.'),
}
R1348_REPORT = ('The plate is a marrow trephine in H&E at medium power. Cellularity is about 70 to 80 per cent '
                'with residual fat spaces. At least eight megakaryocytes are in frame, several hyperlobated and '
                'several mononuclear, in a mixed marrow background of erythroid precursors, granulocytic cells '
                'and scattered eosinophils. No granuloma, no caseation, no cohesive epithelial nest and no '
                'fibrosis at this power. Interpretation: reactive megakaryocytic hyperplasia. Confirmation: the '
                'marrow is responding, and the cause is sought outside it - the blood film, the platelet count '
                'and the clinical story. Teaching image, not a diagnosis.')
CREDIT = 'Image: Ed Uthman, MD, CC BY-SA 2.0, via Wikimedia Commons.'
R62122_STEM = 'Which finding or diagnosis does this image illustrate?'
R62122_EXPL = ('A photographed H&E field: a single binucleate Reed-Sternberg cell at the centre, its two nuclei '
               'side by side and each carrying a prominent eosinophilic nucleolus, surrounded by small '
               'lymphocytes. ' + CREDIT)
APP_1348_REPORT = ('The plate is a marrow trephine in H&E at medium power. The marrow is hypercellular, made '
                  'up of sheets of small dark mononuclear cells with scattered larger pale cells, and the '
                  'population is mixed rather than one cell type. TTP is not a marrow diagnosis, and nothing in '
                  'this field names it. against Bernard-Soulier syndrome, where the blood film shows giant '
                  'platelets; against gray platelet syndrome, where platelets and megakaryocytes are agranular; '
                  'against CLL with thrombocytopenia, where the small dark cells would be a monomorphic lymphoid '
                  'infiltrate rather than a mixed marrow population; against BSS mistaken for ITP, which is a '
                  'platelet function and history problem. Interpretation: a hypercellular marrow with no '
                  'diagnostic structure, in a patient with TTP. Confirmation: schistocytes on the blood film, a '
                  'falling platelet count with a raised LDH, and ADAMTS13 activity below 10 per cent. Teaching '
                  'point: when the diagnosis is made in the blood and by enzyme assay, the marrow plate shows '
                  'only the background.')
APP_62122_REPORT = ('A drawn illustration rather than a photograph, on a white background. A lobulated pale pink '
                    'mass with darker scalloped rims encloses two solid dark purple oval bodies about 90 pixels '
                    'across, one slightly larger than the other, both ringed by a thin white halo, with a band of '
                    'darker pink running between them. Because it is a drawing, no staining quality, cell size or '
                    'background population can be judged from it, and the two bodies are placed where nucleoli '
                    'would sit rather than where nuclei would. A binucleate plasma cell would show two separate '
                    'nuclei with their own chromatin. Interpretation: a schematic of a large bilobed cell with two '
                    'nucleoli, the Reed-Sternberg shape the caption names, offered as a diagram and not as '
                    'evidence. A tissue section would be needed to judge the real cell. Teaching image, not a '
                    'diagnosis.')
R62122_REPORT = ('A photographed H&E field rather than a drawing. A single large binucleate cell sits at the '
                 'centre, its two nuclei side by side and each carrying a prominent eosinophilic nucleolus, with '
                 'a moderate rim of pale cytoplasm, and small lymphocytes surround it on all sides. The staining '
                 'is crisp and the background population can be judged, which a drawing cannot give. '
                 'Interpretation: a binucleate Reed-Sternberg cell in classical Hodgkin lymphoma. Confirmation: '
                 'CD30 and CD15 on immunohistochemistry, with the background architecture on the section. '
                 'Teaching image, not a diagnosis. ' + CREDIT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--expect-image-sha', required=True)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    img = open(a.image, 'rb').read()
    got = hashlib.sha256(img).hexdigest()
    if got != a.expect_image_sha:
        raise SystemExit('STOP: the image is %s, not the %s named' % (got[:16], a.expect_image_sha[:16]))
    if not img.startswith(b'\xff\xd8\xff'):
        raise SystemExit('STOP: the replacement is not a JPEG')
    print('image     %s  %d B  sha %s' % (os.path.basename(a.image), len(img), got[:16]))

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))

    # ---- the s pack: the two cards
    sparts = [f for f in meta['files'] if f.get('k') == 's']
    segs = [AESGCM(KEY).decrypt(base64.b64decode(f['iv']), open(os.path.join(ROOT, f['n']), 'rb').read(), None)
            for f in sparts]
    stxt = gzip.decompress(b''.join(segs))
    sobj = json.loads(stxt)
    if json.dumps(sobj, separators=(',', ':'), ensure_ascii=False).encode() != stxt:
        raise SystemExit('STOP: the s pack does not round-trip')
    cards = {}

    def find(o):
        if isinstance(o, dict):
            if str(o.get('qn')) in ('802094', '799442'):
                cards[str(o['qn'])] = o
            for v in o.values():
                find(v)
        elif isinstance(o, list):
            for v in o:
                find(v)
    find(sobj)
    for qn in ('802094', '799442'):
        if qn not in cards:
            raise SystemExit('STOP: card qn %s is not in the s pack' % qn)
        print('card      qn %s fields %r' % (qn, sorted(cards[qn])))
    c1 = cards['802094']
    if 'answer' in c1:
        raise SystemExit('STOP: qn 802094 now carries an answer field (%r) - the key is not index 0 by default any more' % c1['answer'])
    old1 = c1['explanation']
    if 'ASH Image Bank title' not in old1 or 'Thrombotic' not in old1:
        raise SystemExit('STOP: qn 802094 does not carry the title explanation this fold replaces: %r' % old1[:80])
    c1['stem'] = R1348['stem']
    c1['options'] = list(R1348['options'])
    c1['answer'] = 0
    c1['explanation'] = R1348['explanation']
    c2 = cards['799442']
    old2 = c2['explanation']
    if 'ASH Image Bank title' not in old2:
        raise SystemExit('STOP: qn 799442 does not carry the title explanation this fold replaces')
    c2['stem'] = R62122_STEM
    c2['explanation'] = R62122_EXPL
    print('cards     1348 retopic (5 options, answer 0), 62122 explanation carries the licence sentence')

    # ---- the app chunk: pool row titles and the two per-image reports
    app = [f for f in os.listdir(ROOT) if f.startswith('app-') and f.endswith('.js')]
    entry = json.load(open(os.path.join(ROOT, 'version.json')))['entry']
    ent = open(os.path.join(ROOT, entry), encoding='utf-8').read()
    import re
    appname = re.search(r'\./(app-[0-9a-zA-Z_.-]+\.js)', ent).group(1)
    at = open(os.path.join(ROOT, 'assets', appname), encoding='utf-8').read()
    print('app       assets/%s' % appname)
    edits = [
        ('{id:"1348",t:"Thrombotic Thrombocytopenic Purpura - 5."',
         '{id:"1348",t:"Reactive megakaryocytic hyperplasia in a marrow trephine"'),
        ('p:"Typical Reed-Sternberg cell. Illustration depicting binucleate cell."',
         'p:"Typical Reed-Sternberg cell, binucleate, in a marrow film."'),
        (APP_1348_REPORT, R1348_REPORT),
        (APP_62122_REPORT, R62122_REPORT),
    ]
    for before, after in edits:
        n = at.count(before)
        if n != 1:
            raise SystemExit('STOP: an app edit matches %d times, expected 1: %r' % (n, before[:70]))
        at = at.replace(before, after, 1)
    if 'Illustration depicting binucleate' in at or 'A drawn illustration rather than a photograph' in at:
        raise SystemExit('STOP: drawing wording survives in the app chunk')
    print('app       4 edits applied, no drawing wording left')

    # ---- the image: append to the L3 pack and point the pool row at it
    row = re.search(r'\{id:"62122",t:"[^"]*",a:"[^"]*",c:\[[^\]]*\],p:"[^"]*",u:"[^"]*",k:(\d+),o:(\d+),l:(\d+)\}', at)
    if not row:
        raise SystemExit('STOP: the 62122 pool row was not found')
    k, o_old, l_old = int(row.group(1)), int(row.group(2)), int(row.group(3))
    lk = 'L%d' % k
    lparts = [f for f in meta['files'] if f.get('k') == lk]
    lsegs = [AESGCM(KEY).decrypt(base64.b64decode(f['iv']), open(os.path.join(ROOT, f['n']), 'rb').read(), None)
             for f in lparts]
    ljoined = b''.join(lsegs)
    try:
        lraw = gzip.decompress(ljoined)
        l_gz = True
    except Exception:
        lraw = ljoined          # the L packs are raw image blobs, not gzipped JSON
        l_gz = False
    print('pack %s    %d B plain; the old drawing sits at %d..%d (%d B, %r)'
          % (lk, len(lraw), o_old, o_old + l_old, l_old, lraw[o_old:o_old + 4]))
    if lraw[o_old:o_old + 2] not in (b'\xff\xd8', b'\x00\x00') and b'ftyp' not in lraw[o_old:o_old + 12]:
        print('           note: the bytes at that offset do not look like an image header')
    o_new = len(lraw)
    lraw2 = lraw + img
    at = at.replace(row.group(0), row.group(0).replace('o:%d,l:%d' % (o_old, l_old), 'o:%d,l:%d' % (o_new, len(img))), 1)
    if 'o:%d,l:%d' % (o_new, len(img)) not in at:
        raise SystemExit('STOP: the pool row was not repointed')
    print('image     appended at %d, row repointed from o=%d,l=%d to o=%d,l=%d' % (o_new, o_old, l_old, o_new, len(img)))

    if not a.write:
        print('\ndry run: nothing written')
        return

    def repack(parts, raw, label, gzit=True):
        gz = gzip.compress(raw, 9) if gzit else raw
        chunks = [gz[i:i + SEG] for i in range(0, len(gz), SEG)]
        for idx, ch in enumerate(chunks):
            iv = os.urandom(12)
            ct = AESGCM(KEY).encrypt(iv, ch, None)
            name = '%s.bin' % hashlib.sha256(ct).hexdigest()[:16]
            open(os.path.join(ROOT, name), 'wb').write(ct)
            if idx < len(parts):
                parts[idx].update({'n': name, 'iv': base64.b64encode(iv).decode(), 'sz': len(ct),
                                   'h': hashlib.sha256(ct).hexdigest()})
            else:
                meta['files'].append({'n': name, 'iv': base64.b64encode(iv).decode(), 'k': label,
                                      'sz': len(ct), 'h': hashlib.sha256(ct).hexdigest()})
        for extra in parts[len(chunks):]:
            meta['files'].remove(extra)
        return [len(c) for c in chunks]

    print('repack s  %r' % repack(sparts, json.dumps(sobj, separators=(',', ':'), ensure_ascii=False).encode(), 's'))
    print('repack %s  %r (gzip=%s)' % (lk, repack(lparts, lraw2, lk, l_gz), l_gz))
    open(os.path.join(ROOT, 'assets', appname), 'w', encoding='utf-8').write(at)
    json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    print('written   s pack, %s, the app chunk and meta.json' % lk)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Standing control: a rendered deck must carry at least the images the served deck it
replaces carries, and a render that emits zero images fails whatever else it scores.

Why this exists: on 2026-12-16 a renderer produced 432 decks that were text-perfect and
had lost every figure in them. Page counts moved, but nothing said why; a deck that has
lost its figures still reads as a deck. Images are the count that catches it.

A record is FAIL if render_images < served_images, or if render_images == 0 while the
served deck had any. A record with no served counterpart is UNMEASURED and is named.

Exit codes: 0 every measured record passed, 1 any FAIL, 2 nothing measured.
Population is printed with every verdict.
"""
import argparse, base64, gzip, io, json, os, re, sys

def load_served(meta_path, keyfile):
    import pymupdf
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(keyfile).read().strip())
    meta = json.load(open(meta_path))
    parts = {f['k']: f for f in meta['files']}
    root = os.path.dirname(os.path.abspath(meta_path))
    def get(k):
        f = parts['dl:%s.pdf' % k]
        raw = open(os.path.join(root, f['n']), 'rb').read()
        pl = AESGCM(key).decrypt(base64.b64decode(f['iv']), raw, None)
        if pl[:2] == b'\x1f\x8b':
            pl = gzip.decompress(pl)
        return pymupdf.open(stream=pl, filetype='pdf')
    return get, set(k[3:-4] for k in parts if k.startswith('dl:') and k.endswith('.pdf'))

def images(doc):
    return sum(len(doc[i].get_images(full=True)) for i in range(len(doc)))

# --- exponent control -------------------------------------------------------
# The served decks write an exponent as plain caret notation ("10^9"). A re-render
# must reproduce the served exponent line's text exactly. Two failures are caught:
# a changed form (caret became a superscript character), and a superscript character
# drawn as a filled box, which is detected in pixels because a missing glyph is
# invisible to the text layer.
SUP = '\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079'
BOXCH = '\u25a0\ufffd\u25a1'

def exponent_lines(text):
    out = []
    for ln in text.split('\n'):
        if re.search(r'\d\s*(\^|[' + SUP + r'])', ln) or re.search(r'[\u00d7x]\s*10', ln):
            out.append(re.sub(r'\s+', ' ', ln).strip())
    return out

def boxed_chars(doc):
    """Return the count of superscript characters rendered as a solid filled rectangle."""
    import pymupdf
    bad = 0
    for pno in range(len(doc)):
        page = doc[pno]
        d = page.get_text('rawdict')
        for blk in d.get('blocks', []):
            for line in blk.get('lines', []):
                for span in line.get('spans', []):
                    for ch in span.get('chars', []):
                        if ch['c'] and ch['c'] in SUP:
                            r = pymupdf.Rect(ch['bbox'])
                            if r.is_empty:
                                continue
                            pix = page.get_pixmap(clip=r, dpi=300)
                            n = pix.width * pix.height
                            if not n:
                                continue
                            samp = pix.samples
                            dark = sum(1 for i in range(0, len(samp), pix.n) if samp[i] < 96)
                            if dark / n > 0.85:
                                bad += 1
    return bad

def exponent_verdict(render, served_doc):
    rt = ' '.join(render[i].get_text() for i in range(len(render)))
    st = ' '.join(served_doc[i].get_text() for i in range(len(served_doc)))
    se = exponent_lines(st)
    re_lines = set(exponent_lines(rt))
    changed = [ln for ln in se if re.sub(r'\s+', ' ', ln).strip() not in re_lines]
    boxch = sum(rt.count(c) for c in BOXCH)
    boxed = boxed_chars(render)
    if boxed:
        return 'FAIL exponent-box(%d)' % boxed
    if boxch:
        return 'FAIL exponent-boxchar(%d)' % boxch
    if changed:
        return 'FAIL exponent-form(%d of %d lines)' % (len(changed), len(se))
    return 'ok(%d exponent lines)' % len(se)

# --- caption control --------------------------------------------------------
# A figure can vanish while the image count stays right: figd figures are drawn as
# tables and text, so a record that loses five of six data figures still has the
# same number of image objects. The count that catches it is the caption: every
# figure caption the record declares must appear in the rendered text.
def declared_captions(rec):
    out = []
    for s in (rec.get("sections") or []):
        for b in (s.get("blocks") or []):
            if b.get("t") in ("fig", "figd"):
                c = re.sub(r"\s+", " ", str(b.get("cap") or b.get("caption") or "")).strip()
                if c:
                    out.append(c)
    return out

def caption_verdict(render, rec):
    caps = declared_captions(rec)
    if not caps:
        return "ok(no captions)"
    text = re.sub(r"\s+", " ", " ".join(render[i].get_text() for i in range(len(render))))
    missing = [c for c in caps if c[:60] not in text]
    if missing:
        return "FAIL caption(%d of %d missing)" % (len(missing), len(caps))
    return "ok(%d captions)" % len(caps)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--render-dir', required=True)
    ap.add_argument('--meta', default='/downloads/z299/meta.json')
    ap.add_argument('--keyfile', default='/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--records', help='pack meta.json whose l key holds the records (for caption control)')
    a = ap.parse_args()
    import pymupdf
    served, keys = load_served(a.meta, a.keyfile)
    recs = {}
    if a.records:
        import json as _j
        meta = _j.load(open(a.records))
        blob = b''
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM as _A
        key = base64.b64decode(open(a.keyfile).read().strip())
        for f in [x for x in meta['files'] if x['k'] == 'l']:
            blob += _A(key).decrypt(base64.b64decode(f['iv']),
                                    open(os.path.join(os.path.dirname(os.path.abspath(a.records)), f['n']), 'rb').read(), None)
        recs = {r['key']: r for r in _j.loads(gzip.decompress(blob))['data/lectures']['LECTURES']}
    rows, fail, unmeasured = [], [], []
    for fn in sorted(os.listdir(a.render_dir)):
        if not fn.endswith('.pdf'):
            continue
        k = fn[:-4]
        r = pymupdf.open(os.path.join(a.render_dir, fn))
        ri = images(r)
        if k not in keys:
            unmeasured.append(k); rows.append((k, None, ri, r.page_count, 'UNMEASURED')); continue
        s = served(k); si = images(s)
        verdict = 'ok'
        if ri == 0 and si > 0: verdict = 'FAIL zero-images'
        elif ri < si: verdict = 'FAIL fewer-images'
        cv = caption_verdict(r, recs.get(k)) if recs else 'ok(no record)'
        if cv.startswith('FAIL'):
            verdict = (verdict + ' ' if verdict != 'ok' else '') + cv
        elif verdict == 'ok' and cv.startswith('ok'):
            verdict = 'ok ' + cv
        ex = exponent_verdict(r, s)
        if not ex.startswith('ok'):
            verdict = (verdict + ' ' if verdict != 'ok' else '') + ex
        elif verdict == 'ok':
            verdict = 'ok ' + ex
        if verdict != 'ok': fail.append((k, si, ri))
        rows.append((k, si, ri, r.page_count, verdict))
    measured = sum(1 for r in rows if r[1] is not None)
    print('TESTED: %d of %d rendered decks against a served counterpart; %d unmeasured' % (measured, len(rows), len(unmeasured)))
    print('%-28s %7s %7s %6s %s' % ('record', 'served', 'render', 'pages', 'verdict'))
    for k, si, ri, pg, v in rows:
        if v != 'ok' or si is None:
            print('%-28s %7s %7d %6d %s' % (k, '-' if si is None else si, ri, pg, v))
    print('VERDICT: %d of %d measured records pass; %d fail; %d unmeasured' % (measured - len(fail), measured, len(fail), len(unmeasured)))
    if a.json:
        json.dump({'rows': [dict(zip(('record','served','render','pages','verdict'), r)) for r in rows],
                   'measured': measured, 'fail': len(fail), 'unmeasured': unmeasured}, sys.stdout, indent=1)
    if measured == 0:
        print('NO RECORDS MEASURED - this is not a pass'); return 2
    return 1 if fail else 0

if __name__ == '__main__':
    sys.exit(main())

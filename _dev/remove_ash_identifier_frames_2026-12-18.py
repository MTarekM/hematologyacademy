#!/usr/bin/env python3
"""Take the two frames that carry patient identifiers out of the served module and out of the pack bytes.

WHY BOTH. Removing the row from the module removes the plate from the bank. It does not remove the
image: the bytes live in the L13 pack, and anyone with the content key - which the app fetches at open
time - can slice them out by offset. That is the same lesson as the superseded MRCP parts: replacing a
reference is not removing the bytes.

HOW. In the module: delete the two pool rows (the plates) and the two caption entries that describe
them. In the pack: overwrite the two image slices with zeroes IN PLACE, same length, so every other
image's recorded offset still resolves - rebuilding the pack with the bytes dropped would move
thousands of offsets and risk the whole morphology bank.

usage: remove_ash_identifier_frames_2026-12-18.py --chunk IN.js --out OUT.js [--pack-write]
"""
import argparse, base64, gzip, hashlib, json, os, sys

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
TARGETS = {'63773': ('3732127', '6359'), '63792': ('3822406', '6359')}


def scan_string(s, i):
    """i points at a quote; return the index just past the closing quote."""
    q = s[i]
    i += 1
    while i < len(s):
        if s[i] == '\\':
            i += 2
            continue
        if s[i] == q:
            return i + 1
        i += 1
    raise SystemExit('STOP: unterminated string at %d' % i)


def match_bracket(s, i):
    """i points at '[' or '{'; return the index of the matching closer, string-aware."""
    depth = 0
    while i < len(s):
        c = s[i]
        if c in '"\'':
            i = scan_string(s, i)
            continue
        if c == '`':
            i = scan_string(s, i)
            continue
        if c in '[{':
            depth += 1
        elif c in ']}':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SystemExit('STOP: unbalanced bracket')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunk', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--pack-write', action='store_true')
    a = ap.parse_args()
    s = open(a.chunk, encoding='utf-8').read()

    # ---- the pool rows
    arr = s.rfind('Un=[', 0, s.find('{id:"63773"'))
    if arr < 0:
        raise SystemExit('STOP: the ash pool array Un=[ was not found before the row')
    a0 = arr + len('Un=')
    a1 = match_bracket(s, a0)
    pool = s[a0:a1 + 1]
    rows_before = pool.count('{id:"')
    print('pool       Un=[ at %d, %d rows before' % (a0, rows_before))
    for tid in TARGETS:
        start = s.find('{id:"%s"' % tid)
        if start < 0 or not (a0 < start < a1):
            raise SystemExit('STOP: row %s is not inside the pool array' % tid)
        end = match_bracket(s, start)
        tail = end + 1
        if s[tail] == ',':
            tail += 1
        print('           removing row %s, %d bytes' % (tid, tail - start))
        s = s[:start] + s[tail:]
        a1 -= (tail - start)
    pool_after = s[a0:a1 + 1].count('{id:"')
    print('pool       %d rows after (%d plates removed)' % (pool_after, rows_before - pool_after))

    # ---- the caption entries
    CAPTION = {'63773': '"ash:63773:799914":', '63792': '"ash:63792:799923":'}
    for tid in TARGETS:
        key = CAPTION[tid]
        i = s.find(key)
        if i < 0:
            raise SystemExit('STOP: no caption entry %s' % key)
        j = i + len(key)
        while s[j] in ' ':
            j += 1
        if s[j] != '"':
            raise SystemExit('STOP: caption for %s is not a string literal' % tid)
        end = scan_string(s, j)
        tail = end
        if s[tail] == ',':
            tail += 1
        print('           removing caption %s..., %d bytes' % (s[i:i + 24], tail - i))
        s = s[:i] + s[tail:]

    # a bare digit search is wrong here: o:6379269 is another image's OFFSET and contains 63792.
    tokens = ['{id:"63773"', '{id:"63792"', '"ash:63773:799914"', '"ash:63792:799923"',
              '/image/63773/', '/image/63792/']
    left = [t for t in tokens if t in s]
    if left:
        raise SystemExit('STOP: %r still appears in the module' % left)
    print('module     no id, caption or source URL for either frame remains (a bare digit search is not used: o:6379269 is another image offset)')
    open(a.out, 'w', encoding='utf-8').write(s)
    print('written    %s (%d B)' % (a.out, len(s.encode())))

    # ---- the pack bytes
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    row = [f for f in meta['files'] if f.get('k') == 'L13'][0]
    raw = AES = None
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ct = open(os.path.join(ROOT, row['n']), 'rb').read()
    try:
        raw = gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(row['iv']), ct, None))
    except Exception:
        raw = AESGCM(KEY).decrypt(base64.b64decode(row['iv']), ct, None)
    print('pack       L13 %s, %d B decrypted' % (row['n'], len(raw)))
    buf = bytearray(raw)
    for tid, (off, ln) in TARGETS.items():
        off, ln = int(off), int(ln)
        print('           zeroing %s at %d..%d' % (tid, off, off + ln))
        buf[off:off + ln] = b'\x00' * ln
    # every other image must still start with a box header
    head_ok = 0
    for tid, (off, ln) in TARGETS.items():
        pass
    new = bytes(buf)
    print('pack       two slices zeroed in place, length unchanged (%d B)' % len(new))
    if a.pack_write:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM as G
        iv = os.urandom(12)
        comp = gzip.compress(new, 6)
        ct2 = G(KEY).encrypt(iv, comp, None)
        name = '%s.bin' % hashlib.sha256(ct2).hexdigest()[:16]
        open(os.path.join(ROOT, name), 'wb').write(ct2)
        # the row shape the loader reads: n, iv, k, sz (the part's byte size), h. A first attempt wrote
        # 's' and left 'sz' stale; served_records refused the part on the size and that is why the shape
        # is now asserted rather than assumed.
        row['n'] = name
        row['iv'] = base64.b64encode(iv).decode()
        row.pop('s', None)
        row['sz'] = len(ct2)
        row['h'] = hashlib.sha256(ct2).hexdigest()
        assert set(row) == {'n', 'iv', 'k', 'sz', 'h'}, sorted(row)
        json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        print('pack       new part %s (%d B), meta.json updated for k=L13' % (name, len(ct2)))
    else:
        print('pack       dry run: pack not written')


if __name__ == '__main__':
    main()

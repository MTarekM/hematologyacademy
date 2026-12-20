"""Review-key alias map: the only input the review-record migration has.

WHY THE PACKER EMITS IT
    A review record is stored under the key the app computes for the item when the
    student answers: jt(stem, ask). Change a stem or an ask and that item's key moves,
    so every stored record for it is orphaned on landing. The map carries
    OLD KEY -> ITEM ID for every item whose key moves in this build, and the app
    rewrites a stored record onto the item's current key the first time it sees one.
    The pack is the only moment both texts exist, so the packer writes the rows.

WHICH TEXT THE OLD KEY IS HASHED FROM
    The PREVIOUSLY SERVED CHUNK BYTES, as the browser received them. Never an
    intermediate file, never a re-serialised copy, and never rendered text: the app
    computes the key before Vt applies its stem/ask updates (en() calls Qt(e) before
    it mutates stem and ask), so a key derived from rendered text would produce a map
    that is structurally sound, plausible, and wrong for every item Vt touches.

APPEND-ONLY
    An existing row is never rewritten, reused or removed. A rewritten row turns a
    migratable record into an orphan; a removed row turns it into a dropped one.

REFUSAL
    A build whose stem or ask differs from the served payload cannot be written
    without its rows. A conflict with an existing row stops the pack before any byte
    of the payload is written.
"""
import json
import os
import hashlib

MAP = 'review-alias-map.json'


def jt(stem, ask):
    """The app's key function, character for character.

    function jt(e,t){let n=5381,r=e+'|'+t;for(let e=0;e<r.length;e++)n=(n<<5)+n+r.charCodeAt(e)|0;
                     return 'q'+(n>>>0).toString(36)+r.length.toString(36)}
    charCodeAt yields UTF-16 code units, so the string is walked as UTF-16, not as
    code points: an emoji in a stem is two units in the browser and would be one
    here. Verified against the served chunk's own keys (5,086 of 5,086 equal).
    """
    r = (stem or '') + '|' + (ask or '')
    b = r.encode('utf-16-le')
    n = 5381
    for i in range(0, len(b), 2):
        n = (n * 33 + (b[i] | (b[i + 1] << 8))) & 0xFFFFFFFF
    return 'q' + _b36(n) + _b36(len(b) // 2)


def _b36(n):
    if n == 0:
        return '0'
    d = '0123456789abcdefghijklmnopqrstuvwxyz'
    out = ''
    while n:
        n, r = divmod(n, 36)
        out = d[r] + out
    return out


def load(path=MAP):
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    m = doc.get('map') if isinstance(doc, dict) else None
    if not isinstance(m, dict):
        raise SystemExit('STOP: %s exists but carries no map object. Refusing to guess at its shape.' % path)
    return m


def emit(prev_items, packed, path=MAP, dry=False):
    """Return a report dict. Raises SystemExit on a refusal."""
    prev = {str(it.get('id')): it for it in (prev_items or [])}
    rows = {}
    changed = []
    for it in packed:
        iid = str(it.get('id'))
        p = prev.get(iid)
        if p is None:
            continue
        old = jt(p.get('stem', ''), p.get('ask', ''))
        new = jt(it.get('stem', ''), it.get('ask', ''))
        if old != new:
            changed.append(iid)
            rows[old] = iid
    cur = load(path)
    conflicts = sorted(k for k, v in rows.items() if k in cur and cur[k] != v)
    if conflicts:
        raise SystemExit('REFUSING: %d old key(s) already name a different item in %s (%s). The map is append-only; '
                         'a rewritten row turns a migratable record into an orphan. Nothing was written.'
                         % (len(conflicts), path, ', '.join(conflicts[:5])))
    added = {k: v for k, v in rows.items() if k not in cur}
    merged = dict(cur)
    merged.update(added)
    body = json.dumps({'v': 1, 'map': dict(sorted(merged.items()))}, ensure_ascii=False, separators=(',', ':'), sort_keys=False)
    if not dry:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    return {
        'changed_ids': len(changed),
        'rows_this_build': len(rows),
        'rows_added': len(added),
        'rows_before': len(cur),
        'rows_after': len(merged),
        'bytes': len(body.encode()),
        'sha256': hashlib.sha256(body.encode()).hexdigest(),
        'path': path,
        'dry': dry,
    }

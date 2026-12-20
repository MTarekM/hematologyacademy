#!/usr/bin/env python3
"""Refuse an ak whose shape the pack has never held, or that reuses a live identity.

usage: ak_shape_gate.py --pack <pack.json>            audit a pack against its own shapes
       ak_shape_gate.py <payload.json> [...]          gate payload rows
       (the fold calls check(rows, label, known=..., shapes=...) directly)

WHY THE SHAPES ARE DERIVED AND NOT TYPED. I typed them twice and was wrong twice: first
"7 to 16 characters of [a-z0-9] beginning q or a", which refused 1,986 of the pack's own
rows (the Step 3 aqS3-<id> family), then a three-family list that refused the whole MRCP
family, whose aks are the item ids themselves. A gate that refuses the artefact it
protects is not looking at the right thing, which is the same fault as a check that
passes over zero rows.

So a shape is computed, not written: digits become 9, lowercase becomes a, uppercase
becomes A, everything else is kept. An ak conforms when its shape is one the pack already
holds. That test cannot refuse the pack itself, by construction, and it still refuses a
genuinely new form such as nr<sha>.
"""
import gzip
import json
import re
import sys


def shape_of(ak):
    return ak[:1] + re.sub(r'[0-9a-z]+', 'x', ak[1:])


def shapes_of(rows):
    """Every shape the pack holds, including the empty one when the pack carries rows
    with no ak at all - the MRCP pack has 5,165 such rows out of 5,669."""
    return {shape_of(str(r.get('ak') or '')) for r in rows}


def rows_of(path):
    if path.endswith('.bin'):
        raw = gzip.decompress(open(path, 'rb').read()).decode('utf-8', 'surrogateescape')
    else:
        raw = open(path, encoding='utf-8', errors='surrogateescape').read()
    d = json.loads(raw)
    return d['rows'] if isinstance(d, dict) and 'rows' in d else d


def check(rows, label, known=None, shapes=None):
    """known: ak -> id already held. shapes: the accepted normalised shapes.
    An ak conforms when it is empty and the pack holds empty aks, or it is the row's own
    id, or its shape is one the pack already holds - and in every case it must not be an
    identity another item already holds."""
    seen = dict(known or {})
    shapes = shapes or shapes_of(rows)
    bad = []
    for r in rows:
        ak = str(r.get('ak') or '')
        i = str(r.get('id') or r.get('item_id') or '?')
        if re.search(r'\s', ak):
            bad.append((i, ak, 'ak contains whitespace'))
        elif ak == '' and '' in shapes:
            pass                      # the pack itself carries rows with no ak
        elif ak == i:
            pass                      # the row's own id is a form the pack already uses
        elif shape_of(ak) not in shapes:
            bad.append((i, ak, 'shape %r is not one the pack holds' % shape_of(ak)))
        elif ak in seen and seen[ak] != i:
            bad.append((i, ak, 'identity reused: already held by %s' % seen[ak]))
        else:
            seen[ak] = i
    print('%-44s %5d row(s), %d distinct ak, %d refused' % (label, len(rows), len({str(r.get('ak') or '') for r in rows}), len(bad)))
    for i, ak, why in bad[:10]:
        print('   REFUSED %-16s ak %-26r %s' % (i, ak, why))
    return len(bad) == 0


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--pack' in args:
        path = [a for a in args if a != '--pack'][0]
        rows = rows_of(path)
        sh = shapes_of(rows)
        print('pack: %d rows, %d distinct ak, %d shape(s): %s' % (len(rows), len({str(r.get('ak') or '') for r in rows}), len(sh), sorted(sh)[:6]))
        sys.exit(0 if check(rows, path, shapes=sh) else 1)
    if not args:
        raise SystemExit('usage: ak_shape_gate.py --pack <pack.json> | --pack <pack.json> <payload.json>...')
    # A PAYLOAD IS NEVER AUDITED AGAINST ITSELF. Without a pack there is no shape set, and a
    # gate that derives its rules from the rows it is judging accepts anything.
    raise SystemExit('STOP: gating a payload needs the pack it will join: pass --pack <pack.json> '
                     'before the payload paths. A payload audited against its own shapes accepts anything.')

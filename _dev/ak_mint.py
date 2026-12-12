#!/usr/bin/env python3
"""Every row appended to the Step 1 bank carries ak, printed as it is stamped.

The served app keys a stored record by Le(item): it returns item.ak when the item has one, and
otherwise cs(stem, ask), a hash of the item's own text. So a row appended without ak is keyed by
its text, and any later text change moves that key and orphans the student's answered record for
it. The bank's own convention is ak = "aq" + id, which 5,529 of 5,529 served rows that carry an ak
follow exactly. Eleven rows went live on 2026-12-12 without one; this is the fix at the source.
"""


def stamp(rows, taken=()):
    """Set ak = "aq" + id on every row, print it, and refuse a collision or a foreign ak."""
    taken = set(t for t in taken if t)
    out = []
    for x in rows:
        want = 'aq' + str(x['id'])
        have = x.get('ak')
        if have and have != want:
            raise SystemExit('STOP: %s carries ak %r, not %r' % (x['id'], have, want))
        if want in taken:
            raise SystemExit('STOP: ak %r is already taken by another served row' % want)
        x['ak'] = want
        taken.add(want)
        print('  ak           %-16s %s' % (x['id'], want))
        out.append(x)
    return out

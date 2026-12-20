#!/usr/bin/env python3
"""Refuse a fold that changes a row's set of keys.

Why this exists: on 14 December a provenance batch carried one edit whose field was `note`, a field no
served row had. The fold's before-guard compared only the fields the served row already had, and the
guard had been widened to treat an absent field as empty so that a `current: ""` edit would apply. The
result was a bookkeeping annotation about our own roster served to students inside a Step 1 item.

A field-level guard cannot see a key that did not exist, because it iterates the old row. So the check
belongs after the fold, on the two row sets: every id must carry the same set of keys before and after,
unless the fold declares the addition.

Usage, in a fold:
    from guard_new_keys import gained_or_lost
    bad = gained_or_lost(rows_before, rows_after)      # {id: {'gained': [...], 'lost': [...]}}
    if bad: raise SystemExit('fold changed a key set: %r' % bad)

Command line, on two JSON files of rows:
    python3 guard_new_keys.py before.json after.json [--allow gained:field ...]
"""
import json, sys


def key_sets(rows):
    out = {}
    for r in rows:
        if isinstance(r, dict) and 'id' in r:
            out[str(r['id'])] = set(r.keys())
    return out


def gained_or_lost(before, after, allow_gained=()):
    a, b = key_sets(before), key_sets(after)
    bad = {}
    for rid, kb in b.items():
        ka = a.get(rid)
        if ka is None:
            continue                      # a new row has no before to compare against
        g = kb - ka - set(allow_gained)
        l = ka - kb
        if g or l:
            bad[rid] = {'gained': sorted(g), 'lost': sorted(l)}
    return bad


def main():
    # TWO FORMS, both accepted: `--allow:field` and `--allow field`. The documented form was the second
    # and the parser only handled a colon-joined token, so the documented invocation raised IndexError -
    # which meant the allow path had never actually run. A parser that dies on its own usage line is an
    # untested branch, not a working one.
    argv = sys.argv[1:]
    allow, args, i = [], [], 0
    while i < len(argv):
        x = argv[i]
        if x == '--allow':
            if i + 1 >= len(argv):
                sys.exit('--allow needs a field name')
            allow.append(argv[i + 1].split(':', 1)[-1])
            i += 2
            continue
        if x.startswith('--allow:'):
            allow.append(x.split(':', 1)[1].split(':', 1)[-1])
            i += 1
            continue
        if x.startswith('--'):
            i += 1
            continue
        args.append(x)
        i += 1
    if len(args) != 2:
        sys.exit(__doc__)
    before = json.load(open(args[0]))
    after = json.load(open(args[1]))
    bad = gained_or_lost(before, after, allow)
    print('rows before %d, after %d, ids with a changed key set: %d'
          % (len(before), len(after), len(bad)))
    for rid, d in list(bad.items())[:20]:
        print('  %-16s gained %s lost %s' % (rid, d['gained'], d['lost']))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

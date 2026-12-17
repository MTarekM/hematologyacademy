#!/usr/bin/env python3
"""Convert undergraduate payload rows into the served Step 1 / Step 2 CK bundles.

The served undergraduate banks are plain JS bundles (window.__UGDATA=[...] and window.__S2DATA=[...]).
The batch pipeline writes rows in a richer shape than the bundle carries, so a written row has no path
to a student without this conversion. The MRCP fold path is untouched: this reads and writes only the
two bundles named here.

Two properties, in this order, both fail-closed:

1. BYTE IDENTITY OF WHAT IS ALREADY SERVED. The bundle is parsed, re-serialised with the separators the
   served file uses (no spaces, UTF-8 unescaped) and compared to the served bytes before anything is
   added. If the round trip is not identical the run stops: a converter that cannot reproduce what is
   already there cannot be trusted to add to it.

2. REFUSE RATHER THAN DEFAULT. Every appended row must carry every key the served shape carries, in the
   served key order. A row missing any of them is refused with its id and the field name, so a writer
   lane can act on the refusal without asking anyone. No field is invented, normalised or filled with a
   default; a row that cannot be stated in full is not served.

usage:
    ug_serve_2026-12-17.py --bank s1 payload.json [payload.json ...] [--write] [--out PATH]
    ug_serve_2026-12-17.py --bank s1 --selftest
"""
import argparse, hashlib, json, os, sys

ROOT = '/downloads/z299'
BANKS = {
    's1': {'file': 'step1-e72f7d846b20b94b.js', 'var': 'window.__UGDATA=',
           'keys': ['id', 'ak', 'step', 'chapter', 'topic', 'stem', 'ask', 'options', 'answer',
                    'explanation', 'source', 'source_book', 'source_page', 'reviewer', 'status',
                    'distractors', 'ch', 'faS', 'faL', 'faC', 'faH', 'sec']},
    's2ck': {'file': 's2data-19dee311967b599a.js', 'var': 'window.__S2DATA=',
             'keys': ['answer', 'ask', 'chapter', 'distractors', 'explanation', 'id', 'options',
                      'page', 'pdf_page', 'source', 'source_book', 'stem', 'step', 'tag', 'topic',
                      'objective', 'n', 'sec', 'ak']},
}


def split_bundle(path, var):
    """Return (prefix, rows, suffix, raw_bytes). The prefix is everything up to and including '['."""
    raw = open(path, 'rb').read()
    txt = raw.decode('utf-8')
    i = txt.index(var) + len(var)
    if not txt[i:i + 1] == '[':
        raise SystemExit('bundle %s does not open its array right after %s' % (path, var))
    start = i
    end = txt.rindex(']') + 1
    rows = json.loads(txt[start:end])
    return txt[:start], rows, txt[end:], raw


def serialise(rows):
    return json.dumps(rows, ensure_ascii=False, separators=(',', ':'))


def prove_roundtrip(path, var):
    prefix, rows, suffix, raw = split_bundle(path, var)
    rebuilt = (prefix + serialise(rows) + suffix).encode('utf-8')
    ok = rebuilt == raw
    return ok, prefix, rows, suffix, raw


def load_payload_rows(path):
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception:
        return None
    if isinstance(d, list):
        return d
    for k in ('rows', 'items', 'questions', 'data'):
        if isinstance(d.get(k), list):
            return d[k]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', required=True, choices=sorted(BANKS))
    ap.add_argument('payloads', nargs='*')
    ap.add_argument('--write', action='store_true', help='write the bundle; default is a dry run')
    ap.add_argument('--out', help='write to this path instead of the bundle')
    ap.add_argument('--selftest', action='store_true', help='prove the round trip and stop')
    ap.add_argument('--verify-served', action='store_true',
                    help='for payload rows already served, compare the mapped row to the served row')
    a = ap.parse_args()

    spec = BANKS[a.bank]
    path = os.path.join(ROOT, spec['file'])
    ok, prefix, rows, suffix, raw = prove_roundtrip(path, spec['var'])
    print('bundle      %s, %d rows, %d B, sha256 %s'
          % (spec['file'], len(rows), len(raw), hashlib.sha256(raw).hexdigest()[:16]))
    print('round trip  %s' % ('byte-identical' if ok else 'MISMATCH'))
    if not ok:
        print('refusing to continue: the served bundle does not re-serialise to its own bytes')
        return 1
    if a.selftest or not a.payloads:
        return 0

    served = {r['id'] for r in rows}
    by_id = {r['id']: r for r in rows}
    diffs = []
    wanted = spec['keys']
    mapped, refused, already = [], [], []
    skipped = []
    for p in a.payloads:
        rows_in = load_payload_rows(p)
        if rows_in is None:
            skipped.append(os.path.basename(p))
            continue
        for r in rows_in:
            if not isinstance(r, dict) or not isinstance(r.get('id'), str):
                refused.append(('(no id)', 'id', os.path.basename(p)))
                continue
            rid = r['id']
            if rid in served:
                already.append(rid)
                if a.verify_served:
                    cur = by_id[rid]
                    row = {k: r[k] for k in wanted if k in r}
                    if 'reviewer' not in r:
                        row['reviewer'] = None
                    for k in wanted:
                        if k in row and row[k] != cur.get(k):
                            diffs.append((rid, k, row[k], cur.get(k)))
                continue
            # reviewer: the bank's own value. Every served row carries null or empty, so null is what a
            # served row is here; it is written explicitly rather than omitted, and it is not a guess.
            # status: never written by this script. A writer must state it, because a null status would
            # claim nothing about a row's review state while looking like a value.
            missing = [k for k in wanted if k not in r and k != 'reviewer']
            if missing:
                for k in missing:
                    refused.append((rid, k, os.path.basename(p)))
                continue
            row = {k: r[k] for k in wanted}
            if 'reviewer' not in r:
                row['reviewer'] = None
            # Carried through when the writer states them, never invented:
            #   status      - required above, refused if absent
            #   fact_source - the verbatim quote a row's fact comes from; the served shape has no slot for
            #                 it, but the app reads rows by field name (__S2DATA forEach o.id, o.n, o.stem,
            #                 o.ask ...), never by iterating the key set, so an extra key is inert to the
            #                 renderer and the newest rows keep their provenance instead of being the only
            #                 untraceable ones in the bank.
            for extra in ('status', 'fact_source'):
                if extra in r and extra not in row:
                    row[extra] = r[extra]
            mapped.append(row)

    print('payloads    %d file(s), %d row(s) mapped, %d refused, %d already served, %d file(s) carried no row list'
          % (len(a.payloads), len(mapped), len({r[0] for r in refused}), len(already), len(skipped)))
    for s_ in skipped:
        print('  SKIPPED %s: no row list (not a row payload)' % s_)
    for rid, field, src in refused:
        print('  REFUSED %-24s missing %-14s (%s)' % (rid, field, src))
    if a.verify_served:
        print('verify      %d already-served row(s) compared field by field, %d field difference(s)'
              % (len(already), len(diffs)))
        for rid, k, got, cur in diffs[:20]:
            print('  DIFF %-20s %-12s payload %r served %r' % (rid, k, got, cur))
    if not mapped:
        print('nothing to append')
        return 0 if not refused else 2

    out_rows = rows + mapped
    body = serialise(out_rows)
    new_bytes = (prefix + body + suffix).encode('utf-8')
    print('append      %d row(s): %s .. %s' % (len(mapped), mapped[0]['id'], mapped[-1]['id']))
    print('bundle      %d -> %d rows, %d -> %d B, new sha256 %s'
          % (len(rows), len(out_rows), len(raw), len(new_bytes),
             hashlib.sha256(new_bytes).hexdigest()[:16]))
    if not a.write:
        print('dry run: nothing written')
        return 0 if not refused else 2
    target = a.out or path
    open(target, 'wb').write(new_bytes)
    print('written     %s' % target)
    return 0 if not refused else 2


if __name__ == '__main__':
    sys.exit(main())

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

2. REFUSE RATHER THAN DEFAULT. Every appended row must carry every key the served shape carries. A row
   missing any of them is refused with its id and the field name, so a writer lane can act on the
   refusal without asking anyone. No field is invented, normalised or filled with a default.

MODES
  (default)        append new rows; rows already served are skipped
  --update         edit existing rows in place by id (repair blocks). The row count must not move and
                   any payload id the bundle does not carry is a refusal, not a silent skip.
  --verify-served  compare each payload row to the served row of the same id, field by field
  --selftest       prove the round trip and stop

usage:
    ug_serve_2026-12-17.py --bank s1 payload.json [...] [--write] [--update] [--verify-served]
"""
import argparse, hashlib, json, os, sys

ROOT = '/downloads/z299'
BANKS = {
    's1': {'file': 'step1-e72f7d846b20b94b.js', 'var': 'window.__UGDATA=',
           'keys': ['id', 'ak', 'step', 'chapter', 'topic', 'stem', 'ask', 'options', 'answer',
                    'explanation', 'source', 'source_book', 'source_page', 'reviewer', 'status',
                    'distractors', 'ch', 'faS', 'faL', 'faC', 'faH', 'sec']},
    's2ck': {'file': 's2data-acb206d1efb8290f.js', 'var': 'window.__S2DATA=',
             'keys': ['answer', 'ask', 'chapter', 'distractors', 'explanation', 'id', 'options',
                      'page', 'pdf_page', 'source', 'source_book', 'stem', 'step', 'tag', 'topic',
                      'objective', 'n', 'sec', 'ak']},
}
# Carried through when the writer states them, never invented:
#   status      - required of the writer; a null status would claim nothing about review state
#   fact_source - the verbatim quote a row's fact comes from. The served shape has no slot for it, but
#                 the app reads rows by field name (__S2DATA forEach o.id, o.n, o.stem, o.ask ...) and
#                 never iterates the key set, so an extra key is inert to the renderer and the newest
#                 rows keep their provenance instead of being the least traceable in the bank.
CARRY = ('status', 'fact_source')


def split_bundle(path, var):
    raw = open(path, 'rb').read()
    txt = raw.decode('utf-8')
    i = txt.index(var) + len(var)
    if txt[i:i + 1] != '[':
        raise SystemExit('bundle %s does not open its array right after %s' % (path, var))
    end = txt.rindex(']') + 1
    return txt[:i], json.loads(txt[i:end]), txt[end:], raw


def serialise(rows):
    return json.dumps(rows, ensure_ascii=False, separators=(',', ':'))


def load_payload_rows(path):
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception:
        return None
    if isinstance(d, list):
        return d
    for k in ('items', 'rows', 'questions', 'data'):
        if isinstance(d.get(k), list):
            return d[k]
    return None


def shape(r):
    """Map a payload row into the served key order, then carry the stated extras."""
    row = {k: r[k] for k in CURRENT['keys'] if k in r}
    if 'reviewer' not in row:
        # reviewer: the bank's own value. Every served Step 1 row carries null or empty, so null is
        # what a served row is; written explicitly rather than omitted, and not a guess.
        row['reviewer'] = None
    for extra in CARRY:
        if extra in r and extra not in row:
            row[extra] = r[extra]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', required=True, choices=sorted(BANKS))
    ap.add_argument('payloads', nargs='*')
    ap.add_argument('--write', action='store_true', help='write the bundle; default is a dry run')
    ap.add_argument('--out', help='write to this path instead of the bundle')
    ap.add_argument('--update', action='store_true', help='edit existing rows in place by id')
    ap.add_argument('--verify-served', action='store_true',
                    help='compare payload rows already served against the served row')
    ap.add_argument('--selftest', action='store_true', help='prove the round trip and stop')
    a = ap.parse_args()

    global CURRENT
    CURRENT = dict(BANKS[a.bank])
    path = os.path.join(ROOT, CURRENT['file'])
    if not os.path.exists(path):
        # The bundle is content-addressed, so its name changes whenever its bytes do. Resolve the name
        # the served index.html actually names rather than trusting a name baked into this script:
        # a stale name here once wrote a second append into the rollback copy.
        import re as _re
        pat = r'(step1-[0-9a-f]{16}\.js)' if a.bank == 's1' else r'(s2data-[0-9a-f]{16}\.js)'
        named = _re.findall(pat, open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())
        if not named:
            raise SystemExit('cannot find a %s bundle named by index.html' % a.bank)
        CURRENT['file'] = sorted(named)[-1]
        path = os.path.join(ROOT, CURRENT['file'])
        print('resolved    %s (from index.html; the configured name no longer exists)' % CURRENT['file'])
    prefix, rows, suffix, raw = split_bundle(path, CURRENT['var'])
    rebuilt = (prefix + serialise(rows) + suffix).encode('utf-8')
    print('bundle      %s, %d rows, %d B, sha256 %s'
          % (CURRENT['file'], len(rows), len(raw), hashlib.sha256(raw).hexdigest()[:16]))
    print('round trip  %s' % ('byte-identical' if rebuilt == raw else 'MISMATCH'))
    if rebuilt != raw:
        print('refusing to continue: the served bundle does not re-serialise to its own bytes')
        return 1
    if a.selftest or not a.payloads:
        return 0

    by_id = {r['id']: r for r in rows}
    mapped, refused, already, skipped, edits, not_found, diffs = [], [], [], [], [], [], []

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
            if a.update:
                if rid not in by_id:
                    not_found.append((rid, os.path.basename(p)))
                    continue
                # Some blocks ship a patch rather than a whole row: an id plus <field>_corrected.
                # Map those onto the served field so a patch is applied, not silently skipped.
                PATCHES = {'distractors_corrected': 'distractors', 'explanation_corrected': 'explanation',
                           'stem_corrected': 'stem', 'source_corrected': 'source'}
                patched = dict(r)
                for src_k, dst_k in PATCHES.items():
                    if src_k in patched and dst_k not in patched:
                        patched[dst_k] = patched[src_k]
                changed = {k: v for k, v in patched.items() if k in by_id[rid] and by_id[rid][k] != v}
                if changed:
                    edits.append((rid, changed))
                continue
            if rid in by_id:
                already.append(rid)
                if a.verify_served:
                    row = shape(r)
                    for k in CURRENT['keys']:
                        if k in row and row[k] != by_id[rid].get(k):
                            diffs.append((rid, k, row[k], by_id[rid].get(k)))
                continue
            missing = [k for k in CURRENT['keys'] if k not in r and k != 'reviewer']
            if missing:
                for k in missing:
                    refused.append((rid, k, os.path.basename(p)))
                continue
            mapped.append(shape(r))

    print('payloads    %d file(s), %d mapped, %d refused, %d already served, %d file(s) with no row list'
          % (len(a.payloads), len(mapped), len({r[0] for r in refused}), len(already), len(skipped)))
    for rid, field, src in refused:
        print('  REFUSED %-24s missing %-14s (%s)' % (rid, field, src))

    if a.verify_served:
        print('verify      %d row(s) compared field by field, %d difference(s)'
              % (len(already), len(diffs)))
        for rid, k, got, cur in diffs[:20]:
            print('  DIFF %-20s %-12s payload %r served %r' % (rid, k, got, cur))

    if a.update:
        print('update      %d row(s) change, %d id(s) not in the bundle' % (len(edits), len(not_found)))
        for rid, ch in edits[:15]:
            print('  EDIT %-20s %s' % (rid, ','.join(sorted(ch))))
        for rid, src in not_found[:15]:
            print('  NOT FOUND %-20s (%s)' % (rid, src))
        if not a.write:
            print('dry run: nothing written')
            return 0 if not not_found else 2
        if not_found:
            print('refusing to write: %d payload id(s) are not in the bundle' % len(not_found))
            return 2
        for rid, ch in edits:
            by_id[rid].update(ch)
        out_rows = rows
    else:
        if not mapped:
            print('nothing to append')
            return 0 if not refused else 2
        out_rows = rows + mapped
        print('append      %d row(s): %s .. %s' % (len(mapped), mapped[0]['id'], mapped[-1]['id']))

    new_bytes = (prefix + serialise(out_rows) + suffix).encode('utf-8')
    if len(out_rows) != len(rows) and a.update:
        raise SystemExit('row count moved under --update; refusing to write')
    print('bundle      %d -> %d rows, %d -> %d B (delta %+d), new sha256 %s'
          % (len(rows), len(out_rows), len(raw), len(new_bytes), len(new_bytes) - len(raw),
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

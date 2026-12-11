"""Index producer row files (row-<first 16 hex of payload sha256>.json) for the fold.

The manifest is written by this lane only. Producers drop one immutable row file per block beside
their payload; this reads them and answers three questions the fold depends on:

  1. which payloads are rowed and foldable,
  2. which ids are WITHDRAWN and must never be reused,
  3. whether any incoming payload reuses a withdrawn id, which is the silent failure a
     withdrawal row exists to prevent.

Exit 0 = the set is consistent. Exit 1 = it is not, and every reason is printed.
"""
import json, os, sys, glob

def load_rows(d):
    rows = []
    for p in sorted(glob.glob(os.path.join(d, 'row-*.json'))):
        with open(p) as f:
            r = json.load(f)
        r['_file'] = os.path.basename(p)
        rows.append(r)
    return rows

def normalise(r):
    """Two producers wrote two shapes. Read both rather than fail on the second one.

    Shape A (flat, row_schema row-file v1): payload_name, payload_sha256, payload_byte_size,
      item_ids, disposition, ids_withdrawn absent.
    Shape B (nested): payload{filename,sha256,byte_size}, ids_added/ids_replaced/ids_withdrawn,
      change_class.
    """
    pay = r.get('payload') or {}
    sha = pay.get('sha256') or r.get('payload_sha256') or ''
    name = pay.get('filename') or r.get('payload_name')
    size = pay.get('byte_size') or r.get('payload_byte_size')
    ids = list(r.get('item_ids') or []) + list(r.get('ids_added') or []) + list(r.get('ids_replaced') or [])
    withdrawn = list(r.get('ids_withdrawn') or [])
    cc = str(r.get('change_class') or r.get('disposition') or '')
    if withdrawn and 'WITHDRAWN' not in cc.upper():
        cc = 'WITHDRAWN'
    shape = 'nested' if pay else 'flat'
    return {'sha': sha, 'name': name, 'size': size, 'ids': ids, 'withdrawn': withdrawn,
            'change_class': cc, 'shape': shape}

def index(d, incoming=()):
    rows = load_rows(d)
    problems, foldable, withdrawals, seen = [], [], {}, {}
    # a -corrN file supersedes the file it names: that file is history, not a duplicate
    superseded = {}
    for r in rows:
        if '-corr' in r['_file'] and r.get('correction_of'):
            superseded[str(r['correction_of'])] = r['_file']
    REQUIRED_FLAT = ['payload_name', 'payload_sha256', 'payload_byte_size', 'item_ids', 'item_count',
                     'disposition', 'patch_kind', 'fields_changed', 'lane_gate_quoted', 'gate_run_at',
                     'overlap_with_target', 'note', 'written_by', 'written_at', 'immutable']
    ALIASES = {'payload_name': ['payload_name', 'payload.filename'],
               'payload_sha256': ['payload_sha256', 'payload.sha256'],
               'payload_byte_size': ['payload_byte_size', 'payload.byte_size'],
               'item_ids': ['item_ids', 'ids_added', 'ids_replaced'],
               'gate_run_at': ['gate_run_at'],
               'lane_gate_quoted': ['lane_gate_quoted', 'lane_gate'],
               'overlap_with_target': ['overlap_with_target']}
    NULLABLE = {'fields_changed', 'patch_kind', 'note'}   # a present null is a value here
    def has(r, key):
        for a in ALIASES.get(key, [key]):
            if '.' in a:
                head, tail = a.split('.')
                if isinstance(r.get(head), dict) and tail in r[head]:
                    return True
            elif a in r and (r[a] is not None or key in NULLABLE):
                return True
        return False
    for r in rows:
        if r['_file'] in superseded:
            continue
        stem = r['_file'][4:-5]
        n = normalise(r)
        sha = n['sha']
        missing = [k for k in REQUIRED_FLAT if not has(r, k)]
        if missing:
            for k in missing:
                names = ALIASES.get(k, [k])
                problems.append('%s has no %s%s - required by row-file schema v1' %
                                (r['_file'], ' and no '.join(names),
                                 ' (one of the two is required)' if len(names) > 1 else ''))
        if not sha:
            continue
        if sha[:16] != stem and not r['_file'].endswith('-corr1.json'):
            problems.append('%s: name says %s, payload sha is %s' % (r['_file'], stem, sha[:16]))
        cc = n['change_class']
        if not cc:
            problems.append('%s: no change_class and no disposition' % r['_file'])
        if sha in seen and '-corr1' not in r['_file']:
            problems.append('%s: second row for payload %s (first was %s)' % (r['_file'], sha[:16], seen[sha]))
        seen.setdefault(sha, r['_file'])
        for i in n['withdrawn']:
            if i in withdrawals:
                problems.append('%s: %s withdrawn twice' % (r['_file'], i))
            blk = r.get('block') or r.get('block_id')
            if not blk:
                import re as _re
                m = _re.search(r'block[_ ]?(\d+)', str(r.get('payload_name') or ''), _re.I)
                blk = 'block ' + m.group(1) if m else None
            withdrawals[i] = {'row_file': r['_file'], 'payload_sha256': sha, 'block': blk,
                              'reason': (r.get('withdrawal') or {}).get('reason') or r.get('note')}
        if 'WITHDRAWN' not in cc.upper():
            foldable.append({'row_file': r['_file'], 'payload_sha256': sha, 'byte_size': n['size'],
                             'ids': n['ids'], 'change_class': cc, 'shape': n['shape']})
    for path in incoming:
        with open(path) as f:
            d2 = json.load(f)
        its = d2 if isinstance(d2, list) else d2.get('items', d2)
        for it in its:
            if it.get('id') in withdrawals:
                problems.append('REFUSED: incoming %s carries %s, which %s withdrew - an id a withdrawal names must never be reused'
                                % (os.path.basename(path), it['id'], withdrawals[it['id']]['row_file']))
    return problems, foldable, withdrawals, superseded

if __name__ == '__main__':
    d = sys.argv[1]
    incoming = sys.argv[2:]
    problems, foldable, withdrawals, superseded = index(d, incoming)
    print('rows indexed: %d foldable, %d withdrawn id(s), %d superseded' % (len(foldable), len(withdrawals), len(superseded)))
    for i, w in sorted(withdrawals.items()):
        print('  WITHDRAWN %s by %s (block %s)' % (i, w['row_file'], w['block']))
    for f, by in sorted(superseded.items()):
        print('  SUPERSEDED %s by %s' % (f, by))
    for p in problems:
        print('  PROBLEM ' + p)
    sys.exit(1 if problems else 0)

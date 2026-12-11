#!/usr/bin/env python3
"""Build the Step 1 chunk from the served chunk plus the chapters in a manifest.

Rules, all enforced here rather than remembered:
  * The base is the chunk index.html currently names. Its sha256 is recorded in the
    manifest and the build refuses to run if the served chunk has moved.
  * Every chapter file is pinned by sha256 and by item count. A file whose sha256 does
    not match is refused; a path alone never qualifies, because a path can resolve to an
    older copy.
  * A chapter entry with no sha256 (status awaiting-file) is reported and skipped; the
    build will not pack a file nobody pinned.
  * Only fields the served items already carry are taken from a chapter, minus the
    structural ones (n, ch, sec, distractors, qn). The item key set never changes.
  * Output is content-addressed: the chunk is named md5(body)[:8] and the registry is
    written with no trailing semicolon, its counts equal to the chunk's.
"""
import argparse, hashlib, json, os, re, sys, collections

STRUCT = {'n', 'ch', 'sec', 'distractors', 'qn'}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def served_chunk_name():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = re.findall(r'step1-[0-9a-f]+\.js', html)
    if len(set(names)) != 1:
        raise SystemExit('index.html names %r Step 1 chunks; refusing' % sorted(set(names)))
    return names[0]


def load_items(path):
    t = open(path, encoding='utf-8').read()
    return json.loads(t[t.index('['):t.rindex(']') + 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', default=os.path.join(ROOT, 'dev', 'step1-chapters-2026-12-09.json'))
    ap.add_argument('--write', action='store_true', help='write the chunk and registry')
    ap.add_argument('--set-base', action='store_true', help='record the served chunk sha256 as the base')
    ap.add_argument('--map', default='dev/step1-id-n-map.json', help='frozen id to n map')
    ap.add_argument('--update-map', action='store_true', help='add ids new to this build to the map')
    a = ap.parse_args()

    man = json.load(open(a.manifest, encoding='utf-8'))
    name = served_chunk_name()
    path = os.path.join(ROOT, name)
    digest = sha256(path)
    base = man['base']
    print('served chunk %s sha256 %s' % (name, digest))
    if a.set_base:
        base['served_chunk'] = name
        base['served_chunk_sha256'] = digest
        json.dump(man, open(a.manifest, 'w', encoding='utf-8'), indent=1)
        print('base recorded in %s' % a.manifest)
    elif base.get('served_chunk_sha256') != digest:
        raise SystemExit('REFUSING: served chunk is not the recorded base (%s)' % base.get('served_chunk_sha256'))

    items = load_items(path)
    print('base items %d' % len(items))
    idx = {x['id']: i for i, x in enumerate(items)}
    if len(idx) != len(items):
        raise SystemExit('duplicate ids in the served chunk')

    # n is the number a student's saved block answers are keyed to, so it must never
    # move for an id that already exists. The map is frozen in the repo and this build
    # refuses to write a chunk that renumbers anything.
    map_path = a.map if os.path.isabs(a.map) else os.path.join(ROOT, a.map)
    nmap = {}
    if os.path.exists(map_path):
        nm = json.load(open(map_path, encoding='utf-8'))
        nmap = {k: int(v) for k, v in (nm.get('ids') or {}).items()}
    base_n = {x['id']: x.get('n') for x in items}
    nxt = max(nmap.values()) + 1 if nmap else 1
    new_ids = [x['id'] for x in items if x['id'] not in nmap]
    for x in items:
        if x['id'] in nmap:
            x['n'] = nmap[x['id']]
    for x in items:
        if x['id'] in new_ids:
            x['n'] = nxt
            nxt += 1
    renumbered = sorted(i for i in base_n if i in nmap and base_n[i] != nmap[i])
    print('n map %s: %d ids frozen, renumbered %d, new ids %d'
          % (os.path.basename(map_path), len(nmap), len(renumbered), len(new_ids)))
    if renumbered:
        print('REFUSING: the map would renumber %d id(s) that already exist: %s'
              % (len(renumbered), renumbered[:10]))
        raise SystemExit(3)

    total_changed = 0
    for ch in man['chapters']:
        label = ch.get('chapter') or ch.get('code')
        if not ch.get('sha256'):
            print('%-16s SKIPPED: no sha256 pinned (status %s)' % (label, ch.get('status')))
            continue
        fp = ch['path']
        if not os.path.exists(fp):
            raise SystemExit('REFUSING: %s is missing (%s)' % (fp, label))
        dig = sha256(fp)
        if dig != ch['sha256']:
            raise SystemExit('REFUSING: %s sha256 %s does not match the pinned %s' % (label, dig, ch['sha256']))
        rows = json.load(open(fp, encoding='utf-8'))
        rows = rows['items'] if isinstance(rows, dict) else rows
        if ch.get('items') and len(rows) != ch['items']:
            raise SystemExit('REFUSING: %s has %d rows, manifest says %d' % (label, len(rows), ch['items']))
        all_fields = (set().union(*[set(r) for r in rows]) & set().union(*[set(x) for x in items])) - STRUCT
        apply_fields = ch.get('apply_fields')
        take = set(apply_fields) if apply_fields else all_fields
        unapplied = all_fields - take
        changed = collections.Counter()
        blocked = collections.Counter()
        blocked_ids = set()
        touched = 0
        exclude = set(ch.get('exclude_ids') or [])
        if exclude:
            rot = exclude - {r['id'] for r in rows}
            if rot:
                raise SystemExit('REFUSING: excluded ids absent from %s, so the exclusion has rotted: %s'
                                 % (label, sorted(rot)))
        excluded = set()
        for r in rows:
            i = idx.get(r['id'])
            if i is None:
                continue
            if r['id'] in exclude:
                excluded.add(r['id'])
                continue
            for k in take:
                if k in r and items[i].get(k) != r[k]:
                    changed[k] += 1
                    items[i][k] = r[k]
                    touched += 1
            for k in unapplied:
                if k in r and items[i].get(k) != r[k]:
                    blocked[k] += 1
                    blocked_ids.add(r['id'])
        matched = sum(1 for r in rows if r['id'] in idx)
        changed_ids = {r['id'] for r in rows if r['id'] in idx and any(k in r and items[idx[r['id']]].get(k) == r.get(k) for k in take)}
        print('%-16s rows %4d matched %4d  applied %s' % (label, len(rows), matched, dict(changed)))
        if excluded:
            print('%-16s excluded by the manifest, not applied: %d %s' % ('', len(excluded), sorted(excluded)))
        if blocked:
            print('%-16s NOT APPLIED (would change %d ids): %s' % ('', len(blocked_ids), dict(blocked)))
            if ch.get('refuse_on_other_fields'):
                print('%-16s those fields are listed in the manifest as not applied; the build continues with %s only' % ('', sorted(take)))
        missing = [r['id'] for r in rows if r['id'] not in idx]
        if missing:
            print('%-16s %d ids in the file are absent from the served chunk: %s' % ('', len(missing), missing[:5]))
        total_changed += touched

    base_ids = {x['id'] for x in load_items(path)}
    out_ids = {x['id'] for x in items}
    dropped = sorted(base_ids - out_ids)
    if dropped or len(items) != len(base_ids):
        print('REFUSING: this build would drop %d id(s) that the served chunk carries: %s'
              % (len(dropped), dropped[:20]))
        raise SystemExit(2)
    print('id count unchanged: %d in, %d out, nothing dropped' % (len(base_ids), len(items)))

    imm = [x for x in items if x.get('faH') == 'Immunology']
    print('items %d  Immunology %d  Immunology topics %d' % (len(items), len(imm), len({x.get('topic') for x in imm})))

    if not a.write:
        print('DRY RUN: nothing written')
        return

    body = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'))
    md5 = hashlib.md5(body.encode()).hexdigest()
    out = 'step1-%s.js' % md5[:8]
    open(os.path.join(ROOT, out), 'w', encoding='utf-8').write(body)
    print('wrote %s %d bytes md5 %s' % (out, len(body), md5))

    regs = sorted(f for f in os.listdir(ROOT) if re.match(r'registry-[0-9a-f]{8}\.js$', f))
    reg = json.loads(open(os.path.join(ROOT, base['served_registry']), encoding='utf-8').read().split('=', 1)[1])
    counts = collections.Counter(x.get('faH') for x in items)
    reg['items'] = len(items)
    ug = reg['banks']['ug']
    ug['items'] = len(items)
    for mod in ug['sections'][0]['modules']:
        mod['count'] = counts.get(mod['ch'], 0)
    ug['sections'][0]['total'] = len(items)
    if sum(m['count'] for m in ug['sections'][0]['modules']) != len(items):
        raise SystemExit('REFUSING: registry chapter counts do not sum to the chunk item count')
    rbody = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    rmd5 = hashlib.md5(rbody.encode()).hexdigest()
    rout = 'registry-%s.js' % rmd5[:8]
    open(os.path.join(ROOT, rout), 'w', encoding='utf-8').write(rbody)
    print('wrote %s %d bytes' % (rout, len(rbody)))
    print('next: point index.html at %s and %s, then deploy.py --build --check' % (out, rout))
    if a.update_map and new_ids:
        for x in items:
            if x['id'] in new_ids:
                nmap[x['id']] = x['n']
        nm = {'note': 'Frozen id to n map for the Step 1 chunk. n is the number the app keys a student block answer to, so it must never move for an id that already exists. New ids take the next numbers after the highest value here.',
              'frozen_from': out, 'count': len(nmap), 'next': max(nmap.values()) + 1, 'ids': nmap}
        json.dump(nm, open(map_path, 'w', encoding='utf-8'), indent=0)
        print('map updated: %d ids, next %d' % (len(nmap), nm['next']))


if __name__ == '__main__':
    main()

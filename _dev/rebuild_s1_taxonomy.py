#!/usr/bin/env python3
"""Derive the Step 1 subtopic registry from the FINAL rows, not from the old registry.

usage:
  rebuild_s1_taxonomy.py control [--chunk F] [--taxonomy F]
      Recompute the chapters block from the served rows and assert it equals the block the
      served taxonomy already carries. This is the control: if the instrument cannot
      reproduce a population where both sides are known good, it is not promoted.
  rebuild_s1_taxonomy.py build --chunk F --taxonomy F --delta D [--out DIR] [--write]
      Apply a delta to the assignments, recompute every chapter count from the rows, report
      drift in both directions, and write a new content-addressed taxonomy file.

WHY: the rows do not carry the subtopic. The taxonomy file is the only owner of the
id-to-subtopic mapping, so it can drift from the chunk and nothing in the chunk will show
it. Tonight's drift was twelve rows with no assignment and five assignments with no row.
A delta applied to the old file inherits that drift silently; deriving the counts from the
rows makes it visible on every build.

RULES, enforced rather than remembered:
  * A delta update whose id is not in the final rows is refused, naming the id.
  * A delta update whose chapter disagrees with the row's own chapter is refused.
  * A delta update whose subtopic is not already used in that chapter is reported, not
    refused: a new subtopic is legitimate but it changes the chapter's vocabulary, and a
    person should see it in the output rather than discover it in the app.
  * An assignment whose id is not in the rows is KEPT and reported. Dropping it would lose
    the only record of that item's subtopic; a row that returns later would come back
    unfiled with no trace of why.
  * Output is content-addressed md5(body)[:8] with the counts equal to the chunk's, and the
    file is written without a trailing semicolon, the way the served one is.
"""
import argparse, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVED_CHUNK = os.path.join(ROOT, 'step1-2573c83e277bebc1.js')
SERVED_TAX = os.path.join(ROOT, 'step1-subtopics-bfb0092ead04.js')


def load_rows(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('['):s.rindex(']') + 1])


def load_tax(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('{'):].rstrip().rstrip(';'))


def chapter_of(row):
    return row.get('chapter') or row.get('ch')


def counts(rows, assignments, unfiled):
    """Recompute the chapters block from the rows themselves."""
    by_chapter = {}
    for r in rows:
        by_chapter.setdefault(chapter_of(r), []).append(r['id'])
    unfiled_ids = {u['id'] for u in unfiled}
    block = {}
    for ch, ids in by_chapter.items():
        filed = [i for i in ids if i in assignments]
        groups = {}
        for i in filed:
            groups[assignments[i]] = groups.get(assignments[i], 0) + 1
        block[ch] = {
            'items': len(ids),
            'filed': len(filed),
            'unfiled': len([i for i in ids if i in unfiled_ids]),
            'subtopic_count': len(groups),
            'smallest_group': min(groups.values()) if groups else 0,
            'largest_group': max(groups.values()) if groups else 0,
        }
    return block


def control(chunk, taxonomy):
    rows = load_rows(chunk)
    tax = load_tax(taxonomy)
    mine = counts(rows, tax['assignments'], tax.get('unfiled', []))
    theirs = tax['chapters']
    ok = True
    for ch in sorted(set(mine) | set(theirs)):
        a, b = mine.get(ch), theirs.get(ch)
        if a is None or b is None:
            print('CHAPTER ONLY ON ONE SIDE', ch, 'mine' if a else 'theirs'); ok = False; continue
        for f in ('items', 'filed', 'unfiled', 'subtopic_count', 'smallest_group', 'largest_group'):
            if a[f] != b[f]:
                print('MISMATCH %-34s %-16s mine %-5s theirs %-5s' % (ch[:34], f, a[f], b[f]))
                ok = False
    print('chapters compared:', len(mine), '| rows:', len(rows), '| assignments:', len(tax['assignments']))
    print('CONTROL', 'PASSED' if ok else 'FAILED')
    return 0 if ok else 1


def build(chunk, taxonomy, delta, outdir, write):
    rows = load_rows(chunk)
    tax = load_tax(taxonomy)
    row_chapter = {chapter_of(r): True for r in rows}
    ids = {r['id']: chapter_of(r) for r in rows}
    assignments = dict(tax['assignments'])
    unfiled = list(tax.get('unfiled', []))

    d = json.load(open(delta, encoding='utf-8'))
    want_base = d.get('expected_base_script')
    if want_base and want_base != os.path.basename(taxonomy):
        print('REFUSED: the delta expects base %s but the taxonomy given is %s'
              % (want_base, os.path.basename(taxonomy)))
        return 1
    updates = d.get('updates')
    if updates is None:
        # a bare map, either {"assignments": {id: subtopic}} or {id: subtopic}
        m = d.get('assignments') if isinstance(d.get('assignments'), dict) else None
        if m is None:
            m = {k: v for k, v in d.items() if isinstance(v, str) and k.startswith(('s1-', 's2', 'ug'))}
        updates = [{'id': k, 'chapter': None, 'subtopic': v} for k, v in m.items()]
    if not updates:
        print('delta carries no updates'); return 2

    vocab = {}
    for i, sub in assignments.items():
        ch = ids.get(i)
        if ch:
            vocab.setdefault(ch, set()).add(sub)

    refused = []
    applied = []
    new_subtopics = []
    for u in updates:
        i = u['id']
        if i not in ids:
            refused.append((i, 'not in the final rows')); continue
        ch = u.get('chapter')
        if ch and ch != ids[i]:
            refused.append((i, 'chapter %r but the row is %r' % (ch, ids[i]))); continue
        sub = u['subtopic']
        if sub not in vocab.get(ids[i], set()):
            new_subtopics.append((i, sub))
        if assignments.get(i) == sub:
            applied.append((i, sub, 'no change'))
        else:
            applied.append((i, sub, assignments.get(i) or '(none)'))
            assignments[i] = sub

    if refused:
        for i, why in refused:
            print('REFUSED', i, why)
        print('build refused: %d update(s) do not fit the final rows' % len(refused))
        return 1

    mine = counts(rows, assignments, unfiled)
    theirs = tax['chapters']
    drift = []
    for ch in sorted(set(mine) | set(theirs)):
        a, b = mine.get(ch, {}), theirs.get(ch, {})
        for f in ('items', 'filed', 'unfiled', 'subtopic_count', 'smallest_group', 'largest_group'):
            if a.get(f) != b.get(f):
                drift.append((ch, f, b.get(f), a.get(f)))

    orphan = sorted(i for i in assignments if i not in ids)
    unassigned = sorted(i for i in ids if i not in assignments)

    print('rows %d | assignments %d -> %d | unfiled %d' % (len(rows), len(tax['assignments']), len(assignments), len(unfiled)))
    print('delta: %d update(s), %d applied (%d changed, %d already equal)'
          % (len(updates), len(applied), len([a for a in applied if a[2] != 'no change']),
             len([a for a in applied if a[2] == 'no change'])))
    for i, sub, was in applied:
        print('   %-16s %-58s was %s' % (i, sub[:58], was))
    if new_subtopics:
        print('subtopics new to their chapter (legitimate, but check the vocabulary):')
        for i, sub in new_subtopics:
            print('   ', i, sub)
    print('drift, before -> after, every chapter field that moved:')
    if not drift:
        print('   none')
    for ch, f, before, after in drift:
        print('   %-34s %-15s %s -> %s' % (ch[:34], f, before, after))
    unfiled_ids = {u['id'] for u in unfiled}
    neither = [i for i in unassigned if i not in unfiled_ids]
    print('rows with neither an assignment nor an unfiled record: %d %s' % (len(neither), neither[:6]))
    print('rows recorded unfiled: %d | rows with no assignment at all: %d' % (len(unfiled_ids), len(unassigned)))
    print('assignments with no row (kept): %d %s' % (len(orphan), orphan[:6]))

    # containment against the taxonomy this build started from: what moved, and nothing else
    added = sorted(set(assignments) - set(tax['assignments']))
    changed = sorted(i for i in set(assignments) & set(tax['assignments'])
                     if assignments[i] != tax['assignments'][i])
    removed = sorted(set(tax['assignments']) - set(assignments))
    print('containment: assignments +%d -%d changed %d %s'
          % (len(added), len(removed), len(changed), added + changed))
    if removed:
        print('REFUSED: this build would drop assignments: %s' % removed); return 1
    if len(added) != len([a for a in applied if a[2] != 'no change']) + len([a for a in applied if a[2] == 'no change']):
        print('note: added %d keys for %d applied updates' % (len(added), len(applied)))
    assert unfiled == list(tax.get('unfiled', [])), 'unfiled moved'
    print('containment: unfiled identical (%d), schema_version and target_field identical' % len(unfiled))

    body = {
        'schema_version': tax['schema_version'],
        'target_field': tax['target_field'],
        'base': dict(tax['base']),
        'patches': list(tax['patches']) + [{'file': os.path.basename(delta),
                                            'sha256': hashlib.sha256(open(delta, 'rb').read()).hexdigest()}],
        'chapters': mine,
        'assignments': dict(sorted(assignments.items())),
        'unfiled': unfiled,
    }
    text = 'window.__S1SUBTOPICS=' + json.dumps(body, ensure_ascii=False, separators=(',', ':')) + '\n'
    name = 'step1-subtopics-%s.js' % hashlib.md5(text.encode()).hexdigest()[:8]
    print('out  %s  %d B  assignments %d  chapters %d' % (name, len(text.encode()), len(assignments), len(mine)))
    if write:
        path = os.path.join(outdir, name)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        print('wrote', path)
    else:
        print('dry run: nothing written')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['control', 'build'])
    ap.add_argument('--chunk', default=SERVED_CHUNK)
    ap.add_argument('--taxonomy', default=SERVED_TAX)
    ap.add_argument('--delta')
    ap.add_argument('--out', default=ROOT)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    if a.mode == 'control':
        return control(a.chunk, a.taxonomy)
    if not a.delta:
        ap.error('build needs --delta')
    return build(a.chunk, a.taxonomy, a.delta, a.out, a.write)


if __name__ == '__main__':
    sys.exit(main())

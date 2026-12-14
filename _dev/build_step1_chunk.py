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
  * n comes from the served bytes and is never assigned or changed here. There is no
    id-to-n map: n is already on every served item, and the second copy of it
    (_dev/step1-id-n-map.json) drifted 3,380 rows from the served chunk before it was
    deleted on 2026-12-14. A map that is absent cannot renumber anything.
  * An excluded id must carry a reason in the manifest's exclude_reasons. A rotted
    exclusion and an unexplained one are the same defect, so both refuse.
  * The registry is opened, parsed and checked BEFORE anything is written, so a run
    cannot leave a chunk in the repo that no registry names.
  * Output is content-addressed: the chunk and the registry are named sha256[:16] of the
    bytes actually written, which is the convention the served tree resolves.

THE FIVE REFUSALS ARE THE SPECIFICATION. Each protects against one named fault, and a
maintainer who keeps only the passing path deletes the evidence that these were ever
found. Do not remove them as noise:
  1. STALE BASE - the manifest records the sha256 of the served chunk it was built
     against. If index.html now names a different chunk, the build refuses instead of
     packing chapters onto a base nobody checked.
  2. MISSING REGISTRY - the registry named by the manifest is opened, parsed and checked
     BEFORE anything is written. The old order wrote the chunk first, so a missing
     registry left a new chunk in the repo that nothing named.
  3. ROTTED EXCLUSION - an excluded id that is absent from the chapter file means the
     exclusion no longer describes that file. Refuse rather than carry a rule that has
     silently stopped applying.
  4. UNREASONED EXCLUSION - an excluded id with no entry in exclude_reasons. A rotted
     exclusion and an unexplained one are the same defect: nobody can audit either.
  5. OLD FIELD NAME - refuse_on_other_fields only ever decided whether a sentence was
     printed and refused nothing. A manifest still carrying it is refused by name so the
     name cannot go on promising a guard that does not exist.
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
    ap.add_argument('--manifest', default=os.path.join(ROOT, '_dev', 'step1-chapters-2026-12-09.json'))
    ap.add_argument('--write', action='store_true', help='write the chunk and registry')
    ap.add_argument('--set-base', action='store_true', help='record the served chunk sha256 as the base')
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

    # n is not touched. It is read from the served bytes and written back unchanged, so
    # no id can be renumbered by this build; the counts below are the evidence for that.
    with_n = sum(1 for x in items if isinstance(x.get('n'), int))
    without = sum(1 for x in items if x.get('n') is None)
    nokey = sum(1 for x in items if 'n' not in x)
    print('n from the served bytes: %d items, %d numbered, %d null, %d without the key, 0 reassigned'
          % (len(items), with_n, without, nokey))

    total_changed = 0
    for ch in man['chapters']:
        label = ch.get('chapter') or ch.get('code')
        if 'refuse_on_other_fields' in ch:
            raise SystemExit('REFUSING: %s uses refuse_on_other_fields, which never refused anything; '
                             'rename it to report_unapplied_fields in the manifest' % label)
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
            reasons = ch.get('exclude_reasons') or {}
            unreasoned = sorted(i for i in exclude if not (reasons.get(i) or '').strip())
            if unreasoned:
                raise SystemExit('REFUSING: %s excludes %d id(s) with no reason in exclude_reasons: %s'
                                 % (label, len(unreasoned), unreasoned))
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
        print('%-16s rows %4d matched %4d  applied %s' % (label, len(rows), matched, dict(changed)))
        if excluded:
            print('%-16s excluded by the manifest, not applied: %d %s' % ('', len(excluded), sorted(excluded)))
        if blocked:
            print('%-16s NOT APPLIED (would change %d ids): %s' % ('', len(blocked_ids), dict(blocked)))
            if ch.get('report_unapplied_fields'):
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

    # v2, 2026-12-14: THE SECTION LABEL IS DERIVED, NOT STORED, AND STEP'S TYPE IS NORMALISED.
    # sec and step were two stored descriptions of which exam a row belongs to, and on the served
    # chunk of 2026-12-14 they disagreed on 3,124 of 5,615 rows: 2,337 carried sec and no step,
    # 787 carried step and no sec, 185 carried neither, and 18 carried step as a NUMBER where a
    # filter comparing to the string "1" misses it silently. Neither field is read at serve time -
    # __poolExtraRaw assigns sec "ug" to every row it takes from __UGDATA, and the deck builder
    # assigns "usmle2"/"usmle3" from step for pack rows - so the two copies were free to drift.
    # The label is now computed from the collection this build is writing, and the drift cannot
    # recur because there is no second copy left to disagree with.
    sec_label = man.get('derive_sec')
    sec_changed = 0
    step_retyped = 0
    step_absent = 0
    if sec_label:
        for it in items:
            if it.get('sec') != sec_label:
                it['sec'] = sec_label
                sec_changed += 1
            st = it.get('step')
            if isinstance(st, int):
                it['step'] = str(st)
                step_retyped += 1
            elif st is None:
                step_absent += 1
        print('derive_sec %r from the collection this build writes: %d row(s) changed, %d already correct'
              % (sec_label, sec_changed, len(items) - sec_changed))
        print('step type normalised to string: %d row(s) retyped' % step_retyped)
        print('step absent, REPORTED AND NOT REPAIRED: %d row(s) of %d (%.1f%%). A row whose step we do not '
              'know is a fact about the bank; inventing one would make the bank look tidier than it is.'
              % (step_absent, len(items), 100.0 * step_absent / len(items)))
    else:
        print('derive_sec: NOT DECLARED in the manifest, so no section label was derived and sec is whatever '
              'the base carried. NOT A PASS if this manifest was meant to normalise the label.')

    imm = [x for x in items if x.get('faH') == 'Immunology']
    print('items %d  Immunology %d  Immunology topics %d' % (len(items), len(imm), len({x.get('topic') for x in imm})))

    # The registry is regenerated here, from the chunk bytes this run writes, before
    # anything is written. The old order wrote the chunk first and opened the registry
    # afterwards, so a missing registry left a new chunk in the repo that nothing named;
    # and the registry itself was written only when a fold ran, so it drifted from the
    # chunk it describes (5,616 items over a 5,615-item chunk, naming a chunk two
    # generations older). Counts are derived from the bytes below, never accumulated.
    reg_name = base['served_registry']
    reg_path = os.path.join(ROOT, reg_name)
    if not os.path.exists(reg_path):
        raise SystemExit('REFUSING: the manifest names registry %s, which is not in the tree; '
                         'nothing written' % reg_name)
    served_reg = json.loads(open(reg_path, encoding='utf-8').read().split('=', 1)[1])
    modules = served_reg['banks']['ug']['sections'][0]['modules']
    ch_counts = collections.Counter(x.get('ch') for x in items)
    unknown = sorted(k for k in ch_counts if k not in {m['ch'] for m in modules})
    if unknown:
        raise SystemExit('REFUSING: %d chapter(s) in the chunk have no module in registry %s: %s'
                         % (len(unknown), reg_name, unknown))
    new_modules = [{'ch': m['ch'], 'count': ch_counts.get(m['ch'], 0)} for m in modules]
    if sum(m['count'] for m in new_modules) != len(items):
        raise SystemExit('REFUSING: registry chapter counts sum to %d, chunk holds %d'
                         % (sum(m['count'] for m in new_modules), len(items)))

    body = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    b = body.encode('utf-8')
    out = 'step1-%s.js' % hashlib.sha256(b).hexdigest()[:16]
    reg = {'generated_by': '_dev/build_step1_chunk.py', 'items': len(items),
           'banks': {'ug': {'bank': out, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': new_modules, 'total': len(items)}],
                            'packed_by': '_dev/build_step1_chunk.py'}}}
    rbody = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'), ensure_ascii=False)
    rb = rbody.encode('utf-8')
    rout = 'registry-%s.js' % hashlib.sha256(rb).hexdigest()[:16]
    print('would write %s %d bytes' % (out, len(b)))
    print('would write %s %d bytes, %d modules summing to %d' % (rout, len(rb), len(new_modules), sum(m['count'] for m in new_modules)))

    if not a.write:
        print('DRY RUN: nothing written')
        return

    open(os.path.join(ROOT, out), 'wb').write(b)
    open(os.path.join(ROOT, rout), 'wb').write(rb)
    print('wrote %s and %s' % (out, rout))
    print('next: point index.html at %s and %s, then deploy.py --build --check' % (out, rout))


if __name__ == '__main__':
    main()

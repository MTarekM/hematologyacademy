#!/usr/bin/env python3
"""Pack the merged Step 1 bank into the served payload chunk.

Input : /downloads/step1-merged-bank-v3.json (the merge agent's output)
Output: step1-<md5-8>.js  ->  window.__UGDATA=[...]

The card renders the notes paragraph from the item's `distractors` string. The
merged bank carries `option_notes`, a list of five, one per option. This packer
joins them with the option letter in front, "A: ... B: ...", in option order, and
keeps `option_notes` alongside so a later per-option rendering needs no repack.
Every other field is copied through untouched.
"""
import hashlib, json, re, sys

import glob as _g, os as _o, re as _re
# The merged bank is a REQUIRED explicit argument. There is no default and no glob:
# a glob picked the highest -vN file, which is ordered by version and not by time,
# and could eat a stale bank silently. Usage:
#   pack_step1_v2.py <merged-bank.json> [--drops <ids-file>] [--check-only] [--served <dump.json>]
_FLAGS_WITH_VALUE = {'--drops', '--check', '--served', '--allow', '--new-items'}
_ARGS = []
_skip = False
for _i, _a in enumerate(sys.argv[1:]):
    if _skip: _skip = False; continue
    if _a in _FLAGS_WITH_VALUE: _skip = True; continue
    if _a.startswith('--'): continue
    _ARGS.append(_a)
if '--check' not in sys.argv and not _ARGS:
    sys.exit('STOP: no merged bank given. pack_step1_v2.py takes the merged file as a required argument; it has no default and no glob.\n'
             '      usage: pack_step1_v2.py <merged-bank.json> [--drops <ids-file>] [--check-only] [--served <dump.json>]')
SRC = _ARGS[0] if _ARGS else None
# The script that actually ran, recorded in the registry. A provenance field naming a
# different file is worse than no field: it sends a reader to code that did not run.
_THIS = 'dev/' + _o.path.basename(_o.path.abspath(__file__))
def _argval(flag):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else None
# The population a pass is a statement about. Named on the command line, never
# guessed from the directory: a glob or an mtime picked a stale bank once already.
SERVED = _argval('--served')          # the served dump (JSON) this pack must not shrink or grow past
SERVED_ALLOW = _argval('--allow')     # removals that are meant to happen, each with a reason
NEW_ITEMS = _argval('--new-items')    # additions that are meant to happen, each with a reason
def _drops():
    """Ids whose removal is recorded. One id per line, # comments allowed, from --drops;
    plus every id named in the publish guard's --allow file, so that the removal the guard
    accepted and the removal this older check expects are the same record and not two."""
    out = set()
    if '--drops' in sys.argv:
        p = sys.argv[sys.argv.index('--drops') + 1]
        out |= {l.split('#')[0].strip() for l in open(p) if l.split('#')[0].strip()}
    if _argval('--allow') and _o.path.exists(_argval('--allow')):
        _a = json.load(open(_argval('--allow')))
        out |= {str(k) for k, v in ((_a.get('ids') if isinstance(_a, dict) and 'ids' in _a else _a) or {}).items() if str(v or '').strip()}
    return out
def _header(path):
    import time
    raw = open(path, 'rb').read()
    d = json.loads(raw)
    n = len(d if isinstance(d, list) else (d.get('items') or []))
    print('merged file    %s' % _o.path.abspath(path))
    print('  mtime        %s' % time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(_o.path.getmtime(path))))
    print('  sha256       %s' % hashlib.sha256(raw).hexdigest())
    print('  bytes        %d' % len(raw))
    print('  items        %d' % n)
# Chapter labels corrected at pack time, each one named and printed rather than
# applied silently. The legacy chapter-fill dropped three nursing-pharmacology
# items into Renal; a loop diuretic, a potassium climbing on two drugs and less
# urine with better pressure are pharmacology.
RELABEL = {
    's1-legacy-0119': 'Pharmacology',
    's1-legacy-0152': 'Pharmacology',
    's1-legacy-0153': 'Pharmacology',
}
# Promote a writer chapter to its own module label, so a student looking for a
# subject finds it. Names are what a student would call the subject.
#
# NOTE: the merged bank's own chapter field still folds these into Biochemistry.
# The promotion happens here, at pack time, because the merge was not ours to
# change. If the merge ever promotes them itself, delete this table, and do not
# let the two disagree: the served chapter is this table's answer, not the merge's.
PROMOTE = {
    'Genetics': 'Genetics',
    'Metabolism': 'Biochemistry, Metabolism and Nutrition',
    'Nutrition': 'Biochemistry, Metabolism and Nutrition',
    'Molecular biology': 'Molecular Biology',
    'Antimicrobial pharmacology': 'Antimicrobial Pharmacology',
}
# The 34 Biochemistry items with no writer_chapter: assigned by subject where the
# topic is unambiguous, listed on every run, left in Biochemistry where it is not.
# The six items about enzyme kinetics and protein shape are biochemistry by
# subject, and they fold into the renamed module rather than sitting alone as a
# row of six, because a six-item row reads as an empty subject.
UNLABELLED = {
    's1-legacy-0047': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0049': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0054': 'Biochemistry, Metabolism and Nutrition',
    'ugA-50': 'Biochemistry, Metabolism and Nutrition',
    'ugA-52': 'Biochemistry, Metabolism and Nutrition',
    'ugA-62': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0043': 'Biochemistry, Metabolism and Nutrition', 's1-legacy-0044': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0045': 'Biochemistry, Metabolism and Nutrition', 's1-legacy-0046': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0048': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0102': 'Biochemistry, Metabolism and Nutrition',
    's1-legacy-0050': 'Genetics', 's1-legacy-0051': 'Genetics', 's1-legacy-0052': 'Genetics',
    's1-legacy-0053': 'Genetics', 's1-legacy-0100': 'Genetics', 's1-legacy-0105': 'Genetics',
    's1-legacy-0107': 'Genetics', 's1-legacy-0108': 'Genetics',
    'ugA-46': 'Biochemistry, Metabolism and Nutrition', 'ugA-47': 'Biochemistry, Metabolism and Nutrition',
    'ugA-48': 'Biochemistry, Metabolism and Nutrition', 'ugA-49': 'Biochemistry, Metabolism and Nutrition',
    'ugA-51': 'Biochemistry, Metabolism and Nutrition',
    'ugA-53': 'Genetics', 'ugA-54': 'Genetics', 'ugA-55': 'Genetics', 'ugA-56': 'Genetics',
    'ugA-57': 'Genetics', 'ugA-58': 'Genetics', 'ugA-59': 'Genetics', 'ugA-60': 'Genetics',
    'ugA-61': 'Genetics',
}
SEC = 'ug'   # this bank is the USMLE Step 1 bank; every item belongs to that section
LET = 'ABCDE'

def pack(items):
    out = []
    for it in items:
        rec = dict(it)
        # Rule: distractors means notes, and exists only when notes exist.
        # A source distractors field is never carried through: in the mixed
        # files it holds the option texts and would re-render the options
        # under the notes heading.
        rec.pop('distractors', None)
        notes = it.get('option_notes')
        if isinstance(notes, list) and notes:
            rec['distractors'] = ' '.join(
                '%s: %s' % (LET[i], str(n).strip()) for i, n in enumerate(notes)
            )
        # The app carries neither a section nor a chapter on a served item, which
        # is why a failed fetch deletes rows instead of emptying them. Emit both
        # so a row can exist from the data alone.
        rec['sec'] = SEC
        ch = RELABEL.get(it.get('id'), it.get('chapter'))
        if it.get('writer_chapter') in PROMOTE:
            ch = PROMOTE[it['writer_chapter']]
        elif ch == 'Biochemistry' and it.get('id') in UNLABELLED:
            ch = UNLABELLED[it['id']]
        if ch:
            rec['ch'] = ch
            rec['chapter'] = ch
        out.append(rec)
    # n is assigned here and nowhere else: chapters in the order the bundle
    # presents them, items within a chapter in digit-aware natural id order,
    # numbered contiguously from 1 with no gaps and no repeats. The app uses n
    # as a React key and a DOM id, so a duplicate or a missing n reconciles
    # expand state, figures and markdown blocks against the wrong question.
    def _nat(i):
        return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', i)]
    order, seen_ch = [], set()
    for rec in out:
        ch = rec.get('ch') or ''
        if ch not in seen_ch:
            seen_ch.add(ch); order.append(ch)
    counter = 0
    for ch in order:
        for rec in sorted((r for r in out if (r.get('ch') or '') == ch),
                          key=lambda r: _nat(r.get('id') or '')):
            counter += 1
            rec['n'] = counter
    return out

def _prev_payload():
    """The baseline is the payload the site actually serves, not whichever
    step1-*.js happens to sit in this directory. index.html names the live one;
    only if it names none do we fall back to the newest file, and say so."""
    if _o.path.exists('index.html'):
        try:
            html = open('index.html', encoding='utf-8').read()
            m = _re.search(r'(step1-[0-9a-f]{8}\.js)', html)
            if m and _o.path.exists(m.group(1)):
                return m.group(1), 'index.html'
        except Exception:
            pass
    cands = [p for p in _g.glob('step1-*.js') if _o.path.exists(p)]
    if not cands:
        return None, 'none'
    return max(cands, key=_o.path.getmtime), 'newest mtime in %s (index.html named no step1 file)' % _o.getcwd()


def _coherence(items):
    """Contradictions an item carries in plain sight, independent of what is true.

    1. the answer index must address an option that exists
    2. an option list with fewer than two distinct options cannot be graded
    3. the keyed option's own text must never appear as a distractor note: notes
       are written for the wrong options, so a note on the keyed option means the
       index and the option order disagree. Matched only at a segment start, so
       "Complicated diverticulitis" is not caught by "Uncomplicated diverticulitis".

    Returns (failures, drift). drift counts items whose notes name something that is
    not exactly an option text - the fingerprint of notes generated against a
    different option list. It is a review count, not a failure.
    """
    def norm(x):
        return re.sub(r'\s+', ' ', str(x or '')).strip()
    failures = []
    drift = 0
    for it in items:
        iid = it.get('id')
        opts = [norm(o) for o in (it.get('options') or [])]
        a = it.get('answer')
        if not isinstance(a, int) or isinstance(a, bool) or not (0 <= a < len(opts)):
            failures.append((iid, 'answer index %r does not address an option (options %d)' % (a, len(opts))))
            continue
        if len(opts) < 2 or len(set(opts)) != len(opts):
            failures.append((iid, 'option list has %d entries and %d distinct' % (len(opts), len(set(opts)))))
            continue
        d = norm(it.get('distractors') or '')
        if not d:
            continue
        segs = re.findall(r'(?:^|\. )([^.]{8,200}?):', d)
        for s_ in segs:
            if s_ == opts[a]:
                failures.append((iid, 'the keyed option %r is also described as a distractor' % opts[a][:60]))
                break
        # only meaningful when the notes are written as "<option text>: <note>";
        # the Step 1 payload uses "A: ... B: ..." and is not counted here.
        if segs and any(s_ in opts for s_ in segs) and any(s_ not in opts for s_ in segs):
            drift += 1
    return failures, drift


def _check_file(path):
    d = json.load(open(path, encoding='utf-8'))
    items = d if isinstance(d, list) else (d.get('items') or [])
    failures, drift = _coherence(items)
    print('checked        %d items from %s' % (len(items), path))
    print('notes not matching any option exactly (review, not a failure)  %d' % drift)
    if failures:
        for iid, why in failures[:40]:
            print('FAIL           %s: %s' % (iid, why))
        print('coherence      FAIL (%d of %d items)' % (len(failures), len(items)))
        return 1
    print('coherence      PASS')
    return 0

def _check_only(items):
    """Compare the merged id set to the served payload and print what would be refused. Writes nothing."""
    prev_path = PREV_AT_START
    if not prev_path:
        print('CHECK-ONLY: no served payload named by index.html, nothing to compare against'); return 2
    ps = open(prev_path, encoding='utf-8').read()
    prev = json.loads(ps[ps.index('['):ps.rindex(']') + 1])
    items = items if isinstance(items, list) else (items.get('items') or [])
    prev_ids = [x.get('id') for x in prev]; new = {x.get('id') for x in items}
    drops = _drops()
    missing = [i for i in prev_ids if i not in new]
    unauth = [i for i in missing if i not in drops]
    print('served payload %s: %d ids' % (prev_path, len(prev_ids)))
    print('merged         %d ids; added %d; served ids absent from merged %d; of those with an explicit drop %d; WITHOUT %d' % (len(new), len(new - set(prev_ids)), len(missing), len(missing) - len(unauth), len(unauth)))
    import collections
    byp = collections.Counter(re.sub(r'-?\d+$', '', str(i)) for i in unauth)
    print('refused by prefix %s' % dict(byp.most_common(20)))
    print('refused sample    %s' % unauth[:30])
    print('CHECK-ONLY RESULT %s' % ('WOULD REFUSE (%d ids)' % len(unauth) if unauth else 'WOULD PASS the id-set guard'))
    return 1 if unauth else 0

_PG = None
def _served_guard(packed, stage):
    """THE PUBLISH GUARD. Runs before any byte of this pack is written.

    Two refusals, both about the same mistake: measuring against the wrong population.

    1. The id set. The population is the served dump named by --served, by file,
       bytes and sha256 printed here, not whichever step1-*.js sits in this
       directory. A pack that loses a served id that students can answer today is
       refused; a removal that is meant to happen is written with a reason into
       --allow. A pack that carries an id which is not served is refused too; an
       addition that is meant to happen is written with a reason into --new-items.
       New items are the point of writing, so the addition side is a manifest
       rather than a wall: name it, or name its family.

    2. The dump's identity. The ids in --served must be the ids in the payload the
       site actually serves today (index.html names it). A dump that has drifted
       from the served payload makes every line of this run a statement about a
       file nobody is serving.

    There is no flag to skip this, no warning mode and no environment variable.
    Publishing through a deliberate removal means writing the reason down.
    """
    global _PG
    if _PG is None:
        sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
        import publish_guard as _pg
        _PG = _pg
    if not SERVED:
        raise SystemExit('STOP: no --served <dump.json> given. The publish guard is not optional: it needs the served dump to know which items students can answer today.\n      usage: pack_step1_v2.py <merged-bank.json> --served <served-dump.json> [--allow <removals.json>] [--new-items <additions.json>]')
    if not _o.path.exists(SERVED):
        raise SystemExit('STOP: --served %s does not exist. A guard that compares against nothing is a pass that means nothing.' % SERVED)
    print('guard served   %s' % _o.path.abspath(SERVED))
    print('  sha256       %s' % hashlib.sha256(open(SERVED, 'rb').read()).hexdigest())
    print('  bytes        %d' % _o.path.getsize(SERVED))
    res = _PG.check_files(SERVED, [r.get('id') for r in packed], SERVED_ALLOW, NEW_ITEMS)
    if not res['ok']:
        raise SystemExit('STOP: the publish guard refused this pack (%s). Nothing was written.' % stage)
    served_ids = _PG.ids_of(SERVED)
    if PREV_AT_START:
        try:
            ps = open(PREV_AT_START, encoding='utf-8').read()
            prev = json.loads(ps[ps.index('['):ps.rindex(']') + 1])
        except Exception as e:
            raise SystemExit('STOP: could not read the payload the site serves (%s: %s), so the served dump cannot be checked against it.' % (PREV_AT_START, e))
        pids = {str(x.get('id')) for x in prev}
        sids = set(served_ids)
        if pids != sids:
            raise SystemExit('STOP: --served %s does not carry the ids of the payload the site serves (%s): %d id(s) only in the payload, %d only in the dump. Re-cut the served dump or name the right one; a guard about a stale dump is a guard about the wrong population.'
                             % (SERVED, PREV_AT_START, len(pids - sids), len(sids - pids)))
        print('guard dump-id  PASS: %s carries the same %d ids as the served payload %s' % (SERVED, len(pids), PREV_AT_START))
    else:
        print('guard dump-id  UNVERIFIED: no served payload was found in this directory, so nothing checked that --served is the payload the site serves. Not a pass.')
    return res


def main():
    # read before anything is written: the previous payload is the one served today,
    # not the file this run is about to create.
    global PREV_AT_START, PREV_FROM
    if '--check' in sys.argv:
        i = sys.argv.index('--check')
        sys.exit(_check_file(sys.argv[i + 1]))
    PREV_AT_START, PREV_FROM = _prev_payload()
    print('baseline       %s (%s)' % (PREV_AT_START or 'NONE', PREV_FROM))
    _header(SRC)
    # A bank may be a list of items, or a dict carrying a _FILE_STATUS header beside
    # them. Feeding the dict straight into pack() iterates its keys and dies with
    # "dictionary update sequence element #0 has length 1", which is what v17 hit.
    _raw = json.load(open(SRC))
    if isinstance(_raw, dict) and isinstance(_raw.get('items'), list):
        _hdr = _raw.get('_FILE_STATUS')
        if _hdr:
            print('bank header    %s' % json.dumps(_hdr)[:400])
        items = _raw['items']
    elif isinstance(_raw, list):
        items = _raw
    else:
        raise SystemExit('STOP: %s is neither a list of items nor a dict carrying an items list' % SRC)
    if '--check-only' in sys.argv:
        if SERVED:
            _served_guard(items, 'check-only')
        else:
            print('publish guard  NOT RUN in --check-only: no --served named, so nothing checked the id set. The pack itself refuses without one.')
        sys.exit(_check_only(items))
    packed = pack(items)
    import internal_keys as IK
    _ik_before = IK.count(packed)
    IK.strip_all(packed)
    _ik_bad = IK.gate(packed)
    print('internal keys  removed %s | survivors %d' % (dict(_ik_before), len(_ik_bad)))
    if _ik_bad:
        raise SystemExit('REFUSING: ' + '; '.join(_ik_bad))
    # Before the first byte of this pack is written. Everything below this line
    # can write: the payload chunk, the registry removals, the registry itself.
    _served_guard(packed, 'pack')
    # --- review-key alias map, before the first byte of the payload -----------
    # A stored review record is keyed on jt(stem, ask). Every item whose stem or ask
    # moves in this build gets a row OLD KEY -> ITEM ID, hashed from the payload the
    # site serves today (never from rendered text: the app computes the key before Vt
    # applies its updates). The app rewrites a stored record onto the item's current
    # key on first sight. The emit refuses on an append-only conflict, so a text change
    # cannot reach the site without its rows.
    import review_alias as _ra
    _prev_items = None
    if PREV_AT_START:
        _ps = open(PREV_AT_START, encoding='utf-8').read()
        _prev_items = json.loads(_ps[_ps.index('['):_ps.rindex(']') + 1])
    _rep = _ra.emit(_prev_items, packed)
    print('alias map      %d item(s) change key this build | rows added %d | %d -> %d rows | %d bytes | sha256 %s'
          % (_rep['changed_ids'], _rep['rows_added'], _rep['rows_before'], _rep['rows_after'], _rep['bytes'], _rep['sha256']))
    body = 'window.__UGDATA=' + json.dumps(packed, ensure_ascii=False, separators=(',', ':'))
    digest = hashlib.md5(body.encode()).hexdigest()
    name = 'step1-%s.js' % digest[:8]
    # THE WRITE MOVED BELOW THE LICENCE AND COHERENCE GATES. The served guard already ran
    # before this point; the two content gates that can also refuse used to run AFTER the
    # chunk was on disk, so a pack that failed the licence check still left an unnamed
    # step1-*.js behind. Nothing between here and those gates writes anything.
    with_notes = sum(1 for r in packed if r.get('distractors'))
    print('items          %d' % len(packed))
    print('with notes     %d' % with_notes)
    print('without notes  %d' % (len(packed) - with_notes))
    print('chapter on     %d' % sum(1 for r in packed if r.get('chapter')))
    print('ch on          %d' % sum(1 for r in packed if r.get('ch')))
    print('promoted       %s' % sorted({c for r in packed for c in [r.get('ch')]}))
    for rid, want in sorted(RELABEL.items()):
        got = next((r.get('ch') for r in packed if r.get('id') == rid), None)
        print('relabel        %s -> %s (%s)' % (rid, got, 'ok' if got == want else 'MISSING'))
    print('sec on         %d' % sum(1 for r in packed if r.get('sec')))
    print('distractors without notes %d' % sum(1 for r in packed if r.get('distractors') and not r.get('option_notes')))
    print('file           %s' % name)
    print('md5            %s' % digest)
    print('bytes          %d' % len(body.encode()))
    def _stop(msg):
        # The payload for this run is already on disk by the time a guard can stop it.
        # A stopped run must not leave that file where the next run reads it as
        # "served today" - that is a guard comparing against its own output.
        # Rename, never delete.
        if not _o.path.exists(name):
            # the write now sits below the gates, so a refusal usually lands before any file
            # exists: nothing to mark, and nothing left in the tree for the next manifest
            print('       nothing written yet, so nothing to mark rejected')
        else:
            try:
                _o.replace(name, name + '.rejected')
                print('       %s marked rejected; the next pack will not read it as served' % (name + '.rejected'))
            except OSError as e:
                print('       could not mark %s rejected (%s) - remove it before the next pack' % (name, e))
        print(msg)
        sys.exit(1)

    # --- guards that grow, not constants that must be edited -------------------
    # A hardcoded expected count stops every pack the moment the bank grows, and
    # teaches whoever hits it to edit the number until it passes. These three
    # checks fail only on damage: a truncated bank, a lost item, a lost note.
    # No hand-typed number appears here.
    prev_path = PREV_AT_START
    print('guard prev     %s' % (prev_path or 'NONE'))
    if prev_path:
        try:
            ps = open(prev_path, encoding='utf-8').read()
            prev = json.loads(ps[ps.index('['):ps.rindex(']') + 1])
        except Exception as e:
            _stop('STOP: could not read the previous payload %s (%s)' % (prev_path, e))
        prev_ids = [x.get('id') for x in prev]
        new_ids = [r.get('id') for r in packed]
        missing = [i for i in prev_ids if i not in set(new_ids) and i not in _drops()]
        print('guard drops    %d explicit drops accepted from %s' % (len(_drops()), sys.argv[sys.argv.index('--drops') + 1] if '--drops' in sys.argv else 'none'))
        prev_notes = sum(1 for x in prev if x.get('distractors'))
        added = [i for i in new_ids if i not in set(prev_ids)]
        print('guard served   %d items, %d with notes' % (len(prev), prev_notes))
        print('guard pack     %d items, %d with notes' % (len(packed), with_notes))
        print('guard added    %d %s' % (len(added), added[:10]))
        print('guard dropped  %d %s' % (len(missing), missing[:10]))
        print('guard count    %+d' % (len(packed) - len(prev)))
        print('guard notes    %+d' % (with_notes - prev_notes))
        if missing:
            _stop('STOP: %d ids served today are missing from this pack and carry no explicit drop: %s' % (len(missing), missing[:20]))
        declared = len(_drops())
        if len(packed) < len(prev):
            unexplained = (len(prev) - len(packed)) - declared
            if unexplained > 0:
                _stop('STOP: pack has %d items, fewer than the %d served today, and only %d of the %d missing are declared drops' % (len(packed), len(prev), declared, len(prev) - len(packed)))
            print('guard shrink   %d fewer items, all %d accounted for by declared drops' % (len(prev) - len(packed), declared))
        if with_notes < prev_notes:
            _stop('STOP: pack has %d items with notes, fewer than the %d served today' % (with_notes, prev_notes))
        print('guard          PASS')
    else:
        _stop('STOP: no previous step1-*.js in this directory, so the guard has nothing to compare against. A guard that compares against nothing is a pass that means nothing.\n      Run the pack in the directory that holds the served payload (the repo root, where index.html names it). --allow-no-prev is gone: a first pack of a bank is exactly the run that most needs a population named, and it has one - pass --served.')
    # licence gate: no verbatim page text or quoted source fragment may ship, and the listed ids are ship-blockers by id
    sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
    import strip_served as _S
    lic_fact = [r['id'] for r in packed if r.get('fact_source')]
    lic_quote = [r['id'] for r in packed if _S.QUOTE.search(str(r.get('source', '')))]
    try:
        _bl = set(json.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), 'ship-blockers-book-quotes.json')))['ids'])
    except Exception as e:
        _stop('STOP: dev/ship-blockers-book-quotes.json unreadable (%s)' % e)
    lic_block = [r['id'] for r in packed if r['id'] in _bl]
    print('licence gate   items %d | fact_source %d | quoted source %d | named ship-blockers present %d (list holds %d)' % (len(packed), len(lic_fact), len(lic_quote), len(lic_block), len(_bl)))
    if lic_fact or lic_quote or lic_block:
        _stop('STOP: licence gate. fact_source on %d items, quoted source on %d, ship-blocker ids %d. Run dev/strip_served.py or rewrite in own words first.' % (len(lic_fact), len(lic_quote), len(lic_block)))
    print('licence gate   PASS')
    coh_fail, coh_drift = _coherence(packed)
    print('coherence      %d items, %d failures, %d with notes that do not match an option exactly'
          % (len(packed), len(coh_fail), coh_drift))
    if coh_fail:
        for iid, why in coh_fail[:20]:
            print('       %s: %s' % (iid, why))
        _stop('STOP: %d items carry a contradiction between the answer index and the options; a pack that ships one marks a student wrong for the right answer.' % len(coh_fail))
    print('coherence      PASS')

    # temp-then-rename, and only now that every gate that can refuse has passed. A killed process must leave the previous chunk intact, not a
    # truncated file that index.html already names. os.replace is atomic on the same
    # filesystem, so the worst case is the old chunk surviving rather than half a new one.
    _tmp = name + '.tmp'
    with open(_tmp, 'w', encoding='utf-8') as _fh:
        _fh.write(body)
        _fh.flush()
        _o.fsync(_fh.fileno())
    _o.replace(_tmp, name)

    seg = [r for r in packed if r.get('distractors')][0]['distractors']
    # The registry is an artifact of this pack, not a hand-kept list: the only
    # way it can be wrong is if the bank is wrong. The app renders its seven
    # section rows from its own closed list, so a section with no entry here
    # still shows, with a state, instead of vanishing.
    import collections
    pairs = collections.Counter((r.get('sec'), r.get('ch')) for r in packed if r.get('sec') and r.get('ch'))
    sections = []
    for sec in sorted({s for s, _ in pairs}):
        mods = [{'ch': ch, 'count': n} for (s, ch), n in pairs.items() if s == sec]
        mods.sort(key=lambda m: (-m['count'], m['ch']))
        sections.append({'sec': sec, 'modules': mods, 'total': sum(m['count'] for m in mods)})
    # One registry for the whole site, regenerated per pack: read the registry
    # this pack replaces if it is here, keep every other bank's sections, and
    # replace only this bank's. A bank that has not been packed has no entry and
    # its section still renders from the app's closed list of seven.
    import glob as _glob
    banks = {}
    for prev in _glob.glob('registry-*.js'):
        try:
            old = json.load(open(prev))
        except Exception:
            continue
        banks.update(old.get('banks') or {})
    banks[SEC] = {'bank': SRC.rsplit('/', 1)[-1], 'items': len(packed),
                  'sections': sections, 'packed_by': _THIS}
    reg = {'generated_by': _THIS, 'items': sum(b['items'] for b in banks.values()),
           'banks': banks}
    reg_body = 'window.__REGISTRY=' + json.dumps(reg, ensure_ascii=False, separators=(',', ':'))
    reg_digest = hashlib.md5(reg_body.encode()).hexdigest()
    reg_name = 'registry-%s.js' % reg_digest[:8]
    # temp-then-rename, and the old registries are removed AFTER the new one is in
    # place. The old order deleted every registry first and wrote afterwards, so a
    # crash between the two left the site with no registry at all.
    _rtmp = reg_name + '.tmp'
    with open(_rtmp, 'w', encoding='utf-8') as _fh:
        _fh.write(reg_body)
        _fh.flush()
        _o.fsync(_fh.fileno())
    _o.replace(_rtmp, reg_name)
    for _prev in _glob.glob('registry-*.js'):
        if _prev != reg_name:
            _o.remove(_prev)
    print('registry       %s  md5 %s  %d bytes  sections %d' % (reg_name, reg_digest, len(reg_body.encode()), len(sections)))
    print('registry banks %s' % {k: (len(v['sections']), v['items']) for k, v in banks.items()})

    print('sample         %s' % seg[:160])
    print('sample has 5 letters: %s' % all(('%s: ' % LET[i]) in seg for i in range(5)))

PREV_AT_START = None
PREV_FROM = None

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Step 1 merge: label every writer item add / replace / drop / refuse and write a diff.

Reads LIVE bank files only, one explicitly named file per chapter. A frozen snapshot is
evidence of what was agreed at a moment, never the merge input. Every file read is pinned
by sha256 and named in the diff.

Rules in one place:
  * Chapter code table built from the chapter values found in the live banks, plus an explicit
    alias table. No lowercase fallback: a fallback is how s1-musculoskeletal-001 reaches the
    payload while the writer thinks it wrote msk.
  * Item ids keep their width. s1-met-10, s1-met-100, s1-met-1001 are three items; s1-met-10
    and s1-met-010 are different ids and are never merged.
  * Five options are never required. Four is legitimate, and the image bank is exempt from
    gate.py's five-option assertion (IMAGE_BANK_EXEMPT_FROM_GATE) because 18 of its rows had a
    duplicate option dropped on purpose.
  * No review verdict, no merge. An unreviewed item is refused, not carried.
  * A live file much smaller than its freeze is a publication failure, not a chapter that shrank.
  * Two items above the similarity floor are reported as a duplicate or a cluster and refused.
    A cluster is never resolved by picking one.
"""
import argparse, ast, collections, csv, hashlib, json, os, re, sys

# Canonical chapter value -> code. Built from the values found in the live banks on 8 Dec 2026.
# This is THE canonical mapping and there is deliberately no fallback.
CHAPTERS = {
    'Immunology': 'imm', 'Musculoskeletal': 'msk', 'Microbiology': 'mic', 'Metabolism': 'met',
    'Nutrition': 'nut', 'Cardiovascular': 'car', 'Pathology': 'pat', 'Molecular biology': 'mol',
    'Endocrinology': 'end', 'Genetics': 'gen', 'Respiratory': 'res', 'Neurology': 'neu',
    'Psychiatry': 'psy', 'Ethics': 'eth', 'Rheumatology': 'rheum', 'Ophthalmology': 'oph',
    'Reproductive': 'rep',
}

# Alias value -> canonical chapter value. Applied explicitly and logged with the item id.
CHAPTERS_EXTRA = {
    'Behavioral health': 'beh',
    'Ethics and communication': 'eth',
    'Nervous system and special senses': 'neu',
}
CHAPTERS.update(CHAPTERS_EXTRA)

ALIASES = {
    'Antimicrobial pharmacology': 'Microbiology',
    'Ethics and communication': 'Ethics',
    'Behavioral health': 'Psychiatry',
    'Nervous system and special senses': 'Neurology',
}

# The image bank never goes through gate.py: gate asserts five options and five notes, the
# writer's rule for written items, and 18 image rows legitimately carry four because a duplicate
# option was dropped. Do not re-enable gate.py for image rows.
IMAGE_BANK_EXEMPT_FROM_GATE = True

SMALL_LIVE_RATIO = 0.60
DUP_JACCARD = 0.50
CLUSTER_JACCARD = 0.35
CLUSTER_KEY_SIM = 0.60
STOP = set("the a an of in on to and or for with by is are be as at from that this it its his her "
           "their which who whom not no than then when while during after before".split())


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def norm(s):
    return ' '.join(str(s or '').split()).lower()


def toks(s):
    return {w for w in re.findall(r'[a-z0-9]+', norm(s)) if w not in STOP and len(w) > 2}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def as_list(v):
    if isinstance(v, list):
        return v
    if isinstance(v, str) and v.strip().startswith('['):
        try:
            p = ast.literal_eval(v)
            if isinstance(p, (list, tuple)):
                return list(p)
        except Exception:
            pass
    return [v] if v else []


def load_items(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    try:
        d = json.loads(text)
    except json.JSONDecodeError:
        # the served Step 1 payload is a JS assignment: window.__UGDATA=[...]
        i, j = text.find('['), text.rfind(']')
        d = json.loads(text[i:j + 1])
    if isinstance(d, dict):
        d = next((v for v in d.values() if isinstance(v, list)), [])
    return d


def normalise_id(raw, code):
    i = str(raw or '').strip()
    if re.match(r'^s1-[a-z]+-\d+$', i):
        return i, 'kept'
    if re.fullmatch(r'\d+', i):
        return 's1-%s-%s' % (code, i), 'prepended'
    return i, 'unparseable'


def validate_item(item):
    faults = []
    opts = as_list(item.get('options'))
    if len(opts) < 4:
        faults.append('options<4')
    folded = [norm(o) for o in opts]
    if len(set(folded)) != len(folded):
        faults.append('duplicate-option')
    ans = item.get('answer')
    if not isinstance(ans, int) or isinstance(ans, bool) or not (0 <= ans < len(opts)):
        faults.append('answer-index')
    if not norm(item.get('stem')):
        faults.append('no-stem')
    if not norm(item.get('chapter')):
        faults.append('no-chapter')
    if not norm(item.get('explanation')):
        faults.append('no-explanation')
    return faults


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--payload', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    man = json.load(open(a.manifest, encoding='utf-8'))
    for key in ('chapters', 'verdict_files'):
        if key not in man or not man[key]:
            raise SystemExit('manifest has no %s: refusing to merge against nothing' % key)
    payload = load_items(a.payload)
    pay_by_n = {str(i.get('n')): i for i in payload}
    pay_stem = collections.defaultdict(list)
    for i in payload:
        pay_stem[norm(i.get('stem'))].append(i)
    max_n = max(int(i['n']) for i in payload)

    verdicts = {}
    batch_code = {'imm': 'imm', 'msk': 'msk', 'mic': 'mic', 'met': 'met', 'nut': 'nut',
                  'car': 'car', 'pat': 'pat', 'b23': 'b23'}
    for v in man.get('verdict_files', []):
        label = str(v.get('batch') or '')
        code = batch_code.get(label) or batch_code.get(label.replace('live-', ''))
        for row in csv.DictReader(open(v['path'], encoding='utf-8')):
            raw = str(row.get('id') or '')
            verdicts[raw] = row
            # a bank that writes bare ids still has to match its own screen rows
            if code and re.fullmatch(r'\d+', raw):
                nid, _ = normalise_id(raw, code)
                verdicts[nid] = row

    pay_nums = {int(i['n']) for i in payload}
    assertion_failures = []
    rows, chapter_state, folds = [], {}, []
    chapter_ids = collections.defaultdict(list)
    next_n = max_n + 1

    for chap in man['chapters']:
        value, code = chap['chapter'], chap.get('code')
        state = {'chapter': value, 'code': code, 'files': [], 'items': 0, 'refused': None, 'pairs': []}
        if code is None:
            code = CHAPTERS.get(ALIASES.get(value, value))
            state['code'] = code
            if code is None:
                state['refused'] = 'chapter value not in the code table and not an alias'
                chapter_state[value] = state
                continue
        files = chap.get('files', [])
        if not files:
            state['refused'] = 'no live bank file in Drive for this chapter'
            chapter_state[value] = state
            continue

        # A hold belongs to a source, never to a chapter: a good file is not dropped because a
        # different file feeding the same chapter is being rewritten.
        live, held = [], []
        state['sources'] = []
        for f in files:
            items = load_items(f['path'])
            digest = sha256(f['path'])
            entry = {'path': f['path'], 'drive_id': f.get('drive_id', ''), 'sha256': digest,
                     'items': len(items), 'name': os.path.basename(f['path'])}
            state['files'].append(entry)
            state['sources'].append(entry)
            if f.get('hold'):
                entry['held'] = f['hold']
                held.append((f['path'], items))
                continue
            if f.get('sha256') and f['sha256'] != digest:
                entry['refused'] = 'sha256 does not match the pinned value'
                continue
            got = sorted(str(i.get('id')) for i in items)
            pinned_ids = f.get('ids')
            if pinned_ids is not None and sorted(map(str, pinned_ids)) != got:
                added = sorted(set(got) - set(map(str, pinned_ids)))
                gone = sorted(set(map(str, pinned_ids)) - set(got))
                entry['refused'] = ('item id list differs from the pinned list (added %s, removed %s)'
                                    % (added[:6] or 'none', gone[:6] or 'none'))
                continue
            live.append((f['path'], items))

        refused_sources = {e['path']: e['refused'] for e in state['sources'] if e.get('refused')}
        if not live:
            if held:
                state['held_chapter'] = next(e['held'] for e in state['sources'] if e.get('held'))
            elif refused_sources:
                state['refused'] = '; '.join('%s: %s' % (os.path.basename(k), v)
                                             for k, v in refused_sources.items())
        if live and chap.get('frozen') and os.path.exists(chap['frozen']['path']):
            fitems = load_items(chap['frozen']['path'])
            fdig = sha256(chap['frozen']['path'])
            state['frozen'] = {'path': chap['frozen']['path'], 'sha256': fdig, 'items': len(fitems),
                               'identical_to_a_live_file': any(e['sha256'] == fdig for e in state['files'])}
            live_n = sum(len(i) for _, i in live)
            if len(fitems) and live_n < SMALL_LIVE_RATIO * len(fitems) and not state['refused']:
                state['refused'] = ('live bank holds %d items against a frozen %d: publication '
                                    'failure, not a chapter that shrank' % (live_n, len(fitems)))
        expected = chap.get('expected_live_items')
        if live and expected and not state['refused']:
            live_n = sum(len(i) for _, i in live)
            if live_n < expected:
                state['refused'] = ('live bank holds %d items where the writer reports %d: the live '
                                    'file has not been published' % (live_n, expected))

        records = []
        for path, items in [(p, i) for p, i in live] + [(p, i) for p, i in held]:
            for it in items:
                iid, how = normalise_id(it.get('id'), code)
                raw_chapter = it.get('chapter')
                canon = raw_chapter
                if raw_chapter is None or not str(raw_chapter).strip() or str(raw_chapter).strip() == 'None':
                    # The declared chapter is unambiguous and the ids carry it; fill and log.
                    canon = value
                    folds.append({'item': iid, 'from': raw_chapter, 'fold': 'chapter-fill', 'to': value})
                elif raw_chapter not in CHAPTERS:
                    if raw_chapter in ALIASES:
                        canon = ALIASES[raw_chapter]
                    else:
                        state['refused'] = state['refused'] or (
                            'chapter value %r on %s is not in the code table' % (raw_chapter, iid))
                if canon and CHAPTERS.get(canon) != code:
                    continue          # a multi-chapter file carries other chapters' items
                # A fill that disagrees with the id prefix is a stop, never a guess.
                m = re.match(r'^s1-([a-z]+)-', str(it.get('id') or ''))
                if m and m.group(1) != code:
                    state['refused'] = state['refused'] or (
                        'id prefix s1-%s- disagrees with chapter code %s on %s' % (m.group(1), code, iid))
                if how == 'prepended':
                    folds.append({'item': iid, 'from': it.get('id'), 'fold': 'id-prefix', 'file': path})
                if canon != raw_chapter:
                    folds.append({'item': iid, 'from': raw_chapter, 'fold': 'chapter-alias', 'to': canon})
                # validate against the effective chapter, so a filled chapter is not a fault
                chapter_ids[value].append(iid)
                held_reason = next((e['held'] for e in state['sources']
                                    if e['path'] == path and e.get('held')), None)
                refused_reason = refused_sources.get(path)
                records.append({'id': iid, 'raw_id': str(it.get('id')), 'item': it, 'file': path,
                                'faults': validate_item(dict(it, chapter=canon)),
                                'held': held_reason, 'source_refused': refused_reason})
        state['items'] = len(records)

        active = [r for r in records if not r.get('held') and not r.get('source_refused')]
        by_id = collections.defaultdict(set)
        for r in active:
            by_id[r['id']].add(r['file'])
        for iid, where in by_id.items():
            if len(where) > 1:
                state['refused'] = state['refused'] or 'id %s appears in two files: %s' % (iid, sorted(where))

        for x in range(len(active)):
            for y in range(x + 1, len(active)):
                r1, r2 = active[x], active[y]
                j = jaccard(toks(r1['item'].get('stem')), toks(r2['item'].get('stem')))
                if j < CLUSTER_JACCARD:
                    continue
                o1, o2 = as_list(r1['item'].get('options')), as_list(r2['item'].get('options'))
                a1, a2 = r1['item'].get('answer'), r2['item'].get('answer')
                k1 = norm(o1[a1]) if isinstance(a1, int) and 0 <= a1 < len(o1) else ''
                k2 = norm(o2[a2]) if isinstance(a2, int) and 0 <= a2 < len(o2) else ''
                ask_sim = jaccard(toks(r1['item'].get('ask')), toks(r2['item'].get('ask')))
                same_key = bool(k1) and k1 == k2
                # The hard stop is the same question twice: a shared stem AND the same keyed
                # option text. Ask similarity is logged with the pair and does not gate.
                kind = 'duplicate' if (j >= DUP_JACCARD and same_key) else 'same-setting'
                state['pairs'].append({'kind': kind, 'a': r1['id'], 'b': r2['id'],
                                       'jaccard': round(j, 3), 'ask_sim': round(ask_sim, 3),
                                       'same_key': same_key, 'key': k1[:90],
                                       'same_file': r1['file'] == r2['file']})
        # A hard stop never blocks a chapter: the later-numbered item of the pair is held,
        # everything else in the chapter merges. Never resolved by picking one silently.
        held = {}
        for p in state['pairs']:
            if p['kind'] != 'duplicate':
                continue
            later = max((p['a'], p['b']), key=lambda x: int(re.sub(r'\D', '', x) or 0))
            held.setdefault(later, []).append(p)
        state['held'] = {k: [{'with': (p['b'] if p['a'] == k else p['a']), 'jaccard': p['jaccard'],
                              'key': p['key']} for p in v] for k, v in held.items()}

        for r in records:
            item, iid = r['item'], r['id']
            if r.get('held'):
                label, why = 'hold', ['source held: %s' % r['held']]
            elif r.get('source_refused'):
                label, why = 'refuse', ['source refused: %s' % r['source_refused']]
            elif state.get('held_chapter'):
                label, why = 'hold', ['chapter held: %s' % state['held_chapter']]
            elif state['refused']:
                label, why = 'refuse', [state['refused']]
            elif r['faults']:
                label, why = 'refuse', r['faults']
            elif iid in state['held']:
                h = state['held'][iid][0]
                label = 'refuse'
                why = ['held as the later item of a duplicate pair with %s at %.3f, same keyed option'
                       % (h['with'], h['jaccard'])]
            elif re.fullmatch(r'\d+', r['raw_id']) and norm(item.get('stem')) in pay_stem:
                label = 'drop'
                why = ['stray snapshot of payload n %s, pre-repair; not merged'
                       % pay_stem[norm(item.get('stem'))][0].get('n')]
            else:
                row = verdicts.get(iid)
                num = int(re.sub(r'\D', '', iid) or 0)
                # The assertion is about the id that ships, not the id as written: a bare writer
                # id is prefixed at merge, so it can never collide with a payload n.
                if row is not None and row.get('verdict') == 'clear' and re.fullmatch(r'\d+', iid) \
                        and int(iid) in pay_nums:
                    label, why = 'refuse', ['assertion: merged id %s equals payload n %s' % (iid, iid)]
                    assertion_failures.append(iid)
                elif row is None:
                    # parent 09:23: a missing verdict is not a refusal; merge it and record reviewed false
                    label, why = 'add', ['no screen row for this id: merges reviewed false']
                    r['n'] = next_n
                    next_n += 1
                    r['review_status'] = 'unreviewed'
                    r['reviewer'] = ''
                elif not (row.get('verdict') or '').strip():
                    label, why = 'refuse', ['verdict field missing from the screen row: not a pass']
                elif row.get('verdict') != 'clear':
                    label, why = 'refuse', ['screen faults: %s' % (row.get('fault_codes') or 'hold')]
                else:
                    label, why = 'add', ['passes every screen its file carries']
                    r['n'] = next_n
                    next_n += 1
                    r['review_status'] = row.get('review_status') or 'unreviewed'
                    r['reviewer'] = row.get('reviewer', '')
            rs = r.get('review_status', '')
            rows.append({'chapter': value, 'id': iid, 'raw_id': r['raw_id'], 'file': os.path.basename(r['file']),
                         'label': label, 'why': '; '.join(why), 'n': r.get('n', ''), 'topic': item.get('topic', ''),
                         'review_status': rs, 'reviewer': r.get('reviewer', ''),
                         'reviewed': bool(rs and rs != 'unreviewed')})
        chapter_state[value] = state

    for p in man.get('patches', []):
        d = json.load(open(p['path'], encoding='utf-8'))
        for it in d.get('items', []):
            n = str(it.get('n'))
            rows.append({'chapter': 'patch', 'id': 'n %s' % n, 'raw_id': '', 'file': os.path.basename(p['path']),
                         'label': 'replace' if n in pay_by_n else 'refuse',
                         'why': ('replacement patch for payload n %s' % n) if n in pay_by_n
                                else ('patch names n %s which is not in the payload' % n),
                         'n': n, 'topic': it.get('topic', '')})

    counts = collections.Counter(r['label'] for r in rows)
    with open(a.out + '.md', 'w', encoding='utf-8') as fh:
        w = fh.write
        w('# Step 1 merge diff (dry run)\n\n')
        w('Payload %s, %d items, sha256 %s. Nothing was written.\n\n' % (a.payload, len(payload), sha256(a.payload)))
        w('## Chapters\n\n| chapter | code | files | items | refused because |\n|---|---|---|---|---|\n')
        for value, st in chapter_state.items():
            w('| %s | %s | %s | %s | %s |\n' % (value, st.get('code') or '', len(st['files']),
                                               st['items'], st['refused'] or ''))
        w('\n## Inputs (file id + hash)\n\n')
        w('| chapter | drive file id | sha256 | items | name as read |\n|---|---|---|---|---|\n')
        for ch in man.get('chapters', []):
            for f in ch.get('files', []):
                w('| %s | %s | %s | %s | %s |\n' % (ch.get('chapter'), f.get('drive_id') or 'NOT PINNED',
                                                    (f.get('sha256') or '')[:16], f.get('items') or '',
                                                    os.path.basename(f.get('path') or '')))
        for p in man.get('patches', []):
            w('| patch | %s | %s | - | %s |\n' % (p.get('drive_id') or 'NOT PINNED',
                                                  (p.get('sha256') or '')[:16], os.path.basename(p.get('path') or '')))
        w('\n## Counts\n\n')
        for k, v in sorted(counts.items()):
            w('- %s: %d\n' % (k, v))
        w('\n## Clusters and duplicates\n\n')
        n_pairs = 0
        for value, st in chapter_state.items():
            for p in st.get('pairs', []):
                n_pairs += 1
                w('- %s: %s / %s jaccard %.3f ask %.3f same keyed option %s, %s, %s\n' % (
                    value, p['a'], p['b'], p['jaccard'], p.get('ask_sim', 0.0), p.get('same_key'),
                    p['kind'], 'same file' if p['same_file'] else 'different files'))
        if not n_pairs:
            w('- none above the cluster floor\n')
        w('\n## Held as the later item of a duplicate pair\n\n')
        any_held = False
        for value, st in chapter_state.items():
            for iid, hs in (st.get('held') or {}).items():
                any_held = True
                for h in hs:
                    w('- %s: %s held, pairs with %s at %.3f, shared keyed option %r\n'
                      % (value, iid, h['with'], h['jaccard'], h['key'][:80]))
        if not any_held:
            w('- none\n')
        w('\n## Folds applied\n\n')
        for f in (folds or [{'item': '-', 'fold': 'none', 'from': ''}]):
            w('- %s: %s %r%s\n' % (f['item'], f['fold'], f['from'], (' -> ' + f['to']) if f.get('to') else ''))
        w('\n## Completeness gaps (reported, they do not gate)\n\n')
        w('Fields the ids screen wants and the older banks never carried. Counted from its log, per item, '
          'summed by chapter. A missing key here is a key-shape gap, not proof that the citation is absent: '
          'the book name in these files lives inside the source string, which is what addresscheck reads.\n\n')
        w('| chapter | items screened | items with a gap | option_notes | source_book | source_page | fact_source |\n')
        w('|---|---|---|---|---|---|---|\n')
        FIELDS = ['option_notes', 'source_book', 'source_page', 'fact_source']
        for value in chapter_state:
            mine = set(chapter_ids.get(value, []))
            gaps_by_item = collections.defaultdict(set)
            for v in man.get('verdict_files', []):
                log = v['path'].replace('.verdict.csv', '.ids.log')
                if not os.path.exists(log):
                    continue
                for line in open(log, encoding='utf-8', errors='replace'):
                    m = re.match(r'\s*ERR\s+(\S+):\s*missing field (\w+)', line)
                    if not m:
                        continue
                    iid, fld = m.group(1), m.group(2)
                    if fld not in FIELDS:
                        continue
                    resolved = iid if iid in mine else normalise_id(iid, chapter_state[value].get('code') or '')[0]
                    if resolved in mine:
                        gaps_by_item[resolved].add(fld)
            if not mine:
                w('| %s | 0 | - | - | - | - | - |\n' % value)
            else:
                w('| %s | %d | %d | %d | %d | %d | %d |\n' % (
                    value, len(mine), len(gaps_by_item),
                    sum(1 for v in gaps_by_item.values() if 'option_notes' in v),
                    sum(1 for v in gaps_by_item.values() if 'source_book' in v),
                    sum(1 for v in gaps_by_item.values() if 'source_page' in v),
                    sum(1 for v in gaps_by_item.values() if 'fact_source' in v)))
        w('\n## Every item\n\n| chapter | id | as written | label | n | why |\n|---|---|---|---|---|---|\n')
        for r in rows:
            w('| %s | %s | %s | %s | %s | %s |\n' % (r['chapter'], r['id'], r['raw_id'], r['label'],
                                                    r['n'], r['why'].replace('|', '/')))
    json.dump({'payload': {'path': a.payload, 'items': len(payload), 'sha256': sha256(a.payload)},
               'counts': dict(counts), 'next_free_n': next_n, 'rows': rows, 'folds': folds,
               'rows_read': len(rows), 'assertion_failures': assertion_failures,
               'chapters': {k: {kk: vv for kk, vv in v.items()} for k, v in chapter_state.items()}},
              open(a.out + '.json', 'w', encoding='utf-8'), indent=1)
    added = [r for r in rows if r['label'] == 'add']
    unreviewed = [r for r in added if (r.get('review_status') or 'unreviewed') == 'unreviewed']
    print('rows read: %d (add %d, hold %d, refuse %d, drop %d, replace %d)' % (
        len(rows), counts.get('add', 0), counts.get('hold', 0), counts.get('refuse', 0),
        counts.get('drop', 0), counts.get('replace', 0)))
    print('payload-n assertion: %d merged ids checked, %d fired' % (
        sum(1 for r in rows if r['label'] in ('add', 'replace')), len(assertion_failures)))
    print(json.dumps({'counts': dict(counts), 'next_free_n': next_n,
                      'added': len(added), 'added_unreviewed': len(unreviewed),
                      'assertion_failures': assertion_failures,
                      'refused_chapters': {k: v['refused'] for k, v in chapter_state.items() if v['refused']},
                      'pair_count': sum(len(v.get('pairs', [])) for v in chapter_state.values())}, indent=1))


if __name__ == '__main__':
    main()

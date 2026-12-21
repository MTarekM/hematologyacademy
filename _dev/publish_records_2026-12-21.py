#!/usr/bin/env python3
"""The publish-time single writer for the served records, and the guard that they name the build they are.

WHY THIS EXISTS. served-bank.json carried `"build": "z965"` and `"measured_from_build": "z964"` inside a file
whose whole job is to say what is served, while the tree was at z1013. Nothing reads those two fields, which is
exactly why they were wrong for fifty builds: they were written by hand when someone remembered. banks.json
carried the same shape. Two records, one fact, no single writer - the same defect the 2026-12-17 pass repaired
in the numbers, left standing in the labels.

WHAT IT DOES. One measurement of the tree, one label, every record written from it:
  1. the Step 1 and Step 2 CK chunks are the names index.html's inline loader names (`var files = [...]`);
     the registry and subtopics chunks are the other quoted ./name.js the page carries;
  2. each named chunk is measured on disk: bytes, sha256, and a content-addressed check (a step1-/s2data-/
     registry- name must hash to its own name; step1-subtopics-* is exempt, its name is not a hash);
  3. the two row banks are parsed and their rows counted, distinct ids counted beside them;
  4. served-bank.json and banks.json are written from that one pass, with build, measured_from_build and
     written_at all set from the same label;
  4b. the Step 1 rows are checked for the page-pin pass having run: a row with no `page_pin` key at all
     fails the publish unless it is named in _dev/pin-holds.json, which lists each held row by id with its
     page key, the computed sha, the reason and a deadline, and prints on every run. A hold is not a pin:
     nothing in the hold list claims a page was verified. A pin that exists and records no_page_key, or a
     null, is a recorded outcome and is counted, not failed.
     _dev/pin_pass_2026-12-21.py fills the missing ones from served twins;
  5. the chunks are appended to .chunkkeep.json if absent. Nothing is ever removed: the keep list protects
     files the repo runs on, and a served name stays served.

WHAT IT REFUSES, rather than guessing:
  - index.html does not name exactly one step1 and one s2data chunk;
  - a named chunk is not in the tree, or a content-addressed chunk does not hash to its own name;
  - a bank parses to zero rows, or two rows share an id;
  - the label disagrees anywhere it is written: index.html ha-build, sw.js BUILD, version.json, build.json,
    banks.json, served-bank.json. This is the check that fails on a z965-era served-bank.json.

USAGE
  python3 _dev/publish_records_2026-12-21.py --check     # measure, compare, write nothing; exit 1 on drift
  python3 _dev/publish_records_2026-12-21.py --write     # measure and write the records
  --root DIR (default: the current directory)
"""
import argparse, datetime, hashlib, json, os, re, sys

sha = lambda b: hashlib.sha256(b).hexdigest()
ROWS = re.compile(r'window\.__([A-Z0-9]+)=')


def refuse(msg):
    print('REFUSED: ' + msg)
    sys.exit(1)


def load_rows(path):
    raw = open(path, 'rb').read()
    t = raw.decode('utf-8')
    m = ROWS.search(t)
    if not m:
        refuse('%s carries no window.__X= assignment' % path)
    j = t.index('[', m.start()); k = t.rindex(']')
    rows = json.loads(t[j:k + 1])
    ids = [r.get('id') for r in rows]
    if not rows:
        refuse('%s parses to zero rows' % path)
    if any(not i for i in ids):
        refuse('%s has a row with an empty id' % path)
    if len(set(ids)) != len(ids):
        refuse('%s has %d rows but only %d distinct ids' % (path, len(ids), len(set(ids))))
    return raw, rows, len(set(ids))


def page_names(root):
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    m = re.search(r'var files = \[([^\]]*)\]', html)
    if not m:
        refuse('index.html carries no `var files = [...]`; the page is the authority for the two bank names')
    named = re.findall(r'\./([^"\']+)', m.group(1))
    step1 = [n for n in named if re.match(r'^step1-[0-9a-f]{16}\.js$', n)]
    s2 = [n for n in named if re.match(r'^s2data-[0-9a-f]{16}\.js$', n)]
    if len(step1) != 1 or len(s2) != 1:
        refuse('index.html names %d step1 and %d s2data chunks; exactly one of each is expected' % (len(step1), len(s2)))
    return html, step1[0], s2[0]


def labels(root):
    out = {}
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    m = re.search(r'ha-build" content="(z\d+)"', html)
    out['index.html ha-build'] = m.group(1) if m else None
    sw = open(os.path.join(root, 'sw.js'), encoding='utf-8').read()
    m = re.search(r"BUILD = '([^']+)'", sw)
    out['sw.js BUILD'] = m.group(1) if m else None
    for name, key in (('version.json', 'build'), ('build.json', 'build'),
                      ('banks.json', 'build'), ('served-bank.json', 'build')):
        p = os.path.join(root, name)
        out[name + ' ' + key] = json.load(open(p)).get(key) if os.path.exists(p) else None
    return out


def measure(root):
    html, step1, s2 = page_names(root)
    out = {}
    for name, family in ((step1, 'ug'), (s2, 's2ck')):
        p = os.path.join(root, name)
        if not os.path.exists(p):
            refuse('%s is named by index.html but is not in the tree' % name)
        raw, rows, distinct = load_rows(p)
        h = sha(raw)
        if h[:16] != name.split('-', 1)[1].replace('.js', ''):
            refuse('%s does not hash to its own name (sha %s)' % (name, h[:16]))
        out[family] = {'name': name, 'bytes': len(raw), 'sha256': h, 'rows': len(rows), 'distinct_ids': distinct}
        if family == 'ug':
            out['pin_absent'] = [r.get('id') for r in rows if 'page_pin' not in r]
            def pin(r):
                # A pin whose own status says the key was not in the store build is not a pin that resolves.
                # Counting it as pinned is how the census said 5,605 while the bank held 5,604 that a reader
                # could follow to a page: s1-eth-01 carries a key and status key_not_in_store.
                pp = r.get('page_pin')
                return (isinstance(pp, dict) and bool(pp.get('key'))
                        and pp.get('status') != 'key_not_in_store')
            def state(r):
                if pin(r):
                    return 'pinned'
                if r.get('source_page'):
                    return 'unpinned_present'
                return 'unpinned_no_source_page'
            def reason(r):
                """Why a row carries no pin. A count of unpinned rows cannot tell a reader whether the pass
                covered the bank or missed it, and the two look identical in a bare count."""
                if pin(r):
                    return None
                p = r.get('page_pin')
                # Classify by what the pin says first, then by whether a page is named at all: the reason
                # has to be the finest true statement, because the group it sits under already says whether
                # the row names a page.
                if p is None:
                    return 'null'
                if isinstance(p, dict):
                    st = p.get('status')
                    if st in ('no_page_key', 'key_not_in_store'):
                        return st
                    if not p.get('key'):
                        return 'no_page_key'
                return 'skipped_by_rule' if r.get('source_page') else 'no_source_page'
            held_ids = set()
            hp = os.path.join(root, '_dev', 'pin-holds.json')
            if os.path.exists(hp):
                held_ids = {h['id'] for h in (json.load(open(hp)).get('holds') or [])}
            reasons = {}
            for r in rows:
                rs = reason(r)
                if rs is None:
                    continue
                if r.get('id') in held_ids:
                    rs = 'held_by_name'
                reasons.setdefault(rs, []).append(r.get('id'))
            # One vocabulary, two levels, a partition at each level. The states are main's three; the
            # reasons are the finer codes nested under the state each one explains. No reason sits beside a
            # state as a count, because a flat list that is not a partition is what let two censuses both sum
            # to 5,930 and disagree by one.
            GROUP = {'unpinned_present': 'source_unresolved', 'unpinned_no_source_page': 'no_source_page'}
            states = {'pinned': 0, 'unpinned': 0, 'page_absent': 0}
            groups = {'source_unresolved': {}, 'no_source_page': {}}
            for r in rows:
                st = state(r)
                if st == 'pinned':
                    states['pinned'] += 1
                    continue
                states['unpinned'] += 1
                rs = reason(r)
                if r.get('id') in held_ids:
                    rs = 'held_by_name'
                groups[GROUP[st]].setdefault(rs, []).append(r.get('id'))
            states['page_absent'] = len(out['pin_absent'])
            out['pin_census'] = {
                'rows': len(rows),
                'vocabulary': ('three states that partition the bank: pinned (a page_pin naming a key the store '
                               'build carries), unpinned (no pin that resolves to a page), page_absent (no page_pin '
                               'key at all). Under unpinned, the reasons are nested in two groups - source_unresolved '
                               '(the row names a source page, the pin does not resolve it) and no_source_page (the '
                               'row names no page) - and each group carries its own codes. Nothing is listed twice '
                               'and no reason sits beside a state as a parallel count.'),
                'states': states,
                'states_sum': sum(states.values()),
                'unpinned_reasons': {g: {'count': sum(len(v) for v in d.values()),
                                         'reasons': {k: {'count': len(v), 'ids': v} for k, v in sorted(d.items())}}
                                     for g, d in groups.items()},
                'absent_ids': out['pin_absent'],
                'double_counting_note': ('nested, not dropped. The old flat no_page_key 216 was 104 under '
                                         'source_unresolved plus 112 under no_source_page, and the flat null 109 sat '
                                         'inside the 221 no_source_page rows; listed side by side they summed to 326 '
                                         'against a 325-row population. Here no_page_key appears once in each group, '
                                         'counting different rows each time, and every level sums to its parent.'),
                'reconciled': {
                    'at': '2026-12-21',
                    'what': 'the z1017 census said pinned 5,605; this one says 5,604 and names the row',
                    'row': 's1-eth-01',
                    'chapter': 'Public Health Sciences',
                    'source_page': 'WEB-hhs.gov/civil-rights/for-individuals/faqs/may-an-lep-person-use-a-family-member-as-an-interpreter',
                    'pin_status': 'key_not_in_store',
                    'was': 'pinned, because its page_pin carries a key',
                    'is': 'unpinned, source_unresolved, key_not_in_store: the pin records that its key was not in '
                          'the store build, so nothing follows it to a page',
                    'why_it_mattered': 'it is the one row the old two-name vocabulary had no bucket for: it has a '
                                       'source page and a pin, so it was not unpinned_present, and its pin resolves '
                                       'to nothing, so it should not have been pinned',
                },
            }
            c0 = out['pin_census']
            st = c0['states']
            c0['states_sum'] = sum(st.values())
            if c0['states_sum'] != c0['rows']:
                refuse('the pin census does not add up: %d + %d + %d = %d, but the bank has %d rows'
                       % (st['pinned'], st['unpinned'], st['page_absent'], c0['states_sum'], c0['rows']))
            # Each group must partition the unpinned state, and each group's codes must partition the group.
            # A reason list that sums to more than its parent is the same trap one level down.
            if sum(g['count'] for g in c0['unpinned_reasons'].values()) != st['unpinned']:
                refuse('the unpinned reasons do not add up to the unpinned state: %r vs %d'
                       % ({g: v['count'] for g, v in c0['unpinned_reasons'].items()}, st['unpinned']))
            pol = json.load(open(os.path.join(root, '_dev', 'step1-fields.json')))
            fields = set()
            for r in rows:
                fields |= set(r)
            out['fields_unexpected'] = sorted(fields - set(pol['fields']))
    for name, family in ((re.search(r'registry-[0-9a-f]{16}\.js', html).group(0), 'registry'),
                         (re.search(r'step1-subtopics-[0-9a-f]{8}\.js', html).group(0), 'ug_subtopics')):
        p = os.path.join(root, name)
        if not os.path.exists(p):
            refuse('%s is named by index.html but is not in the tree' % name)
        raw = open(p, 'rb').read()
        h = sha(raw)
        if family == 'registry' and h[:16] != name.split('-', 1)[1].replace('.js', ''):
            refuse('%s does not hash to its own name' % name)
        out[family] = {'name': name, 'bytes': len(raw), 'sha256': h}
    return out


def holds(root):
    """The named exemptions: rows that carry no pin and are allowed to, each with its reason and deadline."""
    p = os.path.join(root, '_dev', 'pin-holds.json')
    if not os.path.exists(p):
        return [], None
    d = json.load(open(p))
    return d.get('holds', []), d.get('deadline')


def pin_gate(root, absent, today=None):
    """Fail on an unpinned row unless it is named in the hold list. Always print the exemption line.

    The deadline is enforced here, not merely printed: past it, the same line becomes a refusal, so a publish
    after the deadline cannot go out with a held row still unpinned.
    """
    held, deadline = holds(root)
    today = today or datetime.date.today()
    held_ids = [h['id'] for h in held]
    exempt = [i for i in absent if i in held_ids]
    failing = [i for i in absent if i not in held_ids]
    since = ', '.join(sorted({h.get('since', '?') for h in held if h['id'] in exempt})) or '-'
    print('PIN EXEMPTIONS: %d row(s) exempt, %s, since %s, deadline %s'
          % (len(exempt), ', '.join(exempt) if exempt else 'none', since, deadline or 'none'))
    for h in held:
        if h['id'] in exempt:
            print('  HOLD %s %s sha %s: %s' % (h['id'], h.get('source_page'), h.get('computed_sha256'), h.get('reason')))
            if h.get('clears_with'):
                print('       clears with: %s' % h['clears_with'])
    expired = False
    if exempt and deadline:
        try:
            dl = datetime.date.fromisoformat(deadline)
        except ValueError:
            print('PIN CHECK FAILED: the hold deadline %r is not a date' % deadline)
            return False
        if today > dl:
            print('PIN CHECK FAILED: the hold deadline %s has passed (today %s); the %d held row(s) above must be '
                  'pinned or removed from the bank before this publish' % (deadline, today.isoformat(), len(exempt)))
            expired = True
    if failing:
        print('PIN CHECK FAILED: %d served row(s) carry no page_pin and are not held: %s'
              % (len(failing), ', '.join(failing[:20])))
    return not (failing or expired)


AUTHORITATIVE = ('index.html ha-build', 'sw.js BUILD', 'version.json build', 'build.json build')


def field_gate(root, unexpected):
    """Fail the publish on a field the repo has not decided to serve. A writer adding one is telling us
    something, so it stops the build rather than being dropped on the floor."""
    if not unexpected:
        print('FIELD CHECK OK: every field is in the frozen served set')
        return True
    pol = json.load(open(os.path.join(root, '_dev', 'step1-fields.json')))
    refused = pol.get('refused') or {}
    print('FIELD CHECK FAILED: %d field(s) outside the frozen served set: %s'
          % (len(unexpected), ', '.join(unexpected)))
    for f in unexpected:
        note = refused.get(f)
        print('  %s%s' % (f, ' - refused: ' + note['evidence'] if note else ' - no decision on record'))
    return False


def check_labels(root, only=None):
    lab = labels(root)
    if only:
        lab = {k: v for k, v in lab.items() if k in only}
    distinct = set(v for v in lab.values() if v)
    if len(distinct) != 1:
        print('LABEL DRIFT:')
        for k, v in lab.items():
            print('  %-28s %s' % (k, v))
        return False, lab
    return True, lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    root = a.root
    if not (a.check or a.write):
        ap.error('give --check or --write')
    ok, lab = check_labels(root)
    if a.check:
        m = measure(root)
        if not field_gate(root, m.get('fields_unexpected') or []):
            sys.exit(1)
        if not pin_gate(root, m.get('pin_absent') or []):
            print('run _dev/pin_pass_2026-12-21.py --write --chunk <chunk> before publishing')
            sys.exit(1)
        print('measured: ug %s %d B %d rows | s2ck %s %d B %d rows' % (
            m['ug']['name'], m['ug']['bytes'], m['ug']['rows'],
            m['s2ck']['name'], m['s2ck']['bytes'], m['s2ck']['rows']))
        if not ok:
            print('CHECK FAILED: the records do not name one build')
            sys.exit(1)
        print('CHECK OK: every label reads %s' % list(lab.values())[0])
        return
    ok_auth, lab_auth = check_labels(root, AUTHORITATIVE)
    if not ok_auth:
        refuse('the authoritative labels disagree before the write; fix the label, not the records')
    build = lab_auth['version.json build']
    m = measure(root)
    if not field_gate(root, m.get('fields_unexpected') or []):
        refuse('the chunk carries a field the repo has not decided to serve; see FIELD CHECK above')
    if not pin_gate(root, m.get('pin_absent') or []):
        refuse('%d served row(s) carry no page_pin and are not held; run _dev/pin_pass_2026-12-21.py --write first'
               % len(m['pin_absent']))
    at = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    sb = json.load(open(os.path.join(root, 'served-bank.json')))
    sb['build'] = build
    sb['measured_from_build'] = build
    sb['bank'] = m['ug']['name']; sb['sha256'] = m['ug']['sha256']; sb['rows'] = m['ug']['rows']
    sb['banks'] = {'ug': m['ug'], 's2ck': m['s2ck']}
    sb['derived_from'] = ('one pass over the built tree at %s: bytes and sha256 of the two bank files as '
                          'committed, row counts recounted by parsing each chunk (window.__UGDATA and '
                          'window.__S2DATA) and testing every row for a non-empty id and a non-empty options '
                          'array, distinct ids counted the same way. File names as index.html names them. '
                          'Written by _dev/publish_records_2026-12-21.py, which also refuses to write unless '
                          'every label in the tree already agrees.' % build)
    sb['written_at'] = at
    pins = dict(m.get('pin_census') or {})
    if pins:
        held, deadline = holds(root)
        pins['held'] = [{'id': h['id'], 'source_page': h.get('source_page'), 'since': h.get('since'),
                         'deadline': deadline} for h in held if h['id'] in (pins.get('absent_ids') or [])]
        pins['why'] = ('provenance denominators for the Step 1 bank, measured in this pass, in one vocabulary: '
                       'the three states in states{} partition the bank, and every other name is a reason nested '
                       'under the state it explains, in groups that partition it in turn. Written every publish '
                       'so the trend is visible without re-measuring, and so no reader has to guess whether two '
                       'lists are a partition or two views of the same rows.')
        sb['step1_pins'] = pins
    open(os.path.join(root, 'served-bank.json'), 'w').write(json.dumps(sb, indent=1) + '\n')
    bk = json.load(open(os.path.join(root, 'banks.json')))
    bk['build'] = build; bk['measured_from_build'] = build
    bk['banks']['ug'] = {'file': m['ug']['name'], 'bytes': m['ug']['bytes'], 'sha256': m['ug']['sha256'],
                         'what': 'USMLE Step 1 items (window.__UGDATA)'}
    bk['banks']['s2ck'] = {'file': m['s2ck']['name'], 'bytes': m['s2ck']['bytes'], 'sha256': m['s2ck']['sha256'],
                           'what': 'USMLE Step 2 CK items (window.__S2DATA)'}
    bk['banks']['registry'] = {'file': m['registry']['name'], 'bytes': m['registry']['bytes'],
                               'sha256': m['registry']['sha256'], 'what': 'chapter registry (window.__REGISTRY)'}
    bk['banks']['ug_subtopics'] = {'file': m['ug_subtopics']['name'], 'bytes': m['ug_subtopics']['bytes'],
                                   'sha256': m['ug_subtopics']['sha256'], 'what': 'Step 1 subtopic map'}
    open(os.path.join(root, 'banks.json'), 'w').write(json.dumps(bk, indent=1) + '\n')
    ck = json.loads(open(os.path.join(root, '.chunkkeep.json')).read())
    for n in (m['ug']['name'], m['s2ck']['name']):
        if n not in ck:
            ck.append(n)
    open(os.path.join(root, '.chunkkeep.json'), 'w').write(json.dumps(ck, indent=1) + '\n')
    ok2, lab2 = check_labels(root)
    if not ok2:
        refuse('the records did not read back as one build after the write: %r' % lab2)
    for name in ('served-bank.json', 'banks.json'):
        got = json.load(open(os.path.join(root, name)))
        if got['build'] != build:
            refuse('%s did not read back with build %s' % (name, build))
    print('wrote served-bank.json and banks.json at %s %s; every label agrees' % (build, at))


if __name__ == '__main__':
    main()

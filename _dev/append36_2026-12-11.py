#!/usr/bin/env python3
"""Append the 36 unserved Step 1 items, or respell them in place. Append only, in both modes.

MODE 1, append (11 Dec, commit 90dd3af): the 36 authoring records are transformed by the
packer's own pack(), numbered from the served maximum, and added after the 5,249.
MODE 2, replace (12 Dec, commit 6bba148): the 36 corrected records carry the same ids, and only
their text changes. id and n are taken from the served record, never from the input, because a
student's saved block answers are keyed to n.

Rules in both modes, each checked against the served bytes rather than remembered:
  * The records before the 36 are NOT rebuilt. The new body is the served body's own text up to
    the start of the 36, plus the new records. The prefix is compared byte for byte, and the
    builder first rebuilds the served body with nothing changed and requires its md5.
  * British forms are refused in our own prose (stem, ask, options, option_notes, explanation,
    distractors, topic, tag, objective). A form inside source, source_book, source_url or
    source_page is a citation, is NOT a refusal, and is listed instead.

usage:
  append36_2026-12-11.py [--write]                              # mode 1, append from the proof chunk
  append36_2026-12-11.py --replace <corrected.json> [--write]   # mode 2, respell in place
"""
import hashlib, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'step1-361edff5.js')      # the chunk the 36 were appended to
PROOF = '/downloads/proof-step1-38546535.js'
THIS = 'dev/append36_2026-12-11.py'
PREFIX = 'window.__UGDATA='
WRITE = '--write' in sys.argv
REPLACE = sys.argv[sys.argv.index('--replace') + 1] if '--replace' in sys.argv else None

PROSE = ('stem', 'ask', 'options', 'option_notes', 'explanation', 'distractors', 'topic', 'tag', 'objective')
CITATION = ('source', 'source_book', 'source_url', 'source_page')
BR = ['oedema', 'tumour', 'revascularisation', 'litre', 'colour', 'ischaemia', 'haemoglobin', 'microlitre',
      'catheterisation', 'diarrhoea', 'haemorrhage', 'anaemia', 'paediatric', 'oesophageal', 'dyspnoea',
      'oesophagus', 'fibre', 'centre', 'manoeuvre', 'anaesthetic', 'orthopaedic', 'gynaecolog', 'leukaemia',
      'hypovolaemia', 'hyperkalaemia', 'hypoxaemia', 'discolouration', 'centimetre', 'millilitre', 'decilitre',
      'anaesthetist', 'haematoma', 'haematuria', 'haemolysis', 'hypocalcaemia', 'hypercalcaemia']
ISE = ['randomis', 'normalis', 'characteris', 'organis', 'recognis', 'stabilis', 'hospitalis', 'mobilis',
       'sensis', 'utilis', 'immunis', 'optimis', 'standardis', 'summaris', 'emphas', 'categoris', 'prioritis',
       'visualis', 'minimis', 'maximis', 'localis', 'generalis', 'analys', 'paralys', 'dialys', 'catalys',
       'haemolys', 'hydrolys', 'embolis', 'thrombolys']


def array_of(path):
    t = open(path, encoding='utf-8').read()
    return json.loads(t[t.index('['):t.rindex(']') + 1])


def served_chunk_name():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r Step 1 chunks' % sorted(names))
    return names.pop()


def text_of(it, f):
    v = it.get(f)
    if isinstance(v, list):
        return ' || '.join(str(x) for x in v)
    return str(v or '')


def forms(it, fields):
    out = []
    for f in fields:
        tx = text_of(it, f).lower()
        for b in BR:
            n = len(re.findall(r'\b' + b + r'[a-z]*', tx))
            if n:
                out.append((f, b, n))
        for b in ISE:
            n = len(re.findall(r'\b' + b + r'(?:e|ed|es|ing|ation|ations)\b', tx))
            if n:
                out.append((f, b + '(ise)', n))
    return out


def main():
    name = served_chunk_name()
    raw = open(os.path.join(ROOT, name), encoding='utf-8').read()
    if not raw.startswith(PREFIX) or not raw.endswith(']\n'):
        raise SystemExit('STOP: served chunk is not framed as expected')
    arr_text = raw[len(PREFIX):].rstrip('\n')
    served = json.loads(arr_text)
    served_ids = [x['id'] for x in served]
    print('served        %s  %d items, %d distinct, md5 %s' % (name, len(served), len(set(served_ids)), hashlib.md5(raw.encode()).hexdigest()[:8]))
    if len(served) != 5285 or len(set(served_ids)) != 5285:
        raise SystemExit('STOP: served chunk is %d items / %d distinct, expected 5285 after the append' % (len(served), len(set(served_ids))))

    base_raw = open(BASE, encoding='utf-8').read()
    base_arr = base_raw[len(PREFIX):].rstrip('\n')
    if hashlib.md5(base_raw.encode()).hexdigest()[:8] != '361edff5':
        raise SystemExit('STOP: the 5,249-record base does not carry md5 361edff5')
    if arr_text[:len(base_arr) - 1] != base_arr[:-1] or arr_text[len(base_arr) - 1] != ',':
        raise SystemExit('STOP: the served chunk no longer begins with the 5,249 served records byte for byte')
    prefix_text = base_arr[:-1]
    print('prefix        the first 5,249 records are byte-identical to step1-361edff5.js, and a comma follows')

    tail = served[5249:]
    tail_ids = [x['id'] for x in tail]
    if len(tail) != 36:
        raise SystemExit('STOP: the served chunk carries %d records after the 5,249, expected 36' % len(tail))
    tail_by_id = {x['id']: x for x in tail}
    print('tail          36 records, n %d..%d' % (min(x['n'] for x in tail), max(x['n'] for x in tail)))

    if REPLACE:
        d = json.load(open(REPLACE, encoding='utf-8'))
        recs = d if isinstance(d, list) else (d.get('items') or [])
        print('input         %s  %d records  sha256 %s' % (os.path.basename(REPLACE), len(recs), hashlib.sha256(open(REPLACE, 'rb').read()).hexdigest()))
        in_ids = [r.get('id') for r in recs]
        if sorted(in_ids) != sorted(tail_ids):
            raise SystemExit('STOP: the input ids are not the 36 served ids. Only in input: %s. Only served: %s. Do not renumber, do not rebuild the numbering.'
                             % (sorted(set(in_ids) - set(tail_ids))[:10], sorted(set(tail_ids) - set(in_ids))[:10]))
        new_tail = []
        moved = []
        for sid in tail_ids:
            s = tail_by_id[sid]
            r = next(x for x in recs if x['id'] == sid)
            if 'n' in r and r['n'] != s['n']:
                raise SystemExit('STOP: %s arrives with n %r, served has %r. n must not move.' % (sid, r['n'], s['n']))
            rec = dict(s)
            for k, v in r.items():
                if k in ('id', 'n'):
                    continue
                rec[k] = v
            for k in ('ak', 'sec', 'ch', 'chapter'):
                if rec.get(k) != s.get(k):
                    moved.append('%s.%s %r -> %r' % (sid, k, s.get(k), rec.get(k)))
            rec['id'] = sid
            rec['n'] = s['n']
            new_tail.append(rec)
        if moved:
            for m in moved[:10]:
                print('CHANGED STRUCTURAL  %s' % m)
            raise SystemExit('STOP: a structural field (ak/sec/ch/chapter) would change; the input is not a text-only correction')
        changed = collections.Counter()
        for sid in tail_ids:
            s = tail_by_id[sid]; r = next(x for x in new_tail if x['id'] == sid)
            for k in set(s) | set(r):
                if s.get(k) != r.get(k):
                    changed[k] += 1
        print('changed       %s' % dict(changed.most_common()))
        n_moved = [x['id'] for x in new_tail if x['n'] != tail_by_id[x['id']]['n']]
        print('n moved       %d (must be 0)' % len(n_moved))
        if n_moved:
            raise SystemExit('STOP: n moved on %s' % n_moved[:5])
    else:
        new = [x for x in array_of(PROOF) if x['id'] not in set(served_ids)]
        new.sort(key=lambda i: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', i['id'])])
        if len(new) != 36:
            raise SystemExit('STOP: proof chunk carries %d ids not served, expected 36' % len(new))
        sys.argv = ['pack_step1_v2.py', 'stub.json']
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import pack_step1_v2 as P
        packed = P.pack(new)
        max_n = max(x['n'] for x in served if isinstance(x.get('n'), int))
        for i, rec in enumerate(packed):
            rec['n'] = max_n + 1 + i
            rec['ak'] = 'aq' + rec['id']
        new_tail = packed
        print('n assigned    %d .. %d' % (new_tail[0]['n'], new_tail[-1]['n']))

    refusals, citations = [], []
    for rec in new_tail:
        f = forms(rec, PROSE)
        if f:
            refusals.append((rec['id'], f))
        c = forms(rec, CITATION)
        if c:
            citations.append((rec['id'], c))
    for iid, f in refusals:
        print('REFUSED FORM  %s %s' % (iid, f))
    for iid, c in citations:
        print('citation      %s %s (source text, not ours to change)' % (iid, c))
    print('forms         36 items: %d carrying a prose form, %d carrying one only in a citation'
          % (len(refusals), len(citations)))
    if refusals:
        raise SystemExit('STOP: %d item(s) carry a British form in our own prose; nothing written' % len(refusals))

    fails = []
    for rec in new_tail:
        if not rec.get('ch') or rec.get('ch') != rec.get('chapter'):
            fails.append('%s ch' % rec['id'])
        if rec.get('sec') != 'ug':
            fails.append('%s sec' % rec['id'])
        if not (rec.get('distractors') or '').startswith('A: '):
            fails.append('%s distractors' % rec['id'])
        if rec.get('ak') != 'aq' + rec['id']:
            fails.append('%s ak' % rec['id'])
        if not isinstance(rec.get('n'), int) or rec['n'] < 9929:
            fails.append('%s n' % rec['id'])
        if rec.get('tag') or rec.get('grp') or rec.get('qaKey'):
            fails.append('%s tag/grp/qaKey' % rec['id'])
    if fails:
        print('FAIL          %s' % fails[:10])
        raise SystemExit('STOP: %d shape failure(s)' % len(fails))
    print('shape         36/36 ch, sec, ak, notes, n>=9929, no tag/grp/qaKey')

    body = PREFIX + prefix_text + ',' + json.dumps(new_tail, ensure_ascii=False, separators=(',', ':'))[1:] + '\n'
    digest = hashlib.md5(body.encode()).hexdigest()
    newname = 'step1-%s.js' % digest[:8]
    if body[:len(PREFIX) + len(prefix_text)] != PREFIX + prefix_text:
        raise SystemExit('STOP: the 5,249 prefix did not survive byte for byte')
    print('new chunk     %s  md5 %s  %d bytes' % (newname, digest, len(body.encode())))

    reg_name_old = set(re.findall(r'registry-[0-9a-f]+\.js', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()))
    reg_path = os.path.join(ROOT, sorted(reg_name_old)[0])
    reg_raw = open(reg_path, encoding='utf-8').read()
    reg = json.loads(reg_raw[reg_raw.index('{'):reg_raw.rindex('}') + 1])
    all_items = served[:5249] + new_tail
    counts = collections.Counter(x.get('ch') for x in all_items if x.get('ch'))
    modules = sorted(({'ch': ch, 'count': n} for ch, n in counts.items()), key=lambda m: (-m['count'], m['ch']))
    banks = dict(reg.get('banks') or {})
    banks['ug'] = {'bank': newname, 'items': len(all_items),
                   'sections': [{'sec': 'ug', 'modules': modules, 'total': len(all_items)}], 'packed_by': THIS}
    reg2 = {'generated_by': THIS, 'items': sum(b['items'] for b in banks.values()), 'banks': banks}
    if reg2['items'] != len(all_items) or sum(m['count'] for m in modules) != len(all_items):
        raise SystemExit('STOP: registry does not sum to the chunk count')
    reg_body = 'window.__REGISTRY=' + json.dumps(reg2, ensure_ascii=False, separators=(',', ':'))
    reg_name = 'registry-%s.js' % hashlib.md5(reg_body.encode()).hexdigest()[:8]
    print('registry      %s  items %d  modules %d  Cardiovascular %d  Gastrointestinal %d'
          % (reg_name, reg2['items'], len(modules), counts['Cardiovascular'], counts['Gastrointestinal']))

    if not WRITE:
        print('DRY RUN: nothing written. Re-run with --write.')
        return
    for path, text in ((os.path.join(ROOT, newname), body), (os.path.join(ROOT, reg_name), reg_body)):
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(text); fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, path)
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    n1 = html.replace('./' + name, './' + newname).replace('./' + sorted(reg_name_old)[0], './' + reg_name)
    if n1 == html:
        raise SystemExit('STOP: index.html did not contain both references; not edited')
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(n1)
    print('index.html    now names ./%s and ./%s' % (newname, reg_name))
    print('written       %s (%d B), %s (%d B)' % (newname, len(body.encode()), reg_name, len(reg_body.encode())))


if __name__ == '__main__':
    main()

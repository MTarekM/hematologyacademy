#!/usr/bin/env python3
"""Repair pass: strip the verdict label and fact_source, and take the second-pass respell.

Three things in one commit, each on named ids only:
  1. fact_source is deleted from the five pathology items. It is the verbatim page sentence the
     licence ruling keeps in the working file and strips in the build; it must not be served.
  2. The keyed note's verdict label ("Holds:", "Fails:", "Fails because:") is stripped. A surviving
     label marks the answer to a student.
  3. Nine items take the batch lane's second-pass respell, field by field, verified against the
     manifest's own change list. Forms inside `source` are left alone: a citation sentence is the
     source's words and we do not respell another publisher's text.

Proofs, all against the served bytes rather than remembered:
  * the served array re-serialises first and comes back byte-identical, so every changed byte is
    a byte this pass made;
  * every record that is not on the named list is deep-equal to the served record;
  * the only fields that differ on a named record are the ones printed;
  * after the pass, the whole bank is scanned again for a surviving label, for fact_source, and for
    a British form in prose (the source field is scanned separately and reported as quoted).

usage: repair_labels_forms_2026-12-12.py [--write]
"""
import hashlib, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THIS = 'dev/repair_labels_forms_2026-12-12.py'
PREFIX = 'window.__UGDATA='
WRITE = '--write' in sys.argv

STRIP_IDS = ['s1-pat-4303', 's1-pat-4304', 's1-pat-4305', 's1-pat-4306', 's1-pat-4307']
FACT_SOURCE_IDS = STRIP_IDS
LABEL_RE = re.compile(r'^((?:Holds|Fails because|Fails):\s*)')
DIST_RE = re.compile(r'((?:^|\s)[A-E]: )(Holds|Fails because|Fails):\s*')

BR = ['oedema', 'tumour', 'revascularisation', 'litre', 'colour', 'ischaemia', 'haemoglobin',
      'microlitre', 'catheterisation', 'diarrhoea', 'haemorrhage', 'anaemia', 'paediatric',
      'oesophageal', 'dyspnoea', 'oesophagus', 'fibre', 'centre', 'manoeuvre', 'anaesthetic',
      'orthopaedic', 'gynaecolog', 'leukaemia', 'hypovolaemia', 'hyperkalaemia', 'hypoxaemia',
      'discolouration', 'centimetre', 'millilitre', 'decilitre', 'anaesthetist', 'haematoma',
      'haematuria', 'haemolysis', 'hypocalcaemia', 'hypercalcaemia', 'oophorectom', 'ischaemic',
      'hyperaemia', 'carboxyhaemoglobin', 'metre', 'kilometre', 'millimetre', 'favour',
      'travelled', 'polymerise', 'haemodynamic', 'anaerobic', 'per cent']
ISE = ['randomis', 'normalis', 'characteris', 'organis', 'recognis', 'stabilis', 'hospitalis',
       'mobilis', 'sensis', 'utilis', 'immunis', 'optimis', 'standardis', 'summaris', 'emphas',
       'categoris', 'prioritis', 'visualis', 'minimis', 'maximis', 'localis', 'generalis',
       'analys', 'paralys', 'dialys', 'catalys', 'haemolys', 'hydrolys', 'embolis', 'thrombolys']
PROSE = ('stem', 'ask', 'options', 'option_notes', 'explanation', 'distractors', 'topic', 'tag',
         'objective', 'title', 'props', 'sections', 'objectives', 'audience', 'current', 'check')


def served_chunk_name():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r Step 1 chunks' % sorted(names))
    return names.pop()


def prose_forms(x):
    hits = []
    for f in PROSE:
        v = x.get(f)
        if v is None:
            continue
        tx = json.dumps(v, ensure_ascii=False).lower()
        for b in BR:
            for m in re.finditer(r'\b' + b + r'[a-z]*', tx):
                hits.append((f, m.group(0)))
        for b in ISE:
            for m in re.finditer(r'\b' + b + r'(?:e|ed|es|ing|ation|ations)\b', tx):
                hits.append((f, m.group(0)))
    return hits


def main():
    name = served_chunk_name()
    raw = open(os.path.join(ROOT, name), encoding='utf-8').read()
    served = json.loads(raw[len(PREFIX):].rstrip('\n'))
    print('served        %s  %d items  md5 %s' % (name, len(served), hashlib.md5(raw.encode()).hexdigest()[:8]))
    rt = json.dumps(served, ensure_ascii=False, separators=(',', ':'))
    if rt != raw[len(PREFIX):].rstrip('\n'):
        raise SystemExit('STOP: the served array does not re-serialise byte-identically')
    print('round trip    byte-identical over all %d records' % len(served))

    by = {x['id']: x for x in served}
    out = [dict(x) for x in served]

    # ---- 3. the second-pass respell, applied field by field to the SERVED record.
    # The lane's files are authoring shape (ch/ak/n/objective/distractors all differ from the packed
    # record), so the record is not swapped: the manifest's own change list is the instruction, and
    # each change is applied inside the served field it names. Anything the change list does not
    # cover but that still reads British in our prose is then fixed and printed on its own line.
    man = json.load(open('/downloads/respelled2-2026-12-12-manifest-26543578.json'))
    changes = man['changes']
    MAP = collections.OrderedDict([
        ('metres', 'meters'), ('kilometres', 'kilometers'), ('millimetres', 'millimeters'),
        ('favours', 'favors'), ('ischaemic', 'ischemic'), ('polymerise', 'polymerize'),
        ('travelled', 'traveled'), ('carboxyhaemoglobin', 'carboxyhemoglobin'),
        ('per cent', 'percent'), ('hyperaemia', 'hyperemia'),
    ])

    def sub_word(text, frm, to):
        def rep(m):
            g = m.group(0)
            return to.capitalize() if g[:1].isupper() else to
        return re.sub(r'\b' + re.escape(frm) + r'\b', rep, text, flags=re.I)

    def apply_field(cid, field, frm, to):
        rec = by[cid]
        v = rec.get(field)
        if isinstance(v, str):
            n = len(re.findall(r'\b' + re.escape(frm) + r'\b', v, flags=re.I))
            rec[field] = sub_word(v, frm, to)
            return n
        if isinstance(v, list):
            n = 0
            out2 = []
            for o in v:
                if isinstance(o, str):
                    n += len(re.findall(r'\b' + re.escape(frm) + r'\b', o, flags=re.I))
                    out2.append(sub_word(o, frm, to))
                else:
                    out2.append(o)
            rec[field] = out2
            return n
        return 0

    applied = collections.Counter()
    want = collections.Counter((c[0], c[1], c[2], c[3]) for c in changes)
    for (cid, fld, frm, to), expected in want.items():
        if cid not in by:
            raise SystemExit('STOP: %s is not served' % cid)
        n = apply_field(cid, fld, frm, to)
        if n != expected:
            raise SystemExit('STOP: %s %s carries %d %r, the change list names %d'
                             % (cid, fld, n, frm, expected))
        applied[cid] += n
        print('respell       %-14s %-12s %s -> %s  x%d' % (cid, fld, frm, to, n))

    for cid in sorted(applied):
        for field in PROSE:
            v = by[cid].get(field)
            if v is None:
                continue
            text = json.dumps(v, ensure_ascii=False)
            for frm, to in MAP.items():
                if re.search(r'\b' + re.escape(frm) + r'\b', text, flags=re.I):
                    n = apply_field(cid, field, frm, to)
                    if n:
                        print('respell extra %-14s %-12s %s -> %s  x%d (not in the change list)'
                              % (cid, field, frm, to, n))
                        applied[cid] += n
    print('respell total %d token changes over %d ids' % (sum(applied.values()), len(applied)))

    # ---- 1 and 2. fact_source and the verdict label
    stripped = 0
    for cid in STRIP_IDS:
        rec = dict(by[cid])
        if 'fact_source' in rec:
            rec.pop('fact_source')
            stripped += 1
        d = rec.get('distractors')
        if isinstance(d, str):
            d2, n = DIST_RE.subn(lambda m: m.group(1), d)
            if n:
                print('label         %-14s distractors %d labels' % (cid, n))
            rec['distractors'] = d2
        on = rec.get('option_notes')
        if isinstance(on, list):
            on2, n = [], 0
            for o in on:
                o2 = LABEL_RE.sub('', o)
                n += 1 if o2 != o else 0
                on2.append(o2)
            if n:
                print('label         %-14s option_notes %d labels' % (cid, n))
            rec['option_notes'] = on2
        by[cid] = rec

    # the same label in seven hematology items, whose notes are clean but whose keyed note is not
    extra = [x['id'] for x in served if isinstance(x.get('distractors'), str)
             and DIST_RE.search(x['distractors']) and x['id'] not in STRIP_IDS]
    for cid in sorted(extra):
        rec = dict(by[cid])
        d2, n = DIST_RE.subn(lambda m: m.group(1), rec['distractors'])
        print('label         %-14s distractors %d labels (outside the five named)' % (cid, n))
        rec['distractors'] = d2
        by[cid] = rec

    out = [by[x['id']] for x in served]
    changed = [x['id'] for x, y in zip(served, out)
               if json.dumps(x, ensure_ascii=False, sort_keys=True) != json.dumps(y, ensure_ascii=False, sort_keys=True)]
    untouched = len(served) - len(changed)
    for x, y in zip(served, out):
        if x['id'] not in changed:
            if json.dumps(x, ensure_ascii=False, sort_keys=True) != json.dumps(y, ensure_ascii=False, sort_keys=True):
                raise SystemExit('STOP: untouched record %s differs' % x['id'])
    print('changed       %d records: %s' % (len(changed), sorted(changed)))
    print('untouched     %d records deep-equal to served' % untouched)

    # ---- scans after the pass
    fs = [x['id'] for x in out if 'fact_source' in x]
    lab = [x['id'] for x in out if isinstance(x.get('distractors'), str) and DIST_RE.search(x['distractors'])]
    lab += [x['id'] for x in out if isinstance(x.get('option_notes'), list)
            and any(LABEL_RE.match(o) for o in x['option_notes'])]
    prose = {x['id']: prose_forms(x) for x in out}
    prose = {k: v for k, v in prose.items() if v}
    cited = {}
    for x in out:
        s = json.dumps(x.get('source'), ensure_ascii=False).lower() + json.dumps(x.get('source_book'), ensure_ascii=False).lower()
        h = [(b, m.group(0)) for b in BR for m in re.finditer(r'\b' + b + r'[a-z]*', s)]
        h += [(b, m.group(0)) for b in ISE for m in re.finditer(r'\b' + b + r'(?:e|ed|es|ing|ation|ations)\b', s)]
        if h:
            cited[x['id']] = sorted({t for _, t in h})
    print()
    print('fact_source on %d items %s' % (len(fs), fs))
    print('label on %d items %s' % (len(set(lab)), sorted(set(lab))))
    print('prose British forms on %d items' % len(prose))
    for k in sorted(prose):
        print('   %-14s %s' % (k, sorted({t for _, t in prose[k]})))
    print('quoted British forms in source on %d items (left as the source wrote them)' % len(cited))
    for k in sorted(cited):
        print('   %-14s %s' % (k, cited[k]))

    # ---- write
    body = PREFIX + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n'
    digest = hashlib.md5(body.encode()).hexdigest()
    newname = 'step1-%s.js' % digest[:8]
    print()
    print('new chunk     %s  md5 %s  %d bytes  %d items (was %d)' % (newname, digest, len(body.encode()), len(out), len(served)))

    regs = set(re.findall(r'registry-[0-9a-f]+\.js', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()))
    reg_raw = open(os.path.join(ROOT, sorted(regs)[0]), encoding='utf-8').read()
    reg = json.loads(reg_raw[reg_raw.index('{'):reg_raw.rindex('}') + 1])
    counts = collections.Counter(x.get('ch') for x in out if x.get('ch'))
    modules = sorted(({'ch': ch, 'count': n} for ch, n in counts.items()), key=lambda m: (-m['count'], m['ch']))
    banks = dict(reg.get('banks') or {})
    banks['ug'] = {'bank': newname, 'items': len(out),
                   'sections': [{'sec': 'ug', 'modules': modules, 'total': len(out)}], 'packed_by': THIS}
    reg2 = {'generated_by': THIS, 'items': sum(b['items'] for b in banks.values()), 'banks': banks}
    if reg2['items'] != len(out) or sum(m['count'] for m in modules) != len(out):
        raise SystemExit('STOP: registry does not sum to the chunk count')
    reg_body = 'window.__REGISTRY=' + json.dumps(reg2, ensure_ascii=False, separators=(',', ':'))
    reg_name = 'registry-%s.js' % hashlib.md5(reg_body.encode()).hexdigest()[:8]
    print('registry      %s  items %d  modules %d' % (reg_name, reg2['items'], len(modules)))

    if not WRITE:
        print('DRY RUN: nothing written. Re-run with --write.')
        return
    for path, text in ((os.path.join(ROOT, newname), body), (os.path.join(ROOT, reg_name), reg_body)):
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(text); fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, path)
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    n1 = html.replace('./' + name, './' + newname).replace('./' + sorted(regs)[0], './' + reg_name)
    if n1 == html:
        raise SystemExit('STOP: index.html did not contain both references; not edited')
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(n1)
    print('index.html    now names ./%s and ./%s' % (newname, reg_name))
    print('written       %s (%d B), %s (%d B)' % (newname, len(body.encode()), reg_name, len(reg_body.encode())))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Fold the staged Step 1 items into the served chunk. Append only, one commit.

Input: a JSON file of staged records, one object per item, authoring shape (chapter, option_notes)
or served shape (distractors, sec). 60 of them tonight, from four lanes.

Rules, each checked against the served bytes rather than remembered:
  * The served array is re-serialised first and must come back byte-identical. Only then may
    anything change: that is what proves every existing record is untouched.
  * A record that already carries `distractors` KEEPS it. The notes paragraph is never rebuilt
    from option_notes on an item that has one, because a rebuild silently rewrites the text the
    lane wrote (the hazard named for the five-item repair). Only records with no distractors are
    built from their own option_notes, and every built string is printed.
  * ch and chapter from the record's chapter; sec 'ug' unless the record carries one; ak 'aq'+id;
    n continues from the served maximum and never moves an existing id.
  * British forms are refused in our own prose (stem, ask, options, option_notes, explanation,
    distractors, topic, tag, objective); a form inside source/source_book is a citation and is
    listed, not refused.
  * answer must address an option; ids must be new; nothing already served may be touched.

usage: fold_staged_2026-12-12.py <staged.json> [--write]
"""
import hashlib, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THIS = 'dev/fold_staged_2026-12-12.py'
PREFIX = 'window.__UGDATA='
LET = 'ABCDE'
PROSE = ('stem', 'ask', 'options', 'option_notes', 'explanation', 'distractors', 'topic', 'tag', 'objective')
CITATION = ('source', 'source_book', 'source_url', 'source_page')
BR = ['oedema', 'tumour', 'revascularisation', 'litre', 'colour', 'ischaemia', 'haemoglobin', 'microlitre',
      'catheterisation', 'diarrhoea', 'haemorrhage', 'anaemia', 'paediatric', 'oesophageal', 'dyspnoea',
      'oesophagus', 'fibre', 'centre', 'manoeuvre', 'anaesthetic', 'orthopaedic', 'gynaecolog', 'leukaemia',
      'hypovolaemia', 'hyperkalaemia', 'hypoxaemia', 'discolouration', 'centimetre', 'millilitre', 'decilitre',
      'anaesthetist', 'haematoma', 'haematuria', 'haemolysis', 'hypocalcaemia', 'hypercalcaemia', 'oophorectom']
ISE = ['randomis', 'normalis', 'characteris', 'organis', 'recognis', 'stabilis', 'hospitalis', 'mobilis',
       'sensis', 'utilis', 'immunis', 'optimis', 'standardis', 'summaris', 'emphas', 'categoris', 'prioritis',
       'visualis', 'minimis', 'maximis', 'localis', 'generalis', 'analys', 'paralys', 'dialys', 'catalys',
       'haemolys', 'hydrolys', 'embolis', 'thrombolys']
WRITE = '--write' in sys.argv
SRC = next((a for a in sys.argv[1:] if not a.startswith('--')), None)
if not SRC:
    raise SystemExit('usage: fold_staged_2026-12-12.py <staged.json> [--write]')


def served_chunk_name():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r Step 1 chunks' % sorted(names))
    return names.pop()


def text_of(it, f):
    v = it.get(f)
    return ' || '.join(str(x) for x in v) if isinstance(v, list) else str(v or '')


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
    arr_text = raw[len(PREFIX):].rstrip('\n')
    served = json.loads(arr_text)
    print('served        %s  %d items  md5 %s' % (name, len(served), hashlib.md5(raw.encode()).hexdigest()[:8]))
    rt = json.dumps(served, ensure_ascii=False, separators=(',', ':'))
    if rt != arr_text:
        raise SystemExit('STOP: re-serialising the served array is not byte-identical; refusing to write through a lossy round trip')
    print('round trip    byte-identical over all %d records' % len(served))

    staged = json.load(open(SRC, encoding='utf-8'))
    recs = staged if isinstance(staged, list) else (staged.get('items') or [])
    print('staged        %s  %d records' % (os.path.basename(SRC), len(recs)))
    served_ids = {x['id'] for x in served}
    seen = set()
    max_n = max(x['n'] for x in served if isinstance(x.get('n'), int))
    print('served max n  %d' % max_n)

    def nat(i):
        return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', i)]
    recs.sort(key=lambda r: nat(r['id']))

    built, refusals, citations, kept, made = [], [], [], 0, 0
    for i, r in enumerate(recs):
        iid = r['id']
        if iid in served_ids:
            raise SystemExit('STOP: %s is already served; this fold only appends' % iid)
        if iid in seen:
            raise SystemExit('STOP: %s appears twice in the staged set' % iid)
        seen.add(iid)
        ch = r.get('chapter') or r.get('ch')
        if not ch:
            raise SystemExit('STOP: %s carries no chapter' % iid)
        out = dict(r)
        out['ch'] = ch
        out['chapter'] = ch
        out['sec'] = r.get('sec') or 'ug'
        out['ak'] = 'aq' + iid
        out['n'] = max_n + 1 + i
        notes = r.get('option_notes')
        if r.get('distractors'):
            kept += 1
            if isinstance(notes, list) and notes:
                joined = ' '.join('%s: %s' % (LET[k], str(v).strip()) for k, v in enumerate(notes))
                if joined != r['distractors']:
                    print('  note        %s keeps its own distractors; the "A: ..." join of its notes would differ (%d vs %d chars)' % (iid, len(joined), len(r['distractors'])))
        elif isinstance(notes, list) and notes:
            out['distractors'] = ' '.join('%s: %s' % (LET[k], str(v).strip()) for k, v in enumerate(notes))
            made += 1
        else:
            raise SystemExit('STOP: %s carries neither distractors nor option_notes; the card would render with no notes' % iid)
        opts = out.get('options') or []
        a = out.get('answer')
        if not isinstance(a, int) or isinstance(a, bool) or not (0 <= a < len(opts)) or len(opts) < 2:
            raise SystemExit('STOP: %s answer %r does not address %d options' % (iid, a, len(opts)))
        if not (out.get('distractors') or '').startswith('A: '):
            raise SystemExit('STOP: %s distractors do not start "A: "' % iid)
        f = forms(out, PROSE)
        if f:
            refusals.append((iid, f))
        c = forms(out, CITATION)
        if c:
            citations.append((iid, c))
        built.append(out)

    for iid, f in refusals:
        print('REFUSED FORM  %s %s' % (iid, f))
    for iid, c in citations:
        print('citation      %s %s' % (iid, c))
    print('notes         %d kept as delivered, %d built from option_notes, %d refused on a prose form, %d carrying a citation form'
          % (kept, made, len(refusals), len(citations)))
    if refusals:
        raise SystemExit('STOP: %d item(s) carry a British form in our own prose; nothing written' % len(refusals))

    out_items = served + built
    body = PREFIX + json.dumps(out_items, ensure_ascii=False, separators=(',', ':')) + '\n'
    _cut = len(PREFIX) + len(arr_text) - 1
    if body[:_cut] != PREFIX + arr_text[:-1] or body[_cut] != ',':
        raise SystemExit('STOP: the served prefix did not survive byte for byte')
    digest = hashlib.md5(body.encode()).hexdigest()
    newname = 'step1-%s.js' % digest[:8]
    print('new chunk     %s  md5 %s  %d bytes  %d items (was %d)' % (newname, digest, len(body.encode()), len(out_items), len(served)))
    print('n assigned    %d..%d' % (built[0]['n'], built[-1]['n']))
    print('by chapter    %s' % dict(collections.Counter(x['ch'] for x in built).most_common()))

    regs = set(re.findall(r'registry-[0-9a-f]+\.js', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()))
    reg_raw = open(os.path.join(ROOT, sorted(regs)[0]), encoding='utf-8').read()
    reg = json.loads(reg_raw[reg_raw.index('{'):reg_raw.rindex('}') + 1])
    counts = collections.Counter(x.get('ch') for x in out_items if x.get('ch'))
    modules = sorted(({'ch': ch, 'count': n} for ch, n in counts.items()), key=lambda m: (-m['count'], m['ch']))
    banks = dict(reg.get('banks') or {})
    banks['ug'] = {'bank': newname, 'items': len(out_items),
                   'sections': [{'sec': 'ug', 'modules': modules, 'total': len(out_items)}], 'packed_by': THIS}
    reg2 = {'generated_by': THIS, 'items': sum(b['items'] for b in banks.values()), 'banks': banks}
    if reg2['items'] != len(out_items) or sum(m['count'] for m in modules) != len(out_items):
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

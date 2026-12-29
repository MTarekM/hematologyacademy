#!/usr/bin/env python3
"""Bank additions (MRCP + USMLE Step 1), served open until the target is reached and the banks are sealed.

usage (from the repo root):
  python3 -I _dev/bank-add/build.py add <batch-label> <authoring.json> [...]   # convert + append rows
  python3 -I _dev/bank-add/build.py emit                                     # write bank-add-<h>.js + loader, wire index.html

Rows live in _dev/bank-add/rows/<label>.json (one file per batch, the record to seal later).
Authoring item: {sub, t, p?, d, s, q, o[5], a, e, x[5], bank?}; bank defaults from sub (MRCP systems vs Step 1 chapters).
Options are shuffled deterministically by id; answer is a zero-based index.
"""
import hashlib, json, os, random, re, sys, glob, datetime
ROOT = '.'
D = '_dev/bank-add'
MRCP = {'Neurology':'NEURO','Endocrinology':'ENDO','Infectious diseases':'ID','Gastroenterology':'GASTRO','Cardiology':'CV',
        'Haematology':'HAEM','Respiratory medicine':'RESP','Renal medicine':'RENAL','Rheumatology':'RHEUM','Dermatology':'DERM',
        'Clinical sciences':'CS','Psychiatry':'PSYCH','Oncology':'ONCO','Statistics & Evidence-Based Medicine':'STAT',
        'Medical ophthalmology':'OPHTH','Geriatric medicine':'GERI','Palliative medicine and end of life care':'PALL',
        'Clinical pharmacology':'PHARM'}
S1 = {'Pathology':'pat','Cardiovascular':'cvs','Gastrointestinal':'git','Microbiology':'mic','Hematology and Oncology':'hem',
      'Musculoskeletal, Skin and Connective Tissue':'msk','Immunology':'imm','Endocrine':'end','Renal':'ren','Pharmacology':'pha',
      'Respiratory':'res','Biochemistry, Metabolism and Nutrition':'bio','Multisystem processes and disorders':'mul','Genetics':'gen',
      'Psychiatry':'psy','Reproductive':'rep','Molecular Biology':'mol','Public Health Sciences':'phs','Neurology and Special Senses':'neu'}
L = 'ABCDE'
SRC = 'Hematology Academy original question, written December 2026 (not taken from any question bank)'

def rows_all():
    out = []
    for f in sorted(glob.glob(D + '/rows/*.json')):
        out += json.load(open(f))
    return out

def convert(label, items):
    have = rows_all()
    cnt = {}
    for r in have:
        m = re.match(r'(.*)-(\d{4})$', r['id'])
        if m: cnt[m.group(1)] = max(cnt.get(m.group(1), 0), int(m.group(2)))
    out = []
    today = datetime.date.today().isoformat()
    for it in items:
        sub = it['sub']
        bank = it.get('bank') or ('mrcp' if sub in MRCP else 's1' if sub in S1 else None)
        if bank is None: sys.exit('unknown subject: ' + sub)
        if bank == 'mrcp' and sub == 'Psychiatry' and 'p' not in it: pass
        o, a, x = it['o'], it['a'], it['x']
        assert len(o) == 5 and len(x) == 5 and 0 <= a < 5, it['t']
        assert len(set(o)) == 5, ('duplicate option', it['t'])
        if bank == 'mrcp':
            p = int(it.get('p', 2)); pre = 'MRCP%d-%s-A' % (p, MRCP[sub])
        else:
            pre = 's1-add-' + S1[sub]
        cnt[pre] = cnt.get(pre, 0) + 1
        rid = '%s-%04d' % (pre, cnt[pre])
        order = list(range(5)); random.Random(rid).shuffle(order)
        opts = [o[i] for i in order]; ans = order.index(a)
        notes = ['%s: %s' % (L[k], x[order[k]].rstrip('.') + '.') for k in range(5)]
        base = {'id': rid, 'topic': it['t'], 'stem': it['s'], 'ask': it['q'], 'options': opts, 'answer': ans,
                'explanation': it['e'], 'distractors': ' '.join(notes), 'source': SRC, 'origin': 'original', 'added': today,
                'difficulty': it.get('d'), 'batch': label}
        if bank == 'mrcp':
            base.update({'part': p, 'system': sub, 'style': 'academy', 'chapter': 'academy', 'member': 'mrcp', 'ak': rid})
        else:
            base.update({'chapter': sub, 'ch': sub, 'sec': 'ug', 'step': '1', 'tag': sub, 'grp': 'Hematology Academy original',
                         'status': 'new', 'ak': 'aq' + rid})
        if it.get('bp'): base['bp'] = it['bp']
        out.append(base)
    return out

def emit():
    rows = rows_all()
    ids = [r['id'] for r in rows]; assert len(ids) == len(set(ids)), 'duplicate ids'
    data = {'v': 1, 'note': 'Hematology Academy additions, open until the target is reached; then sealed.',
            'mrcp': [r for r in rows if r.get('member') == 'mrcp'], 's1': [r for r in rows if r.get('sec') == 'ug']}
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    tpl = open(D + '/apply.js', encoding='utf-8').read()
    js = tpl.replace('/*DATA*/null', body)
    name = 'bank-add-%s.js' % hashlib.sha256(js.encode()).hexdigest()[:16]
    open(name, 'w', encoding='utf-8').write(js)
    lt = open(D + '/loader.js', encoding='utf-8').read().replace('__BANK_ADD_SRC__', './' + name)
    lname = 'bank-add-loader-%s.js' % hashlib.sha256(lt.encode()).hexdigest()[:16]
    open(lname, 'w', encoding='utf-8').write(lt)
    html = open('index.html', encoding='utf-8').read()
    # loader tag: replace an existing one or add after the videos add-on
    if re.search(r'bank-add-loader-[0-9a-f]{16}\.js', html):
        html = re.sub(r'bank-add-loader-[0-9a-f]{16}\.js', lname, html)
    else:
        m = re.search(r'<script defer src="\./videos-[0-9a-f]{16}\.js"></script>', html)
        assert m, 'videos tag not found'
        html = html[:m.end()] + '\n<script defer src="./%s"></script>' % lname + html[m.end():]
    fm = re.search(r'var files = \[([^\]]*)\];', html); assert fm
    arr = json.loads('[' + fm.group(1) + ']')
    arr = [f for f in arr if not re.match(r'\./bank-add-[0-9a-f]{16}\.js$', f)] + ['./' + name]
    html = html[:fm.start(1)] + ', '.join(json.dumps(f) for f in arr) + html[fm.end(1):]
    open('index.html', 'w', encoding='utf-8').write(html)
    print(name, lname, 'mrcp', len(data['mrcp']), 's1', len(data['s1']))

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'add':
        label = sys.argv[2]; items = []
        for f in sys.argv[3:]:
            items += json.load(open(f))
        path = D + '/rows/%s.json' % label
        if os.path.exists(path): sys.exit('refused: batch exists ' + path)
        rows = convert(label, items)
        json.dump(rows, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(path, len(rows))
    elif cmd == 'emit':
        emit()

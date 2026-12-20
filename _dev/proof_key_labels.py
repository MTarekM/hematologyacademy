#!/usr/bin/env python3
"""Proof for the answer-key label strip, run against the tree files or the served bytes.

usage: proof_key_labels.py --local | --served
"""
import base64, gzip, hashlib, json, os, re, sys, urllib.request

WT = '/tmp/hpush'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
BASE = 'https://mtarekm.github.io/hematologyacademy/'
LEAD = re.compile(r'^(?:Holds|Fails)\b')
SOFT = re.compile(r'^(?:Correct|Wrong|True|False)\b')


def get(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    return urllib.request.urlopen(req, timeout=180).read()


def step1_items(text):
    start = text.index('[', text.index('window.__UGDATA='))
    d = 0; ins = False; esc = False; end = None
    for k in range(start, len(text)):
        c = text[k]
        if ins:
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == '"': ins = False
        else:
            if c == '"': ins = True
            elif c == '[': d += 1
            elif c == ']':
                d -= 1
                if d == 0:
                    end = k
                    break
    return json.loads(text[start:end + 1])


def part_items(raw_ct, iv, key):
    return json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(iv), raw_ct, None)))


def report_step1(text, label):
    items = step1_items(text)
    notes = [n for x in items for n in (x.get('option_notes') or [])]
    has_dis = sum(1 for x in items if 'distractors' in x)
    five = sum(1 for x in items if isinstance(x.get('option_notes'), list) and len(x['option_notes']) == 5)
    empty = sum(1 for n in notes if not str(n).strip())
    lead = [n for n in notes if LEAD.match(str(n).strip())]
    soft = [n for n in notes if SOFT.match(str(n).strip())]
    holds = len(re.findall(r'Holds:', text))
    fails = len(re.findall(r'Fails because', text))
    print('%s  items %d  with distractors %d  notes %d (5-note items %d)  empty %d  verdict-led %d  prose True/False-led %d'
          % (label, len(items), has_dis, len(notes), five, empty, len(lead), len(soft)))
    print('   literal "Holds:" %d   "Fails because" %d   sha256 %s'
          % (holds, fails, hashlib.sha256(text.encode()).hexdigest()[:16]))
    return dict(items=len(items), dis=has_dis, notes=len(notes), five=five, empty=empty,
                lead=len(lead), holds=holds, fails=fails)


def report_part(rows, label):
    notes = [n for x in rows for n in (x.get('option_notes') or [])]
    panel = sum(1 for x in rows if str(x.get('distractors') or '').strip())
    with_notes = sum(1 for x in rows if x.get('option_notes'))
    five = sum(1 for x in rows if isinstance(x.get('option_notes'), list) and len(x['option_notes']) == 5)
    lead = [n for n in notes if LEAD.match(str(n).strip())]
    wordy = [x['id'] for x in rows if 'Holds:' in str(x.get('distractors') or '') or re.search(r':\s*Fails\b', str(x.get('distractors') or ''))]
    shortest = min((len(str(x.get('distractors') or '')) for x in rows), default=0)
    print('%s  rows %d  panel populated %d  notes-bearing %d (5-note %d)  notes %d  verdict-led %d  rows with a verdict word in distractors %d'
          % (label, len(rows), panel, with_notes, five, len(notes), len(lead), len(wordy)))
    print('   shortest distractors text %d chars' % shortest)
    return dict(rows=len(rows), panel=panel, notes=len(notes), lead=len(lead), wordy=len(wordy))


def main():
    global AESGCM
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    mode = sys.argv[1] if len(sys.argv) > 1 else '--local'
    key = base64.b64decode(open(KEY).read().strip())
    if mode == '--local':
        name = re.search(r'(step1-[0-9a-f]{8}\.js)', open(os.path.join(WT, 'index.html'), encoding='utf-8').read()).group(1)
        text = open(os.path.join(WT, name), encoding='utf-8').read()
        meta = json.loads(open(os.path.join(WT, 'meta.json'), 'rb').read())
        row = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
        ct = open(os.path.join(WT, row['n']), 'rb').read()
        print('== TREE')
        s = report_step1(text, '%s (tree)' % name)
        p = report_part(part_items(ct, row['iv'], key), '%s (tree)' % row['n'])
    else:
        html = get(BASE).decode()
        name = re.search(r'(step1-[0-9a-f]{8}\.js)', html).group(1)
        text = get(BASE + name).decode('utf-8', 'replace')
        meta = json.loads(get(BASE + 'meta.json'))
        row = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
        ct = get(BASE + row['n'])
        print('== SERVED  index.html names %s ; meta c:ug %s' % (name, row['n']))
        s = report_step1(text, '%s (served, %d bytes)' % (name, len(text.encode())))
        p = report_part(part_items(ct, row['iv'], key), '%s (served, %d bytes)' % (row['n'], len(ct)))
    bad = []
    if s['dis'] != 0: bad.append('step1 still carries distractors on %d items' % s['dis'])
    if s['empty']: bad.append('step1 has %d empty notes' % s['empty'])
    if s['lead']: bad.append('step1 has %d verdict-led notes' % s['lead'])
    if s['holds'] or s['fails']: bad.append('step1 bytes still hold the label text')
    if p['lead']: bad.append('part has %d verdict-led notes' % p['lead'])
    if p['wordy']: bad.append('part has %d rows with a verdict word in distractors' % p['wordy'])
    if p['panel'] < 4388: bad.append('panel emptied on %d rows' % (4388 - p['panel']))
    print('PROOF %s' % ('PASS' if not bad else 'FAIL: ' + '; '.join(bad)))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())

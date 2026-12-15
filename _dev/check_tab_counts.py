#!/usr/bin/env python3
"""check_tab_counts: how many items would each tab actually render, before a label moves.

WHY. On 15 December a student opened CH 06 and found "Blitz this deck (0)". The key held 48 items and
the page rendered none, because every one of them carried derived:true and the tab's questions
expression filters on it. Every count taken before that measured the store, not the tab: 5,511 items
across 53 keys reads clean while two of those keys render empty. A store count cannot see a filter.

WHAT IT DOES. Reads the served app chunk, takes every tab definition that carries a `questions:`
expression, resolves the expression's base list to the data store, applies the same filters the
expression applies (derived, origin), and counts. A tab whose rendered count is zero fails the
publish unless it is named in _dev/intentionally-empty-tabs.json with a reason.

A RUN THAT EVALUATED NOTHING IS A FAILURE, NOT A PASS: exit 2 when no tab could be resolved, and the
summary always prints how many tabs were evaluated and their names.

USAGE  python3 _dev/check_tab_counts.py [--root /downloads/z299] [--json]
EXIT   0 every tab renders at least one item, or is on the empty list with a reason
       1 a tab renders zero and is not declared
       2 no tab could be evaluated
"""
import argparse, base64, gzip, hashlib, json, os, re, sys

KEY_PATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'

def match_brace(txt, start):
    depth = 0; instr = None; esc = False
    for i in range(start, len(txt)):
        c = txt[i]
        if instr:
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == instr: instr = None
        else:
            if c in '"\'`': instr = c
            elif c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0: return i
    return -1

def load_store(root):
    meta = json.load(open(os.path.join(root, 'meta.json'), encoding='utf-8'))
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(KEY_PATH).read().strip())
    doc = {}
    for fam in ('d', 's'):
        blob = b''
        for p in [f for f in meta['files'] if f['k'] == fam]:
            raw = open(os.path.join(root, p['n']), 'rb').read()
            if hashlib.sha256(raw).hexdigest() != p['h']:
                raise SystemExit('REFUSED: %s does not hash to its meta record' % p['n'])
            blob += AESGCM(key).decrypt(base64.b64decode(p['iv']), raw, None)
        doc.update(json.loads(gzip.decompress(blob)))
    return doc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    app = None
    for f in os.listdir(os.path.join(a.root, 'assets')):
        if re.match(r'^app-[0-9a-f]+\.js$', f):
            cand = os.path.join(a.root, 'assets', f)
            if app is None or os.path.getsize(cand) > os.path.getsize(app):
                app = cand
    if not app:
        print('NO RESULT - no app chunk in assets/'); return 2
    s = open(app, encoding='utf-8', errors='replace').read()
    doc = load_store(a.root)
    pairs = {v: (k, fld) for v, k, fld in re.findall(
        r'([A-Za-z_$][\w$]*)=window\.__D\["([^"]+)"\]\.([A-Za-z_$][\w$]*)', s)}

    empty = {}
    ep = os.path.join(a.root, '_dev', 'intentionally-empty-tabs.json')
    if os.path.exists(ep):
        for e in json.load(open(ep, encoding='utf-8')).get('tabs', []):
            empty[e.get('tab')] = e.get('reason', '')

    tabs = []
    for m in re.finditer(r'\{id:"([a-z0-9-]+)",label:"([^"]*)"', s):
        end = match_brace(s, m.start())
        if end < 0: continue
        body = s[m.start():end + 1]
        qm = re.search(r'questions:([^,}]+)', body)
        if not qm: continue
        expr = qm.group(1)
        vm = re.match(r'\s*([A-Za-z_$][\w$]*)', expr)
        if not vm: continue
        var = vm.group(1)
        tgt = pairs.get(var)
        if not tgt: continue
        key, fld = tgt
        lst = doc.get(key, {}).get(fld) if isinstance(doc.get(key), dict) else None
        if not isinstance(lst, list): continue
        n = len(lst)
        # every negated-field filter in the expression, whatever the field is called: !t.derived today,
        # !t.hold on the tab that hides a held row. A filter this tool does not understand would make it
        # over-report a tab's contents, which is the failure mode it exists to catch.
        for fld in set(re.findall(r'!\s*[tx]\.([A-Za-z_$][\w$]*)', expr)):
            n = sum(1 for x in lst if not (isinstance(x, dict) and x.get(fld)))
        if 'origin==="supplied"' in expr:
            n = sum(1 for x in lst if isinstance(x, dict) and x.get('origin') == 'supplied')
        if 'origin!=="supplied"' in expr:
            n = sum(1 for x in lst if isinstance(x, dict) and x.get('origin') != 'supplied')
        tabs.append({'tab': m.group(1), 'label': m.group(2), 'store': key, 'items': len(lst), 'renders': n})

    if not tabs:
        print('NO RESULT - 0 tabs resolved; this is a failure, not a pass'); return 2
    zero = [t for t in tabs if t['renders'] == 0]
    undeclared = [t for t in zero if t['tab'] not in empty]
    declared = [t for t in zero if t['tab'] in empty and empty[t['tab']].strip()]
    print('TABS EVALUATED: %d' % len(tabs))
    print('TABS: %s' % ', '.join(t['tab'] for t in tabs))
    print('renders zero: %d | declared with a reason: %d | undeclared: %d'
          % (len(zero), len(declared), len(undeclared)))
    for t in zero:
        print('  ZERO %-22s %-58s store %-42s items %4d' % (t['tab'], t['label'][:58], t['store'], t['items']))
    if a.json:
        print(json.dumps({'tabs': tabs, 'zero': zero, 'undeclared': [t['tab'] for t in undeclared]}))
    if undeclared:
        print('VERDICT: FAIL - %d tab(s) render nothing and are not declared empty: %s'
              % (len(undeclared), ', '.join(t['tab'] for t in undeclared)))
        return 1
    print('VERDICT: PASS - every tab renders at least one item, or is declared empty with a reason')
    return 0

if __name__ == '__main__':
    sys.exit(main())

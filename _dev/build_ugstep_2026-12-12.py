#!/usr/bin/env python3
"""Mint the Step 1 step gate and the MRCP breadcrumb: one app chunk, one entry, one build.

Four byte splices, each replacing exactly the served bytes it names, and nothing else:
 1 the __UGDATA push in the build function now carries the item's step, with the two Step 1
   spellings normalised ("step1" and the bare integer 1 become "1")
 2 the Step 1 tree keeps an item only when its step is "1" or absent - a row with step "3" is a
   Step 3 item and no longer appears in the Step 1 chapter tree
 3 the breadcrumb for MRCP names the section instead of repeating the word twice
 4 the SOURCE block is not rendered for MRCP, where it held one chip holding the word MRCP

Undoing the four splices returns the served chunk byte for byte.

usage: build_ugstep_2026-12-12.py [--write]
"""
import datetime, hashlib, json, os, re, sys

ROOT = '/downloads/z299'
SERVED_APP = 'app-92b63f72.js'
SERVED_ENTRY = 'index-7f27ff9e.js'
OLD_BUILD = 'z316'
NEW_BUILD = 'z317'
WRITE = '--write' in sys.argv

R = [
    ('step carried into the built row',
     'faK:o.faK,sec:"ug",grp:o.grp,ch:o.ch,morph:!1,extra:',
     'faK:o.faK,sec:"ug",step:o.step===1?"1":o.step==="step1"?"1":o.step,grp:o.grp,ch:o.ch,morph:!1,extra:'),
    ('Step 1 tree keeps only Step 1 steps',
     '.filter(b=>b.sec==="ug")}catch{return[]}',
     '.filter(b=>b.sec==="ug"&&(b.step==="1"||b.step==null))}catch{return[]}'),
    ('MRCP breadcrumb names the section',
     'X.section==="mrcp"?ga("MRCP"):ga("Clinical hematology")} › ${ga(X.label)}',
     'X.section==="mrcp"?ga("MRCP question bank"):ga("Clinical hematology")}${X.section==="mrcp"?"":" \\u203a "+ga(X.label)}'),
    ('no SOURCE block for MRCP',
     ']}),(0,e.jsxs)("div",{className:"hubnav-block",children:[(0,e.jsx)("span",{className:"hubnav-level",children:(0,e.jsx)(le,{v:"Source"})})',
     ']}),X.section==="mrcp"?null:(0,e.jsxs)("div",{className:"hubnav-block",children:[(0,e.jsx)("span",{className:"hubnav-level",children:(0,e.jsx)(le,{v:"Source"})})'),
]


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    A0 = open(os.path.join(ROOT, 'assets', SERVED_APP), encoding='utf-8').read()
    A = A0
    for label, old, new in R:
        n = A.count(old)
        print('splice  %-34s %d occurrence(s), %d -> %d bytes' % (label, n, len(old), len(new)))
        if n != 1:
            raise SystemExit('STOP: %s matched %d times, not once' % (label, n))
        A = A.replace(old, new)
    back = A
    for label, old, new in reversed(R):
        back = back.replace(new, old)
    print('containment  undo the four splices -> served chunk identical: %s' % (back == A0))
    if back != A0:
        raise SystemExit('STOP: the splice is not contained')

    # the numbers the report has to carry, computed from the served chunk
    t = open(os.path.join(ROOT, 'step1-443d127a.js'), encoding='utf-8').read()
    items = json.loads(t[t.index('['):t.rindex(']')+1])
    spell = {}
    for x in items:
        k = repr(x.get('step')) if not isinstance(x.get('step'), str) else '"%s"' % x['step']
        spell[k] = spell.get(k, 0) + 1
    print('\nstep spellings in the served Step 1 chunk (%d items): %s' % (len(items), ', '.join('%s %d' % kv for kv in sorted(spell.items(), key=lambda kv: -kv[1]))))
    keep = [x for x in items if x.get('step') in ('1', 1, 'step1') or x.get('step') is None]
    drop = [x for x in items if x not in keep]
    other = [x for x in keep if not x.get('faS') or x.get('faS') == 9]
    print('Step 1 tree keeps %d, drops %d (by step value: %s)' % (len(keep), len(drop), ', '.join('%r %d' % (v, sum(1 for x in drop if x.get('step') == v)) for v in sorted({x.get('step') for x in drop}, key=str))))
    print('Other bucket after the gate: %d of %d kept (was %d of %d)' % (len(other), len(keep), sum(1 for x in items if not x.get('faS') or x.get('faS') == 9), len(items)))
    print('Step 1 items with step absent (kept, named rather than dropped): %d' % sum(1 for x in keep if x.get('step') is None))

    E = open(os.path.join(ROOT, 'assets', SERVED_ENTRY), encoding='utf-8').read()
    if A.count('./' + SERVED_ENTRY) != 1:
        raise SystemExit('STOP: patched app does not import the served entry exactly once')
    if E.count('./' + SERVED_APP) != 2:
        raise SystemExit('STOP: served entry imports the app %d times' % E.count('./' + SERVED_APP))
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')
    entry_name = 'index-%s.js' % md5((E.replace('./' + SERVED_APP, './APPNAME') + stamp).encode())[:8]
    A2 = A.replace('./' + SERVED_ENTRY, './' + entry_name)
    app_name = 'app-%s.js' % md5(A2.encode())[:8]
    E2 = E.replace('./' + SERVED_APP, './' + app_name)
    if A2.count('./' + entry_name) != 1 or SERVED_ENTRY in A2:
        raise SystemExit('STOP: app chunk import rewrite failed')
    if E2.count('./' + app_name) != 2 or SERVED_APP in E2:
        raise SystemExit('STOP: entry chunk import rewrite failed')
    print('\npair    %s (%d B) <- imports -> %s (%d B)' % (app_name, len(A2), entry_name, len(E2)))

    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    idx2 = idx.replace('content="./assets/%s"' % SERVED_ENTRY, 'content="./assets/%s"' % entry_name)
    idx2 = idx2.replace('content="%s"' % OLD_BUILD, 'content="%s"' % NEW_BUILD)
    if idx2.count(entry_name) != 1 or SERVED_ENTRY in idx2 or OLD_BUILD in idx2:
        raise SystemExit('STOP: index.html rewrite failed')
    h = lambda t: re.search(r'<script>(window\.__errs=\[\];.*?)</script>', t, re.S).group(0)
    if h(idx) != h(idx2):
        raise SystemExit('STOP: the startup handler changed')
    print('index   ha-entry -> %s, ha-build -> %s, handler byte-identical' % (entry_name, NEW_BUILD))

    at = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    ver2 = {'build': NEW_BUILD, 'entry': 'assets/' + entry_name, 'at': at}
    bld2 = {'build': NEW_BUILD, 'at': at, 'entry': 'assets/' + entry_name}
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % OLD_BUILD, "const BUILD = '%s';" % NEW_BUILD)
    if "const BUILD = '%s';" % NEW_BUILD not in sw2:
        raise SystemExit('STOP: sw.js BUILD not rewritten')

    if not WRITE:
        open('/tmp/f0/app_new2.js', 'w', encoding='utf-8').write(A2)
        print('DRY RUN  patched app at /tmp/f0/app_new2.js for node --check')
        return
    open(os.path.join(ROOT, 'assets', app_name), 'w', encoding='utf-8').write(A2)
    open(os.path.join(ROOT, 'assets', entry_name), 'w', encoding='utf-8').write(E2)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
    json.dump(ver2, open(os.path.join(ROOT, 'version.json'), 'w'), separators=(',', ':'))
    json.dump(bld2, open(os.path.join(ROOT, 'build.json'), 'w'), separators=(',', ':'))
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    print('written assets/%s, assets/%s, index.html, version.json, build.json, sw.js' % (app_name, entry_name))


if __name__ == '__main__':
    main()

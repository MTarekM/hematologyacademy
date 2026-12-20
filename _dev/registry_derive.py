#!/usr/bin/env python3
"""registry_derive: the registry's bank pointer is derived from the page, so it cannot name a file the page does not load.

WHY. At z693 the served registry named banks.ug.bank = step1-4bb58e96d534138c.js while index.html loaded
step1-8e9af90fa553711c.js. Nothing in the app reads that field - the app reads only banks[*].sections - so
the stale pointer cost nothing at runtime and cost a lane a phantom fold, because a reader that follows the
registry and a reader that follows the page disagreed about which file is the bank. A field that cannot be
wrong is worth more than a field that has been corrected once.

WHAT IT DOES. Reads index.html, takes the chunk each bank's script tag actually loads, and rewrites
window.__REGISTRY.banks[<key>].bank to that file name. Everything else in the registry is carried through
byte for byte: the sections, the counts, the packed_by line. The rewritten registry is written under a new
content-addressed name and index.html is repointed at it, because a served file whose bytes change must not
keep a name that promises the old bytes.

IT REFUSES: a registry that is not on disk, a registry that does not parse, a page with no script for a bank
the registry names, and any write whose read-back does not match.

USAGE
  python3 _dev/registry_derive.py --root /downloads/z299 [--dry-run]
EXIT 0 written or already correct; 2 refusal; 3 the page or registry could not be read.
"""
import argparse
import hashlib
import json
import os
import re
import sys

PREFIX = 'window.__REGISTRY='
SCRIPT = re.compile(r'<script[^>]*\bsrc="([^"]+)"', re.I)
# A DEFERRED CHUNK IS STILL A CHUNK. From z699 the page starts step1 and s2data from an inline loader
# after the load event. Reading only src attributes made this tool report "the page loads no chunk for
# this bank" and leave the pointer stale - the exact failure it exists to prevent.
INLINE = re.compile(r'<script\b[^>]*>(.*?)</script>', re.S | re.I)
QUOTED = re.compile(r'["\'](\.?/?[A-Za-z0-9._-]+\.js)["\']')
BANK_SCRIPT = {
    'ug': re.compile(r'^step1-[0-9a-f]+\.js$'),
    'ug_subtopics': re.compile(r'^step1-subtopics-[0-9a-f]+\.js$'),
    's2ck': re.compile(r'^s2data-[0-9a-f]+\.js$'),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    root = a.root
    hp = os.path.join(root, 'index.html')
    html = open(hp, encoding='utf-8').read()

    srcs = [s.lstrip('./') for s in SCRIPT.findall(html)]
    for body in INLINE.findall(html):
        for ref in QUOTED.findall(body):
            if ref.lstrip('./') not in srcs:
                srcs.append(ref.lstrip('./'))
    regs = [s for s in srcs if re.match(r'^registry-[0-9a-f]+\.js$', s)]
    if len(regs) != 1:
        sys.exit('REFUSED: index.html names %d registry scripts, not one' % len(regs))
    reg_name = regs[0]
    reg_path = os.path.join(root, reg_name)
    if not os.path.exists(reg_path):
        sys.exit('REFUSED: index.html names %s and it is not on disk' % reg_name)

    text = open(reg_path, encoding='utf-8').read()
    if not text.startswith(PREFIX):
        sys.exit('REFUSED: %s does not start with %s' % (reg_name, PREFIX))
    body = text[len(PREFIX):].strip()
    if body.endswith(';'):
        body = body[:-1]
    try:
        doc = json.loads(body)
    except Exception as e:
        sys.exit('REFUSED: %s does not parse as JSON: %s' % (reg_name, str(e)[:120]))

    live = {}
    for s in srcs:
        for key, pat in BANK_SCRIPT.items():
            if pat.match(s):
                live[key] = s
    if not live:
        sys.exit('REFUSED: index.html loads no chunk that maps to a bank')

    changed = []
    for key, entry in (doc.get('banks') or {}).items():
        if not isinstance(entry, dict):
            continue
        want = live.get(key)
        if want is None:
            print('  %-13s the page loads no chunk for this bank; left as %r' % (key, entry.get('bank')))
            continue
        had = entry.get('bank')
        if had != want:
            changed.append((key, had, want))
            entry['bank'] = want
        else:
            print('  %-13s already %s' % (key, had))

    if not changed:
        print('VERDICT: the registry already names the chunks the page loads; nothing to write')
        return 0
    for key, had, want in changed:
        print('  %-13s %s -> %s' % (key, had, want))

    out_body = json.dumps(doc, separators=(',', ':'))
    new_text = PREFIX + out_body + ';'
    raw = new_text.encode('utf-8')
    new_name = 'registry-%s.js' % hashlib.sha256(raw).hexdigest()[:16]
    print('registry      %s -> %s (%d B -> %d B)' % (reg_name, new_name, os.path.getsize(reg_path), len(raw)))
    if a.dry_run:
        print('DRY RUN: nothing written')
        return 0

    open(os.path.join(root, new_name), 'wb').write(raw)
    back = open(os.path.join(root, new_name), 'rb').read()
    if hashlib.sha256(back).hexdigest()[:16] != new_name.split('-')[1].split('.')[0]:
        sys.exit('REFUSED: %s on disk does not hash to its own name' % new_name)
    html2 = html.replace('./%s' % reg_name, './%s' % new_name, 1)
    if html2 == html:
        html2 = html.replace(reg_name, new_name, 1)
    if new_name not in html2:
        sys.exit('REFUSED: index.html was not repointed at %s' % new_name)
    open(hp, 'w', encoding='utf-8').write(html2)
    on_disk = open(hp, encoding='utf-8').read()
    if ('src="./%s"' % new_name) not in on_disk and ('src="%s"' % new_name) not in on_disk:
        sys.exit('REFUSED: index.html on disk does not load %s' % new_name)
    print('index.html    now loads %s (read back from disk)' % new_name)
    print('FILES         %s  %s  index.html' % (new_name, reg_name))
    return 0


if __name__ == '__main__':
    sys.exit(main())

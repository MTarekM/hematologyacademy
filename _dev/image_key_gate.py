#!/usr/bin/env python3
"""Gate a morphology module against the image-key controls.

usage:
  image_key_gate.py <module.js> [--quiet]     exit 1 if a controlled identifiers_present key is present

WHY THIS EXISTS: one frame in the morphology consolidated (ash:63773:799914) is a radiology workstation
capture carrying a patient name and two identification numbers in rendered machine text. It must never
reach a served module. The checker the image bank lane wrote reads a keys list or a JSON file; a served
module is JavaScript, so this wrapper extracts every image key the module can hold and hands the list to
that same checker, rather than re-implementing its judgement.

What it extracts, because these are the ways a key reaches a card:
  - haMorphReports table keys, which are the card keys (bca:<plate>:<n>, bly:<plate>:<n>, bmy:..., deck names)
  - the pool rk prefixes (ash:<id>:<qn> and friends), literal or inside a template string
  - any bare ash:<digits>:<digits>, bca:, bly:, bmy: or morph/ token anywhere in the module
The checker decides. This file only makes sure nothing is missed on the way to it.
"""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, 'check-image-controls.py')
CONTROL = os.path.join(HERE, 'image-key-controls.json')
KEY = re.compile(r'(?:ash:\d+:\d+|bca:[^"\'`\s,}]+|bly:[^"\'`\s,}]+|bmy:[^"\'`\s,}]+|morph/[^"\'`\s,}]+)')


def module_keys(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    keys = set()
    m = re.search(r'var haMorphReports=(\{)', text)
    if m:
        start = m.start(1)
        depth = 0
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    try:
                        keys.update(json.loads(text[start:i + 1]).keys())
                    except Exception:
                        keys.update(KEY.findall(text[start:i + 1]))
                    break
    keys.update(KEY.findall(text))
    # template forms such as ash:${o.id}:${o.qn} cannot be matched literally; record the prefix so a
    # module that builds keys at runtime is visible rather than silently unchecked
    for prefix in re.findall(r'`(ash|bca|bly|bmy):\$\{', text):
        keys.add('%s:<built-at-runtime>' % prefix)
    return sorted(keys)


def main(argv):
    if len(argv) < 2:
        print('usage: image_key_gate.py <module.js> [--quiet]', file=sys.stderr)
        return 2
    path = argv[1]
    quiet = '--quiet' in argv
    if not os.path.exists(CHECKER):
        print('REFUSED: checker missing at %s' % CHECKER, file=sys.stderr)
        return 1
    if not os.path.exists(CONTROL):
        print('REFUSED: control file missing at %s' % CONTROL, file=sys.stderr)
        return 1
    keys = module_keys(path)
    controlled = json.load(open(CONTROL))['keys']
    literal_hits = [k for k in keys if k in controlled]
    fd, tmp = tempfile.mkstemp(suffix='.txt')
    with os.fdopen(fd, 'w') as fh:
        fh.write('\n'.join(keys) + '\n')
    try:
        r = subprocess.run([sys.executable, CHECKER, tmp], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    if not quiet:
        print('module %s: %d image keys, %d of them controlled' % (path, len(keys), len(literal_hits)))
        if r.stdout.strip():
            print(r.stdout.strip())
    if r.returncode != 0:
        print('REFUSED: %s carries a controlled key that must not be served' % path, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

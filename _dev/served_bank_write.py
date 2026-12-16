#!/usr/bin/env python3
"""Write served-bank.json with BOTH served bank names, derived from the page and measured on disk.

Why this exists: served-bank.json used to carry the Step 1 chunk's name only. A lane reading it could tell
whether Step 1 had moved and could not tell whether Step 2 CK had, so "unchanged" got reported about a bank
that had in fact moved. One bank named is an instrument that covers half the estate.

The rule this tool enforces: a name in served-bank.json is read from the page that loads it, never carried
forward from the last write and never copied from a summary. The sources, in the order they are checked:

  1. index.html's inline defer-loader:  var files = ["./step1-<hash>.js", "./s2data-<hash>.js"];
     This is the page naming the two chunks it loads, so it is the authority for both names.
  2. build-manifest.json's `plaintext` block, when present: it must name the same s2data chunk with the same
     sha256 and byte count, or this tool refuses. Two instruments that disagree are a stop, not a vote.
  3. the files on disk: byte count and sha256 measured, rows counted by parsing the chunk itself. A declared
     row count is never copied into the file; when build-manifest declares a different count it is recorded
     beside the counted one and the disagreement is printed.

Everything this writes is measured in the run that writes it, so the file can only describe the chunks the
commit it travels with actually carries.
"""
import hashlib
import json
import os
import re

STEP1_RX = re.compile(r'step1-[0-9a-f]{16}\.js')
S2CK_RX = re.compile(r's2data-[0-9a-f]{8,16}\.js')
FILES_RX = re.compile(r'var\s+files\s*=\s*\[([^\]]*)\]')


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _count_rows(path):
    """Count rows by parsing the chunk's own assignment payload. None when it is not a JSON array."""
    text = open(path, encoding='utf-8').read()
    start = text.find('[')
    if start < 0:
        return None
    body = text[start:].rstrip()
    while body.endswith(';'):
        body = body[:-1].rstrip()
    try:
        rows = json.loads(body)
    except Exception:
        return None
    return len(rows) if isinstance(rows, list) else None


def read_page_banks(root):
    """Return {'ug': name, 's2ck': name} as index.html's defer-loader names them. Refuse on anything else."""
    html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    m = FILES_RX.search(html)
    if not m:
        raise SystemExit('STOP: index.html no longer carries `var files = [...]`; the page names the banks '
                         'and served-bank.json must not guess them')
    named = re.findall(r'["\']\.?/?([^"\']+\.js)["\']', m.group(1))
    ug = [x for x in named if STEP1_RX.fullmatch(x)]
    s2 = [x for x in named if S2CK_RX.fullmatch(x)]
    if len(ug) != 1 or len(s2) != 1:
        raise SystemExit('STOP: the page loader names %d step1 chunk(s) %s and %d s2data chunk(s) %s; '
                         'served-bank.json needs exactly one of each'
                         % (len(ug), ug, len(s2), s2))
    return {'ug': ug[0], 's2ck': s2[0]}


def read_manifest(root, name):
    """The build-manifest `plaintext` block for this chunk name, or None when the file does not cover it."""
    path = os.path.join(root, 'build-manifest.json')
    if not os.path.exists(path):
        return None
    try:
        man = json.load(open(path, encoding='utf-8'))
    except Exception:
        return None
    pt = man.get('plaintext') if isinstance(man, dict) else None
    if not isinstance(pt, dict):
        return None
    return pt if pt.get('name') == name else None


def _measure(root, name, declared=None, label=''):
    path = os.path.join(root, name)
    if not os.path.exists(path):
        raise SystemExit('STOP: %s names %s but that file is not in the tree' % (label, name))
    size = os.path.getsize(path)
    sha = _sha256(path)
    if declared:
        if declared.get('sha256') and declared['sha256'] != sha:
            raise SystemExit('STOP: build-manifest declares sha256 %s for %s and the file on disk is %s'
                             % (declared['sha256'][:16], name, sha[:16]))
        if isinstance(declared.get('bytes'), int) and declared['bytes'] != size:
            raise SystemExit('STOP: build-manifest declares %d B for %s and the file on disk is %d B'
                             % (declared['bytes'], name, size))
    rows = _count_rows(path)
    out = {'name': name, 'bytes': size, 'sha256': sha, 'rows': rows}
    declared_rows = declared.get('rows') if declared else None
    if isinstance(declared_rows, int) and rows is not None and declared_rows != rows:
        out['declared_rows'] = declared_rows
        print('  WARNING: %s holds %d rows and build-manifest declares %d; the counted value is written'
              % (name, rows, declared_rows))
    if rows is None:
        print('  WARNING: %s did not parse as a row array; rows left null rather than guessed' % name)
    return out


def write_served_bank(root, build, ug_name=None, ug_sha=None, ug_rows=None):
    """Measure both served banks and write served-bank.json for `build`.

    ug_name/ug_sha/ug_rows are what the calling fold believes it just wrote. When given they are checked
    against the page and the file on disk; the page is the authority, so a disagreement is a refusal.
    """
    page = read_page_banks(root)
    if ug_name and ug_name != page['ug']:
        raise SystemExit('STOP: this run says it wrote %s and the page names %s; served-bank.json will not '
                         'carry a name the page does not load' % (ug_name, page['ug']))

    ug = _measure(root, page['ug'], read_manifest(root, page['ug']), 'index.html')
    if ug_sha and ug_sha != ug['sha256']:
        raise SystemExit('STOP: this run computed sha256 %s for %s and the file on disk is %s'
                         % (ug_sha[:16], ug['name'], ug['sha256'][:16]))
    if ug_rows is not None and ug['rows'] is not None and ug_rows != ug['rows']:
        raise SystemExit('STOP: this run counted %d rows in %s and the file on disk holds %d'
                         % (ug_rows, ug['name'], ug['rows']))
    if ug_rows is not None and ug['rows'] is None:
        ug['rows'] = ug_rows

    s2 = _measure(root, page['s2ck'], read_manifest(root, page['s2ck']), 'index.html')

    sb = {
        'build': build,
        # legacy top-level fields, kept so existing readers keep working: these are Step 1's
        'bank': ug['name'],
        'sha256': ug['sha256'],
        'rows': ug['rows'],
        # both banks, which is the point of this file
        'banks': {'ug': ug, 's2ck': s2},
        'derived_from': 'index.html defer-loader `var files`; sha256, bytes and rows measured from the files '
                        'in this commit, not declared',
    }
    import datetime
    sb['written_at'] = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    path = os.path.join(root, 'served-bank.json')
    open(path, 'w', encoding='utf-8').write(json.dumps(sb, indent=2) + '\n')
    print('  served-bank.json build %s' % build)
    print('    ug   %s %s B %s rows %s' % (ug['name'], format(ug['bytes'], ','), ug['sha256'][:16], ug['rows']))
    print('    s2ck %s %s B %s rows %s' % (s2['name'], format(s2['bytes'], ','), s2['sha256'][:16], s2['rows']))
    return sb


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Print what served-bank.json would say, without writing it.')
    ap.add_argument('--root', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--build', default=None)
    a = ap.parse_args()
    page = read_page_banks(a.root)
    print('page names:', json.dumps(page))
    for k in ('ug', 's2ck'):
        print(k, json.dumps(_measure(a.root, page[k], read_manifest(a.root, page[k]), 'index.html')))
    cur = os.path.join(a.root, 'served-bank.json')
    if os.path.exists(cur):
        print('served-bank.json now:', json.dumps(json.load(open(cur, encoding='utf-8'))))

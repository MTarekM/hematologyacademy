#!/usr/bin/env python3
"""fold_payload_diff: run the toolchain lane's payload_diff against the SERVED bank inside a fold.

WHY THIS WRAPPER EXISTS. payload_diff.py computes the fields that actually differ between a payload
row and its served row and refuses when that set contains anything the payload did not declare
editable. A writer running it checks its own declaration. The fold running it checks the payload
against what is actually served, which is the version nobody can skip when they are in a hurry.

WHAT IT ADDS TO payload_diff, all of it shape handling rather than logic:
  - the payload may be a bare list, or a dict carrying the rows under items / rows / entries;
  - op-style rows that keep their values in a sub-object (set-answer carries {"set": {"answer": 0}})
    are flattened with --set-key so the compared fields are the fields, not the wrapper;
  - metadata keys a payload uses to explain itself (op, section, basis, target, match ...) are
    dropped from the comparison and counted in the report, because they are not fields of the
    served item and would otherwise refuse every op-style payload on sight;
  - the served side is fetched from the ORIGIN at fold time, not read from a local copy, so the
    comparison cannot be against a base that has moved.

USAGE
  python3 fold_payload_diff.py --payload P.json --editable answer [--kind pack|chunk]
                               [--id-field id] [--set-key set] [--meta-keys op,section]
                               [--origin URL] [--tool /path/payload_diff.py]
EXIT
  the exit code payload_diff returns: 0 declared only, 1 undeclared change, 3 usage or shape fault.
"""
import argparse
import base64
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

KEY_PATH = os.environ.get('HAP_CONTENT_KEY',
                          '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password')
DEFAULT_META = 'op,row_id,key,surface,target,change_type,match,replacement,why,do_not,sources,risk,' \
               'length_chars,section,qn,basis,path_as_generated,note,parent_payload'


def fetch(origin, path):
    sep = '&' if '?' in path else '?'
    url = origin.rstrip('/') + '/' + path.lstrip('./') + sep + 'cb=%d' % __import__('time').time_ns()
    return urllib.request.urlopen(url, timeout=120).read()


def load_rows(path):
    """The payload's rows, whatever wrapper the writer used."""
    d = json.load(open(path, encoding='utf-8'))
    if isinstance(d, list):
        return d, 'bare list', None
    for k in ('items', 'rows', 'entries'):
        if isinstance(d.get(k), list):
            return d[k], k, None
    if isinstance(d.get('patches'), list):
        # PATCH DIALECT: every repair is one patch, and a patch is before/after pairs, not a row.
        # Two questions have to be answered here and the row diff cannot answer either:
        #   1. is the declared before still what is served? (if not, the base moved and the patch
        #      would write over something it never read)
        #   2. which fields will actually change? (the declared field list is the author's memory)
        return d['patches'], 'patches', d
    raise SystemExit('REFUSED: %s carries no row list under items, rows or entries, and no patches' % path)


def check_patches(patches, served_by_id, id_field):
    """Compare each patch's declared before against the served row, then build the rows the diff needs."""
    rows, bad, checked = [], [], 0
    for p in patches:
        rid = p.get('id')
        base = served_by_id.get(str(rid))
        if base is None:
            bad.append((rid, '<row absent from served>'))
            print('  %-18s NOT IN SERVED - cannot be patched, and that is a finding, not a pass' % str(rid))
            continue
        for fld in (p.get('fields') or []):
            checked += 1
            want = (p.get('before') or {}).get(fld)
            have = base.get(fld)
            if want != have:
                bad.append((rid, '%s before %r != served %r' % (fld, want, have)))
                print('  %-18s %-12s DECLARED BEFORE DIFFERS: declared %r | served %r' % (str(rid), fld, want, have))
        rows.append(dict({id_field: rid}, **(p.get('after') or {})))
    print('  before-values checked against the served row: %d | mismatched %d' % (checked, len(bad)))
    return rows, bad, checked


def served_rows(origin, kind, key_path, json_path=None):
    """The served bank's rows, read from the origin now.

    Three served shapes, because a payload only means anything against the structure it addresses:
      pack   an item list inside c:<name>
      chunk  an item list inside a served JS chunk (s2data, step1)
      store  the builder-written store document, assembled from every part of kind s, with the rows
             taken from the top-level sections whose name starts with --json-path
    """
    meta = json.loads(fetch(origin, 'meta.json'))
    if kind == 'store':
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key = base64.b64decode(open(key_path).read().strip())
        parts = [f for f in meta['files'] if f['k'] == 's']
        if not parts:
            raise SystemExit('REFUSED: no part of kind s is served, so there is no store to read')
        blob = b''
        for p in parts:
            raw = fetch(origin, p['n'])
            import hashlib
            if hashlib.sha256(raw).hexdigest() != p['h']:
                raise SystemExit('REFUSED: store part %s does not hash to its meta record' % p['n'])
            blob += AESGCM(key).decrypt(base64.b64decode(p['iv']), raw, None)
        doc = json.loads(gzip.decompress(blob))
        if not json_path:
            raise SystemExit('REFUSED: --kind store needs --json-path naming the section prefix')
        rows = []
        sections = [k for k in doc if k.startswith(json_path)]
        for k in sections:
            v = doc[k]
            if isinstance(v, dict):
                for lst in v.values():
                    if isinstance(lst, list):
                        rows.extend([r for r in lst if isinstance(r, dict)])
            elif isinstance(v, list):
                rows.extend([r for r in v if isinstance(r, dict)])
        return rows, 'store %d part(s), %d section(s) under %s, %d row(s)' % (len(parts), len(sections), json_path, len(rows))
    if kind == 'pack':
        part = [f for f in meta['files'] if f['k'] == 'c:ug-items']
        if not part:
            raise SystemExit('REFUSED: no c:ug-items part is served')
        part = part[0]
        raw = fetch(origin, part['n'])
        import hashlib
        if hashlib.sha256(raw).hexdigest() != part['h']:
            raise SystemExit('REFUSED: served pack %s does not hash to its meta record' % part['n'])
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key = base64.b64decode(open(key_path).read().strip())
        plain = AESGCM(key).decrypt(base64.b64decode(part['iv']), raw, None)
        if plain[:2] == b'\x1f\x8b':
            plain = gzip.decompress(plain)
        return json.loads(plain), 'pack c:ug-items %s' % part['n']
    html = fetch(origin, 'index.html').decode()
    m = re.search(r's2data-[a-f0-9]+\.js', html)
    if not m:
        raise SystemExit('REFUSED: served index.html names no s2data chunk')
    text = fetch(origin, m.group(0)).decode()
    return json.loads(text[len('window.__S2DATA='):]), 'chunk %s' % m.group(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', required=True)
    ap.add_argument('--editable', default='')
    ap.add_argument('--kind', default='pack', choices=['pack', 'chunk', 'store'])
    ap.add_argument('--json-path', default=None, help='for --kind store: the top-level section prefix, e.g. data/imgsbaAsh')
    ap.add_argument('--id-field', default='id')
    ap.add_argument('--set-key', default='set')
    ap.add_argument('--meta-keys', default=DEFAULT_META)
    ap.add_argument('--origin', default='https://mtarekm.github.io/hematologyacademy/')
    ap.add_argument('--tool', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'payload_diff.py'))
    ap.add_argument('--key-file', default=KEY_PATH)
    a = ap.parse_args()

    rows, where, doc = load_rows(a.payload)
    meta_keys = {k.strip() for k in a.meta_keys.split(',') if k.strip()}

    def normalise(rows):
        norm, dropped = [], {}
        for r in rows:
            if not isinstance(r, dict):
                raise SystemExit('REFUSED: a payload row is %s, not an object' % type(r).__name__)
            flat = {}
            for k, v in r.items():
                if k == a.set_key and isinstance(v, dict):
                    flat.update(v)
                elif k in meta_keys:
                    dropped[k] = dropped.get(k, 0) + 1
                else:
                    flat[k] = v
            norm.append(flat)
        return norm, dropped

    norm, dropped = normalise(rows)

    served, served_where = served_rows(a.origin, a.kind, a.key_file, a.json_path)
    patch_bad = []
    if where == 'patches':
        served_by_id = {str(r.get(a.id_field)): r for r in served if isinstance(r, dict)}
        print('  patch dialect: before/after pairs, checked against the served row before diffing')
        rows, patch_bad, checked = check_patches(rows, served_by_id, a.id_field)
        # The patch dicts are not rows. Normalise the rows the patches will actually write, now that
        # they exist - normalising the patches themselves is how the first run reported "fields" and
        # "evidence" as changed fields.
        norm, dropped = normalise(rows)
        if not a.editable:
            declared = sorted({f for p in doc['patches'] for f in (p.get('fields') or [])})
            a.editable = ','.join(declared)
            print('  declared editable taken from the patches\' own field lists: %s' % a.editable)
    if not isinstance(served, list):
        raise SystemExit('REFUSED: the served bank did not parse to a row list')
    tmp = tempfile.mkdtemp(prefix='folddiff-')
    pp, sp = os.path.join(tmp, 'payload.json'), os.path.join(tmp, 'served.json')
    json.dump(norm, open(pp, 'w'))
    json.dump(served, open(sp, 'w'))

    print('PAYLOAD DIFF')
    print('  payload   %s (%d row(s) under "%s")' % (a.payload, len(rows), where))
    print('  served    %s, %d row(s), fetched at fold time' % (served_where, len(served)))
    print('  metadata keys dropped before comparing: %s'
          % (', '.join('%s x%d' % (k, v) for k, v in sorted(dropped.items())) or 'none'))
    if a.set_key in {k for r in rows if isinstance(r, dict) for k in r}:
        print('  flattened "%s" into the compared row' % a.set_key)
    print()

    r = subprocess.run([sys.executable, a.tool, '--payload', pp, '--served', sp,
                        '--editable', a.editable, '--id-field', a.id_field],
                       capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    rc = r.returncode if not patch_bad else 1
    if patch_bad:
        print('\nREFUSED: %d patch(es) whose declared before is not what is served - the base moved under the payload' % len(patch_bad))
    print('\nPAYLOAD DIFF LINE: exit %d | %s' % (rc,
          'declared changes only' if rc == 0 else
          ('REFUSED - a declared before is not what is served' if patch_bad else
           'UNDECLARED CHANGE' if rc == 1 else 'shape or usage fault')))
    return rc


if __name__ == '__main__':
    sys.exit(main())

"""Pin check for the fold's manifest input.

The fold reads _dev/fold-inputs-pinned-<sha8>.json and never the live Drive copy, so a lane
writing fold-inputs.json cannot change what a running fold consumes. This verifies the pinned
bytes against _dev/fold-inputs.pin.json and, with --against, reports whether some other copy
(the live Drive download, or a producer's local copy) is the pinned one or has drifted.

Exit 0 = the copy IS the pinned head. Exit 1 = it is not, and the reason is printed.
"""
import hashlib, json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))

def load(path):
    with open(path, 'rb') as f:
        b = f.read()
    return b, json.loads(b)

def check(pin_path=os.path.join(HERE, 'fold-inputs.pin.json'), against=None):
    pin = json.load(open(pin_path))
    path = against or os.path.join(HERE, pin['pinned_file'])
    if not os.path.exists(path):
        return 1, 'REFUSED: %s does not exist. The fold has no input.' % path
    b, d = load(path)
    sha = hashlib.sha256(b).hexdigest()
    rows = len(d.get('files', []))
    items = sum(r.get('item_count', 0) for r in d.get('files', []))
    rev = d.get('revision')
    bad = []
    if sha != pin['sha256']:
        bad.append('sha256 %s != pinned %s' % (sha[:16], pin['sha256'][:16]))
    if len(b) != pin['byte_size']:
        bad.append('bytes %d != pinned %d' % (len(b), pin['byte_size']))
    if rev != pin['revision']:
        bad.append('revision %r != pinned %r' % (rev, pin['revision']))
    if rows != pin['rows']:
        bad.append('rows %d != pinned %d' % (rows, pin['rows']))
    if items != pin['items']:
        bad.append('items %d != pinned %d' % (items, pin['items']))
    if bad:
        return 1, 'REFUSED: %s is not the pinned head (revision %s). %s' % (os.path.basename(path), rev, '; '.join(bad))
    return 0, 'PIN OK: revision %s, %d rows, %d items, sha256 %s, %d bytes' % (rev, rows, items, sha, len(b))

def check_schema(pin_path=os.path.join(HERE, 'fold-inputs.pin.json'), schema=None):
    """The row-file schema is an instrument: prove the copy in hand is the one the manifest names."""
    pin = json.load(open(pin_path))
    want = pin.get('schema_sha256')
    if not want:
        return 1, 'REFUSED: the pin names no schema sha, so the schema cannot be checked.'
    path = schema or '/downloads/row-file-schema-v1.json'
    if not os.path.exists(path):
        return 1, 'REFUSED: %s does not exist, so the schema cannot be checked.' % path
    b = open(path, 'rb').read()
    got = hashlib.sha256(b).hexdigest()
    if got != want:
        return 1, 'REFUSED: %s is not the schema the manifest names (sha256 %s != %s, %d bytes). The copy is stale or altered.' % (os.path.basename(path), got[:16], want[:16], len(b))
    return 0, 'SCHEMA OK: %s, sha256 %s, %d bytes' % (os.path.basename(path), got, len(b))

if __name__ == '__main__':
    if '--schema' in sys.argv:
        path = sys.argv[sys.argv.index('--schema') + 1] if len(sys.argv) > sys.argv.index('--schema') + 1 else None
        rc, msg = check_schema(schema=path)
        print(msg)
        sys.exit(rc)
    against = None
    if '--against' in sys.argv:
        against = sys.argv[sys.argv.index('--against') + 1]
    rc, msg = check(against=against)
    print(msg)
    sys.exit(rc)

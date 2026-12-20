#!/usr/bin/env python3
"""Cards with no report, derived cold from a chunk's own bytes.

The app renders a report iff, in the answered block,

    let W = a.rk || null
    if (!W && a.id != null && a.qn != null) W = "ash:" + a.id + ":" + a.qn
    if (!W && a.plate && a.n) W = (bca|bly|bmy): + plate + ":" + n
    T = (W && Ro[W]) || (a.image ? Ro[a.image + "#" + a.n] || Ro[a.image] : null)

so "cards with no report" = cards in the morphology pools whose lookup key is absent from the
map object in the chunk. This reads the map, the ash index (Un) and the pool spread order (i6)
out of the chunk itself, and the rows out of the store parts that meta.json names.

Usage:
    python3 _dev/report_coverage_cold_2026-12-17.py [--chunk PATH_OR_URL] [--quiet]
"""
import base64, collections, gzip, json, os, re, subprocess, sys, tempfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
DEFAULT_CHUNK = ROOT + '/assets/app-d922b90b.js'


def load_chunk(src):
    if re.match(r'https?://', src):
        fd, tmp = tempfile.mkstemp(suffix='.js')
        os.close(fd)
        subprocess.run(['curl', '-sS', '-f', '-H', 'Cache-Control: no-cache', src, '-o', tmp], check=True)
        return open(tmp, encoding='utf-8', errors='replace').read(), tmp
    return open(src, encoding='utf-8', errors='replace').read(), None


def span_object(s, start):
    """start points at '{'. Return (end_index_exclusive) using a JS-aware brace scan."""
    depth = 0
    instr = None
    esc = False
    i = start
    while i < len(s):
        c = s[i]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == instr:
                instr = None
        else:
            if c in '"\'`':
                instr = c
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise ValueError('unterminated object at %d' % start)


def span_array(s, start):
    depth = 0
    instr = None
    esc = False
    i = start
    while i < len(s):
        c = s[i]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == instr:
                instr = None
        else:
            if c in '"\'`':
                instr = c
            elif c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise ValueError('unterminated array at %d' % start)


def find_map(s):
    """The report map is the large object literal holding quoted "ash:" keys."""
    i = s.find('"ash:')
    if i < 0:
        raise SystemExit('no quoted ash key in the chunk')
    # walk back to the '=' that assigns the literal
    j = s.rfind('=', 0, i)
    t0 = s.index('{', j)
    end = span_object(s, t0)
    return t0, end


def eval_js(js, name):
    """Evaluate a JS literal with node and return JSON."""
    fd, tmp = tempfile.mkstemp(suffix='.mjs')
    os.close(fd)
    with open(tmp, 'w', encoding='utf-8') as fh:
        fh.write('import fs from "fs";\n')
        fh.write('const lit = fs.readFileSync(%s, "utf8");\n' % json.dumps(tmp + '.lit'))
        fh.write('const v = new Function("return (" + lit + ")")();\n')
        fh.write('process.stdout.write(JSON.stringify(v));\n')
    with open(tmp + '.lit', 'w', encoding='utf-8') as fh:
        fh.write(js)
    out = subprocess.run(['node', tmp], capture_output=True, text=True)
    os.unlink(tmp)
    os.unlink(tmp + '.lit')
    if out.returncode != 0:
        raise SystemExit('node could not evaluate %s: %s' % (name, out.stderr[:400]))
    return json.loads(out.stdout)


def store():
    meta = json.load(open(ROOT + '/meta.json'))
    groups = collections.defaultdict(list)
    for x in meta['files']:
        groups[x['k']].append(x)
    fam = {}
    for k, ps in groups.items():
        try:
            buf = b''.join(AESGCM(KEY).decrypt(base64.b64decode(p['iv']), open(ROOT + '/' + p['n'], 'rb').read(), None) for p in ps)
            fam[k] = json.loads(gzip.decompress(buf))
        except Exception:
            pass
    return fam


def spread_packs(s):
    """Read the ash pool spread list (i6) in order and resolve each var to its __D pack."""
    i = s.index('[...window.__D["data/imgsbaAsh21"]')
    start = s.rfind('=', 0, i) + 1
    end = span_array(s, s.index('[', start))
    body = s[start:end]
    packs = []
    for mm in re.finditer(r'\.\.\.\s*(window\.__D\["([^"]+)"\]|([A-Za-z_$][\w$]*))', body):
        if mm.group(2):
            packs.append(mm.group(2))
            continue
        name = mm.group(3)
        d = re.search(r'(?:^|[,;])' + re.escape(name) + r'=window\.__D\["([^"]+)"\]', s)
        if not d:
            raise SystemExit('cannot resolve pool spread var %s' % name)
        packs.append(d.group(1))
    return packs


def main():
    argv = sys.argv[1:]
    chunk = DEFAULT_CHUNK
    if '--chunk' in argv:
        chunk = argv[argv.index('--chunk') + 1]
    s, tmp = load_chunk(chunk)
    t0, end = find_map(s)
    table = eval_js(s[t0:end], 'map')

    u = s.index('Un=[{')
    uend = span_array(s, s.index('[', u))
    ash_index = eval_js(s[uend and u + 3:uend], 'ashIndex')
    io = {str(o.get('id')) for o in ash_index}

    packs = spread_packs(s)
    fam = store()
    sp = fam['s']

    cards = []  # (pool, rk, id, qn, plate, n, image)

    seen_packs = []
    for p in packs:
        d = sp.get(p)
        if not d:
            print('   MISSING PACK', p)
            continue
        seen_packs.append(p)
        lst = [v for v in d.values() if isinstance(v, list)]
        if not lst:
            continue
        for o in lst[0]:
            if str(o.get('id')) not in io:
                continue
            cards.append(('ash', None, o.get('id'), o.get('qn'), None, None, None))

    def add(pool, rk, ident, qn, plate, n, image):
        cards.append((pool, rk, ident, qn, plate, n, image))

    for o in sp['data/atlassba']['atlasSba']:
        add('cha', None, o.get('id'), o.get('qn'), None, None, None)
    for o in sp['data/bcatlas']['bcAtlas']:
        add('bca', None, None, None, o.get('plate'), o.get('n'), None)
    for o in sp['data/bainatlas']['bainLym']:
        add('bly', None, None, None, o.get('plate'), o.get('n'), None)
    for o in sp['data/bainatlas']['bainMye']:
        add('bmy', None, None, None, o.get('plate'), o.get('n'), None)
    for pack, field in (('morph/questions', 'morphQuestions'), ('morph/deck', 'deckMorphQuestions'),
                        ('morph/deck2', 'deck2Questions')):
        for o in sp[pack][field]:
            add('deck', None, None, None, None, o.get('n'), o.get('image'))

    def resolves(rk, ident, qn, plate, n, image):
        """The app's own order: a.rk, then ash:<id>:<qn>, then the plate prefix, then the image."""
        if rk and rk in table:
            return rk
        if ident is not None and qn is not None and ('ash:%s:%s' % (ident, qn)) in table:
            return 'ash:%s:%s' % (ident, qn)
        if plate and n:
            d = str(plate)
            pre = 'bca:' if d.startswith('plates/') else 'bly:' if d.startswith('lym/') else 'bmy:' if d.startswith('myeloid/') else ''
            if pre and (pre + d + ':' + str(n)) in table:
                return pre + d + ':' + str(n)
        if image not in (None, ''):
            if str(image) + '#' + str(n) in table:
                return str(image) + '#' + str(n)
            if str(image) in table:
                return str(image)
        return None

    per = collections.Counter()
    missing = collections.Counter()
    for pool, rk, ident, qn, plate, n, image in cards:
        per[pool] += 1
        if resolves(rk, ident, qn, plate, n, image) is None:
            missing[pool] += 1

    ash_keys = [k for k in table if k.startswith('ash:')]
    print('chunk %s' % (chunk if not re.match(r'https?://', chunk) else chunk.split('?')[0]))
    print('map keys %d (ash %d)' % (len(table), len(ash_keys)))
    print('ash index ids %d | pool packs %d (%d distinct)' % (len(io), len(packs), len(set(packs))))
    print('cards %d' % len(cards))
    for pool in ('ash', 'cha', 'bca', 'bly', 'bmy', 'deck'):
        print('   %-4s cards %4d | no report %4d' % (pool, per[pool], missing[pool]))
    print('CARDS WITH NO REPORT %d of %d' % (sum(missing.values()), len(cards)))
    if tmp:
        os.unlink(tmp)


if __name__ == '__main__':
    main()

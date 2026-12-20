#!/usr/bin/env python3
"""Derive every morphology card's key from the served bytes, exactly as the app computes it.

Lookup read out of the served chunk:
    (t.rk && haMorphReports[t.rk]) || (t.image ? (haMorphReports[t.image+"#"+t.n] ||
                                                  haMorphReports[t.image]) : null)

Cards are the pool builders:
    gr  ASH Image Bank: concat of data/imgsba1..38 plus data/imgsbaAsh21 (spread twice), each row
        kept only when its id is in io (= ashIndex, 3,544 rows), keyed rk = ash:<id>:<qn>, n = qn
    hl  Clinical Hematology Atlas  rk = cha:<id>:<qn>
    ml  Blood Cells Atlas          rk = bca:<plate>:<n>
    oo  Bain lymphoid              rk = bly:<plate>:<n>
    lo  Bain myeloid               rk = bmy:<plate>:<n>
    Pg  morphology deck questions  image + n, no rk
"""
import base64, collections, csv, gzip, json, re

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
CHUNK = ROOT + '/assets/app-8aa95b89ffcb5f1b.js'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
OUT = '/downloads/morphology-card-keys-2026-12-14.csv'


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


def gr_packs(text):
    i = text.index('gr=[')
    j = text.index(',Ig=6e5', i)
    body = text[i + 4:j]
    names = re.findall(r'\.\.\.\s*([A-Za-z_$][\w$]*)', body)
    out = []
    for n in names:
        for mm in re.finditer(r'[,;]' + re.escape(n) + r'=', text):
            mm2 = re.search(r'__D\["([^"]+)"\]', text[mm.end():mm.end() + 300])
            if mm2:
                out.append(mm2.group(1))
                break
    return out


def main():
    fam = store()
    s_pack = fam['s']
    text = open(CHUNK, encoding='utf-8', errors='replace').read()

    # served table
    i = text.index('var haMorphReports=')
    t0 = text.index('{', i)
    depth = 0
    for j in range(t0, len(text)):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                break
    table = json.loads(text[t0:j + 1])

    # io = ashIndex
    m = re.search(r',io=\[', text)
    i0 = text.index('[', m.start())
    depth = 0
    for j in range(i0, len(text)):
        if text[j] == '[':
            depth += 1
        elif text[j] == ']':
            depth -= 1
            if depth == 0:
                break
    io = set(re.findall(r'id:"([^"]+)"', text[i0:j + 1]))

    packs = gr_packs(text)
    print('gr spreads %d over %d distinct packs' % (len(packs), len(set(packs))))
    print('packs:', packs)

    rows = []
    seen = collections.Counter()

    def add(pool, rk, image, n, stem, pack=''):
        key, shape = None, 'none'
        if rk and rk in table:
            key, shape = rk, 'rk'
        elif image not in (None, ''):
            if (str(image) + '#' + str(n)) in table:
                key, shape = str(image) + '#' + str(n), 'image#n'
            elif str(image) in table:
                key, shape = str(image), 'image'
        rows.append({'pool': pool, 'pack': pack, 'derived_key': key or '', 'key_shape': shape, 'rk': rk or '',
                     'image': image if image is not None else '', 'n': n if n is not None else '',
                     'stem60': (stem or '')[:60].replace('\n', ' ')})

    gr_rows = 0
    for p in packs:
        d = s_pack.get(p)
        if not d:
            print('   MISSING PACK', p)
            continue
        lst = [v for v in d.values() if isinstance(v, list)]
        if not lst:
            print('   NO LIST IN', p, list(d))
            continue
        for o in lst[0]:
            gr_rows += 1
            if str(o.get('id')) not in io:
                continue
            add('ash', 'ash:%s:%s' % (o.get('id'), o.get('qn')), None, o.get('qn'), o.get('stem'), p)

    for o in s_pack['data/atlassba']['atlasSba']:
        add('cha', 'cha:%s:%s' % (o.get('id'), o.get('qn')), None, o.get('qn'), o.get('stem'), 'data/atlassba')
    for o in s_pack['data/bcatlas']['bcAtlas']:
        add('bca', 'bca:%s:%s' % (o.get('plate'), o.get('n')), None, o.get('n'), o.get('stem'), 'data/bcatlas')
    for o in s_pack['data/bainatlas']['bainLym']:
        add('bly', 'bly:%s:%s' % (o.get('plate'), o.get('n')), None, o.get('n'), o.get('stem'), 'data/bainatlas')
    for o in s_pack['data/bainatlas']['bainMye']:
        add('bmy', 'bmy:%s:%s' % (o.get('plate'), o.get('n')), None, o.get('n'), o.get('stem'), 'data/bainatlas')
    for pack, field in (('morph/questions', 'morphQuestions'), ('morph/deck', 'deckMorphQuestions'),
                        ('morph/deck2', 'deck2Questions')):
        for o in s_pack[pack][field]:
            add('deck', None, o.get('image'), o.get('n'), o.get('stem'), pack)

    with open(OUT, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['pool', 'pack', 'derived_key', 'key_shape', 'rk', 'image', 'n', 'stem60'])
        w.writeheader()
        w.writerows(rows)

    print('io rows %d | gr rows walked %d' % (len(io), gr_rows))
    print('cards %d -> %s' % (len(rows), OUT))
    print('cards per pool:', dict(collections.Counter(r['pool'] for r in rows)))
    print('key shape per pool:')
    for pool in ('ash', 'cha', 'bca', 'bly', 'bmy', 'deck'):
        print('   %-5s %s' % (pool, dict(collections.Counter(r['key_shape'] for r in rows if r['pool'] == pool))))
    card_keys = collections.Counter(r['derived_key'] for r in rows if r['derived_key'])
    print('cards with a key %d; distinct keys %d; keys held by >1 card %d'
          % (sum(card_keys.values()), len(card_keys), sum(1 for v in card_keys.values() if v > 1)))
    print('table keys with no card, by family:')
    for famname in ('ash', 'bca', 'bly', 'bmy', 'cha'):
        tk = [k for k in table if k.startswith(famname + ':')]
        print('   %-4s table %d, on a card %d, no card %d'
              % (famname, len(tk), sum(1 for k in tk if k in card_keys), sum(1 for k in tk if k not in card_keys)))
    other = [k for k in table if not re.match(r'(ash|bca|bly|bmy|cha):', k)]
    print('   other %d table keys (deck/name/a6): on a card %d, no card %d'
          % (len(other), sum(1 for k in other if k in card_keys), sum(1 for k in other if k not in card_keys)))


if __name__ == '__main__':
    main()

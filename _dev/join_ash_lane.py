#!/usr/bin/env python3
"""Join the image-bank lane's 5,504-row ash list against the app's own ash pool rows, on key.

Also answers whether the 799xxx qn is the payload's own qn field or a position assigned downstream.

Pool side: the served chunk's builder walks gr, 60 spreads over 59 packs (data/imgsbaAsh21 inline,
then data/imgsbaAsh20..1, data/imgsbaHbh, data/imgsba1..38). Row key = ash:<id>:<qn> with the row's
own id and qn. Cards exist only for rows whose id is in io (= ashIndex).
"""
import base64, collections, gzip, json, re

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
FILE = '/downloads/ash-pool-rows-2026-12-14-abe44d64.json'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())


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
    out = []
    for m in re.finditer(r'\.\.\.\s*(?:window\.__D\["([^"]+)"\]\.[A-Za-z_$][\w$]*|([A-Za-z_$][\w$]*))', body):
        if m.group(1):
            out.append(m.group(1))
            continue
        name = m.group(2)
        for mm in re.finditer(r'[,;]' + re.escape(name) + r'=', text):
            mm2 = re.search(r'__D\["([^"]+)"\]', text[mm.end():mm.end() + 300])
            if mm2:
                out.append(mm2.group(1))
                break
        else:
            out.append('UNRESOLVED:' + name)
    return out


def main():
    s_pack = store()['s']
    text = open(ROOT + '/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()

    i = text.index('var haMorphReports=')
    t0 = text.index('{', i)
    d = 0
    for j in range(t0, len(text)):
        if text[j] == '{':
            d += 1
        elif text[j] == '}':
            d -= 1
            if d == 0:
                break
    table = json.loads(text[t0:j + 1])

    m = re.search(r',io=\[', text)
    i0 = text.index('[', m.start())
    d = 0
    for j in range(i0, len(text)):
        if text[j] == '[':
            d += 1
        elif text[j] == ']':
            d -= 1
            if d == 0:
                break
    io = set(re.findall(r'id:"([^"]+)"', text[i0:j + 1]))

    packs = gr_packs(text)
    print('gr spreads %d, distinct packs %d' % (len(packs), len(set(packs))))
    unresolved = [p for p in packs if p.startswith('UNRESOLVED')]
    print('unresolved:', unresolved)

    rows = []            # (pack, id, qn, key)
    for p in packs:
        dd = s_pack.get(p)
        if not dd:
            print('MISSING PACK', p)
            continue
        lst = [v for v in dd.values() if isinstance(v, list)][0]
        for o in lst:
            rows.append((p, str(o.get('id')), str(o.get('qn')), 'ash:%s:%s' % (o.get('id'), o.get('qn'))))

    pool_keys = set(r[3] for r in rows)
    pool_by_id = collections.defaultdict(list)
    for p, iid, qn, k in rows:
        pool_by_id[iid].append((p, qn))
    cards = [r for r in rows if r[1] in io]
    card_keys = set(r[3] for r in cards)
    print('pool rows walked %d | distinct row keys %d | rows with an ashIndex id (cards) %d | distinct card keys %d'
          % (len(rows), len(pool_keys), len(cards), len(card_keys)))

    lane = json.load(open(FILE))
    if isinstance(lane, dict):
        for k in ('rows', 'pool_rows', 'items', 'data'):
            if k in lane and isinstance(lane[k], list):
                lane = lane[k]
                break
    print('lane rows %d' % len(lane))
    print('lane row fields:', list(lane[0].keys()))
    lane_keys = [r.get('key') or 'ash:%s:%s' % (r.get('id'), r.get('qn')) for r in lane]
    lane_set = set(lane_keys)
    print('lane distinct keys %d' % len(lane_set))

    only_lane = sorted(lane_set - pool_keys)
    only_pool = sorted(pool_keys - lane_set)
    print('lane keys with no pool row: %d' % len(only_lane))
    print('pool keys not in the lane file: %d' % len(only_pool))
    for k in only_lane[:5]:
        print('   lane-only', k)
    for k in only_pool[:5]:
        print('   pool-only', k)

    lane_dropped = [r for r in lane if str(r.get('id')) not in io]
    print('lane rows the ashIndex drops: %d of %d' % (len(lane_dropped), len(lane)))
    print('lane rows that do get a card: %d' % (len(lane) - len(lane_dropped)))
    print('lane rows whose key is in the served table: %d' % sum(1 for k in lane_set if k in table))
    print('lane rows with has_answer true: %d' % sum(1 for r in lane if r.get('has_answer')))

    # is the 799xxx qn the payload's own field?
    print()
    print('--- qn forensics ---')
    print('pool qn prefixes:', dict(collections.Counter(r[2][:3] for r in rows)))
    print('lane qn prefixes:', dict(collections.Counter(str(r.get('qn'))[:3] for r in lane)))
    sample = [r for r in lane if str(r.get('qn','')).startswith('799')][:5]
    for r in sample:
        k = r.get('key')
        hit = [(p, qn) for p, iid, qn, kk in rows if kk == k]
        print('   lane %s -> pool row (pack, qn) %s | lane pack %s idx %s eligible %s'
              % (k, hit, r.get('pack'), r.get('idx'), r.get('eligible_index')))
    # same id under two qn series?
    dup = {iid: v for iid, v in pool_by_id.items() if len(set(q for _, q in v)) > 1}
    print('pool ids carrying more than one qn: %d' % len(dup))
    for iid, v in list(dup.items())[:3]:
        print('   id', iid, v[:4])


if __name__ == '__main__':
    main()

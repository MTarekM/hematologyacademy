#!/usr/bin/env python3
"""Compose four Step 1 patches onto the served chunk as one apply.

  hem10   whole options array, ten ids, plus one stem ('ileocaecal' -> 'ileocecal')
  cue28   whole options array, twenty-eight ids
  held2   whole options array, two ids
  car19   field-level edits: options[index], option_notes[index], stem, explanation, distractors

Every edit is guarded on the served bytes:
  whole-array rows must keep the answer index and the option count, and the served row must exist
  field rows must contain the recorded 'was' exactly once in the served field, and are refused otherwise
  a row may not write any field outside the fields its patch declares

Nothing is rebuilt from a payload: the served row is the base and only the declared fields move, so
ak, n, ch, sec, qn and every other field stay exactly as served.

usage: patch_step1_compose_2026-12-12.py [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import write_version, next_build

ROOT = '/downloads/z299'
D = '/downloads/'
HEM = D + 's1-hem-precheck-fixes-2026-12-12-8ae59c72.json'
CUE = D + 's1-option-cue-repair-2026-12-12-62d81526.json'
HELD = D + 's1-held-two-2026-12-12-d9058113.json'
CAR = D + 's1-car-patch-2026-12-12-v3-b571ca88.json'
BRITISH = 'BRITISH-FORM'
HEME150_STEM = True   # approved by the parent: a USMLE stem must read American


def once(text, was, now, where, allow_multi=False):
    """Replace the recorded before text.

    A single-token British form may appear more than once in one field - the checker counts rendered
    hits, so every occurrence has to go - and that case is allowed explicitly. Anything longer than a
    single token must appear exactly once, so a phrase rewrite can never land twice by accident.
    """
    if text is None:
        raise SystemExit('STOP: %s holds no text' % where)
    n = text.count(was)
    if n == 0:
        raise SystemExit('STOP: %s does not contain the before text: %r' % (where, was[:70]))
    if n > 1:
        if not (allow_multi and ' ' not in was):
            raise SystemExit('STOP: %s contains the before text %d times: %r' % (where, n, was[:70]))
        print('              %s carries the form %d times; all %d replaced' % (where, n, n))
    return text.replace(was, now)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    served_name = set(re.findall(r'step1-[0-9a-f]+\.js', html)).pop()
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[raw.index('['):raw.rindex(']') + 1])
    served_bytes = raw
    by = {x['id']: x for x in items}
    print('served chunk  %s, %d items' % (served_name, len(items)))

    log = []

    # ---- whole-options patches -------------------------------------------------
    for tag, path, allow_stem in (('hem10', HEM, HEME150_STEM), ('cue28', CUE, False), ('held2', HELD, False)):
        d = json.load(open(path, encoding='utf-8'))
        rows = d if isinstance(d, list) else d['items']
        print('\n%s  %d rows' % (tag, len(rows)))
        for x in rows:
            s = by.get(x['id'])
            if s is None:
                raise SystemExit('STOP: %s %s is not in the served chunk' % (tag, x['id']))
            if x.get('answer') != s.get('answer'):
                raise SystemExit('STOP: %s %s answer index moves %r -> %r' % (tag, x['id'], s.get('answer'), x.get('answer')))
            if len(x['options']) != len(s['options']):
                raise SystemExit('STOP: %s %s option count %d -> %d' % (tag, x['id'], len(s['options']), len(x['options'])))
            changed = [i for i in range(len(s['options'])) if s['options'][i] != x['options'][i]]
            s['options'] = list(x['options'])
            stem_note = ''
            if allow_stem and x.get('stem') and x['stem'] != s.get('stem'):
                # the only permitted stem difference is the approved British form; refuse anything wider
                probe = s['stem']
                fixed = once(probe, 'ileocaecal', 'ileocecal', '%s %s stem' % (tag, x['id']))
                if fixed != x['stem']:
                    raise SystemExit('STOP: %s %s stem differs by more than the ileocaecal form' % (tag, x['id']))
                s['stem'] = x['stem']
                stem_note = ' | stem ileocaecal -> ileocecal'
            print('  %-16s options %d..%d rewritten (%d changed)%s' % (x['id'], 0, len(x['options']) - 1, len(changed), stem_note))
            log.append((tag, x['id'], 'options', len(changed)))

    # ---- field-level patch ----------------------------------------------------
    P = json.load(open(CAR, encoding='utf-8'))['patches']
    print('\ncar19  %d field edits' % len(P))
    for r in P:
        s = by.get(r['id'])
        if s is None:
            raise SystemExit('STOP: car19 %s is not in the served chunk' % r['id'])
        f, idx = r['field'], r.get('index')
        if f == 'options':
            s['options'][idx] = once(s['options'][idx], r['was'], r['now'], '%s options[%d]' % (r['id'], idx),
                                     allow_multi=BRITISH in (r.get('class') or ''))
        elif f == 'option_notes':
            notes = s.get('option_notes')
            if not isinstance(notes, list):
                raise SystemExit('STOP: %s carries no option_notes list' % r['id'])
            notes[idx] = once(notes[idx], r['was'], r['now'], '%s option_notes[%d]' % (r['id'], idx),
                              allow_multi=BRITISH in (r.get('class') or ''))
        elif f in ('stem', 'explanation', 'distractors'):
            s[f] = once(s.get(f), r['was'], r['now'], '%s %s' % (r['id'], f),
                        allow_multi=BRITISH in (r.get('class') or ''))
        else:
            raise SystemExit('STOP: car19 %s names field %r' % (r['id'], f))
        print('  %-16s %-13s %s  %r -> %r' % (r['id'], f, ('[%s]' % idx) if idx is not None else '   ',
                                               r['was'][:38], r['now'][:38]))
        log.append(('car19', r['id'], f, 1))

    # ---- gates ----------------------------------------------------------------
    print('\nGATES')
    if len(items) != 5529:
        raise SystemExit('STOP: item count is %d, not 5,529' % len(items))
    print('  items %d (unchanged)' % len(items))
    ids = [x['id'] for x in items]
    print('  distinct ids %d of %d' % (len(set(ids)), len(ids)))
    for bad in ('ileocaecal',):
        hits = [x['id'] for x in items if bad in (x.get('stem') or '')]
        print('  stems still carrying %r: %s' % (bad, hits or 'none'))
    touched = collections.Counter(r[1] for r in log)
    print('  ids touched %d, edits %d' % (len(touched), len(log)))

    body = json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    chunk = 'window.__UGDATA=' + body
    name = 'step1-%s.js' % hashlib.md5(chunk.encode()).hexdigest()[:8]
    ch_count = collections.Counter(x.get('chapter') for x in items)
    mods = [{'ch': k, 'count': v} for k, v in ch_count.most_common()]
    reg = {'generated_by': 'dev/patch_step1_compose_2026-12-12.py', 'items': len(items),
           'banks': {'ug': {'bank': name, 'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': mods, 'total': len(items)}],
                            'packed_by': 'dev/patch_step1_compose_2026-12-12.py'}}}
    regtext = 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))
    regname = 'registry-%s.js' % hashlib.md5(regtext.encode()).hexdigest()[:8]
    build = re.search(r'ha-build" content="(z[0-9]+)"', html).group(1)
    nxt = next_build(ROOT)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    html2 = (html.replace('./' + served_name, './' + name)
                 .replace('./' + oldreg[0], './' + regname)
                 .replace('content="%s"' % build, 'content="%s"' % nxt))
    assert name in html2 and served_name not in html2 and build not in html2
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    sw2 = sw.replace("const BUILD = '%s';" % build, "const BUILD = '%s';" % nxt)
    assert sw2 != sw
    print('  chunk %s -> %s (%d B)' % (served_name, name, len(chunk)))
    print('  registry %s -> %s' % (oldreg[0], regname))
    print('  build %s -> %s' % (build, nxt))
    if not a.write:
        print('\ndry run: nothing written')
        return 0
    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('written %s, %s, index.html, sw.js' % (name, regname))
    return 0


if __name__ == '__main__':
    sys.exit(main())

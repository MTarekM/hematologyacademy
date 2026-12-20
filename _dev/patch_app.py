"""Pack-time app chunk patches, applied before deploy.py content-addresses the tree.

Two edits, each asserted:
  1. the PkQ pack mapper hardcoded distractors:`` so the Step and MRCP item lists dropped the
     per-option notes even though the items carry them;
  2. the footer build label was a hardcoded literal ("Build z198"), five builds behind version.json.

Usage: python3 dev/patch_app.py --build z204 [--date '9 Dec 2026']
"""
import argparse, hashlib, json, os, re, sys

BT = chr(96)
ROOT = '/tmp/w164'
ASSETS = os.path.join(ROOT, 'assets')

# The station's own numbers, derived from the set it draws rather than typed in.
# usmle1 picks every item whose sec is ug, and the packer writes ug on all of them,
# so the pool is the packed item count. mock.count is a third of it capped at 160
# (the cap and the 90 seconds are the station's stated rule), and mock.minutes is
# 90 seconds a question rounded up to the minute.
RULE_RE = re.compile(rb'a third of the pool capped at (\d+), at (\d+) seconds a question')
STATION = re.compile(
    rb'pick:e=>e\.sec===' + BT.encode() + rb'ug' + BT.encode()
    + rb',mock:\{count:\d+,minutes:\d+\},verified:\['
    + BT.encode() + rb'Pool: the undergraduate items already in the bank, \d+ of them\.'
    + BT.encode() + rb'\]')


def station_numbers(chunk_path, cap, seconds):
    raw = open(chunk_path, 'rb').read()
    pool = raw.count(b'"sec":"ug"')
    items = raw.count(b'"id":')
    if pool <= 0:
        sys.exit('REFUSING: chunk %s has no items with sec ug' % chunk_path)
    print('pool         %d items with sec ug (chunk holds %d items)' % (pool, items))
    if pool != items:
        print('note         pool is a subset: %d of %d items carry sec ug' % (pool, items))
    count = min(-(-pool // 3), cap)
    minutes = -(-count * seconds // 60)
    print('derived      mock.count %d (a third of %d capped at %d), mock.minutes %d (%ds a question)'
          % (count, pool, cap, minutes, seconds))
    return pool, count, minutes


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    global ROOT, ASSETS
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', required=True)
    ap.add_argument('--date', default='9 Dec 2026')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--chunk', help='packed step1 data chunk the station draws from')
    ap.add_argument('--stations', action='store_true',
                    help='also rewrite the usmle1 station pool line and mock numbers (app push only)')
    a = ap.parse_args()
    ROOT = a.root
    ASSETS = os.path.join(ROOT, 'assets')

    # entries.json is retired (main, 16:28): it pointed at index-c90254ab.js while index.html
    # loaded index-5541d270.js, so this tool would have edited a chunk the site does not serve
    # and reported success. index.html is the only source of what the site actually loads.
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r'assets/(index-[0-9a-f]{8}\.js)', html)
    if not m:
        raise SystemExit('index.html names no assets/index-XXXXXXXX.js entry')
    entry_name = m.group(1)
    entry_path = os.path.join(ASSETS, entry_name)
    e = open(entry_path, 'rb').read()
    refs = sorted(set(re.findall(rb'App-[A-Za-z0-9]+', e)))
    print('entry        %s  refs %s' % (entry_name, [r.decode() for r in refs]))
    cand = [r for r in refs if re.fullmatch(rb'App-[0-9a-f]{8}', r)]
    print('content-addressed candidates %s' % [c.decode() for c in cand])
    if len(cand) != 1:
        sys.exit('REFUSING: entry names %d content-addressed app chunks, expected 1' % len(cand))
    refs = cand
    app_name = refs[0].decode() + '.js'
    app_path = os.path.join(ASSETS, app_name)
    raw = open(app_path, 'rb').read()
    print('app in       %s  %d bytes  md5 %s' % (app_name, len(raw), md5(raw)))

    out = raw

    # 1. PkQ: the mapper that feeds the served item list must pass distractors through.
    # The committed bundle already carries the patched form, so this asserts the patched
    # text when it is there and applies it when it is not. Exact literals, no pattern:
    # three known shapes, one of which must hold exactly once.
    patched = (',rationale:e.explanation,distractors:e.distractors||' + BT + BT
               + ',source:e.source,').encode()
    fresh_e = (',rationale:e.explanation,distractors:' + BT + BT + ',source:e.source,').encode()
    fresh_it = (',rationale:it.explanation||' + BT + BT + ',distractors:' + BT + BT
                + ',source:it.source||').encode()
    patched_it = (',rationale:it.explanation||' + BT + BT + ',distractors:it.distractors||' + BT + BT
                  + ',source:it.source||').encode()
    n_patched, n_fresh_e, n_fresh_it = out.count(patched), out.count(fresh_e), out.count(fresh_it)
    print('PkQ patched  %d | unpatched e %d | unpatched it %d' % (n_patched, n_fresh_e, n_fresh_it))
    if n_patched == 1:
        print('PkQ          already applied, nothing to change')
        new1 = patched
    elif n_fresh_e == 1:
        out = out.replace(fresh_e, patched)
        print('PkQ          applied to the e-variable mapper')
        new1 = patched
    elif n_fresh_it == 1:
        out = out.replace(fresh_it, patched_it)
        print('PkQ          applied to the it-variable mapper')
        new1 = patched_it
    else:
        sys.exit('REFUSING: no PkQ mapper shape matched exactly once (patched %d, fresh e %d, fresh it %d)'
                 % (n_patched, n_fresh_e, n_fresh_it))
    if out.count(new1) != 1:
        sys.exit('REFUSING: PkQ text not exactly once after the step')

    # 2. footer build label, exactly one literal "Build zNNN · <date>"
    foot = re.findall(rb'Build z[0-9]+ \xc2\xb7 [0-9]{1,2} [A-Z][a-z]{2} [0-9]{4}', out)
    print('footer       %s' % [f.decode('utf-8', 'replace') for f in foot])
    if len(foot) != 1:
        sys.exit('REFUSING: %d footer build labels, expected 1' % len(foot))
    want = ('Build %s \u00b7 %s' % (a.build, a.date)).encode()
    out = out.replace(foot[0], want)
    if out.count(want) != 1:
        sys.exit('REFUSING: stamped footer not exactly once')
    if re.search(rb'Build z[0-9]+ \xc2\xb7', out) and want not in out:
        sys.exit('REFUSING: an unstamped footer label survives')

    # 3. the usmle1 station's pool line and its mock numbers, derived from the chunk it draws
    # from. Opt-in, so a content push stamps the footer without also shipping an app-side
    # change: the two land in separate pushes, and this flag is what keeps them apart.
    want_station = None
    if a.stations:
        # 3. the usmle1 station's pool line and its mock numbers, derived from the chunk it draws from
        if not a.chunk:
            sys.exit('REFUSING: --chunk is required for the station numbers')
        rules = sorted(set(RULE_RE.findall(out)))
        print('rule         %s' % [(c.decode(), sec.decode()) for c, sec in rules])
        if len(rules) != 1:
            sys.exit('REFUSING: %d different cap/second rules stated in the bundle, expected 1' % len(rules))
        cap, seconds = int(rules[0][0]), int(rules[0][1])
        pool, count, minutes = station_numbers(a.chunk, cap, seconds)
        hits = STATION.findall(out)
        print('station      %d match(es) of the usmle1 pick + mock + pool line' % len(hits))
        if len(hits) != 1:
            sys.exit('REFUSING: station needle count %d, expected 1' % len(hits))
        want_station = (('pick:e=>e.sec===' + BT + 'ug' + BT
                         + ',mock:{count:%d,minutes:%d},verified:['
                         + BT + 'Pool: the undergraduate items already in the bank, %d of them.'
                         + BT + ']') % (count, minutes, pool)).encode()
        before = hits[0].decode()
        out = out.replace(hits[0], want_station)
        if out.count(want_station) != 1:
            sys.exit('REFUSING: rewritten station not exactly once')
        print('station      %s' % before)
        print('             -> %s' % want_station.decode())
    else:
        print('stations     skipped (--stations not given, so this is a content push)')

    digest = md5(out)
    name = 'App-%s.js' % digest[:8]
    dst = os.path.join(ASSETS, name)
    open(dst, 'wb').write(out)
    back = open(dst, 'rb').read()
    assert md5(back) == digest, 'written bytes do not hash to the name'
    assert back.count(new1) == 1 and back.count(want) == 1
    if want_station is not None:
        assert back.count(want_station) == 1 and sorted(set(RULE_RE.findall(back))) == rules
    print('wrote        %s  %d bytes  md5 %s' % (name, len(out), digest))
    print('old chunk    kept on disk: %s %d bytes' % (app_name, len(raw)))

    # re-point every reference in the entry, keeping the count identical
    newref = name[:-3].encode()
    e2 = e.replace(refs[0], newref)
    if e2.count(refs[0]) != 0 or e2.count(newref) != e.count(refs[0]):
        sys.exit('REFUSING: entry re-point changed the reference count')
    open(entry_path, 'wb').write(e2)
    print('entry        %s -> %s  (%d refs)  md5 %s' % (entry_name, name, e.count(refs[0]), md5(e2)))
    print('resolves     %s' % (newref in open(entry_path, 'rb').read()))


if __name__ == '__main__':
    main()

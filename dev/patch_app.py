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


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', required=True)
    ap.add_argument('--date', default='9 Dec 2026')
    a = ap.parse_args()

    entries = json.load(open(os.path.join(ROOT, 'entries.json')))
    entry_name = entries['current']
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

    # 1. PkQ: distractors:`` -> distractors:it.distractors||``
    old1 = (',rationale:it.explanation||' + BT + BT + ',distractors:' + BT + BT + ',source:it.source||').encode()
    new1 = (',rationale:it.explanation||' + BT + BT + ',distractors:it.distractors||' + BT + BT + ',source:it.source||').encode()
    n1 = raw.count(old1)
    print('PkQ needle   %d' % n1)
    if n1 != 1:
        sys.exit('REFUSING: PkQ needle count %d, expected 1' % n1)
    out = raw.replace(old1, new1)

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

    digest = md5(out)
    name = 'App-%s.js' % digest[:8]
    dst = os.path.join(ASSETS, name)
    open(dst, 'wb').write(out)
    back = open(dst, 'rb').read()
    assert md5(back) == digest, 'written bytes do not hash to the name'
    assert back.count(new1) == 1 and back.count(want) == 1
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

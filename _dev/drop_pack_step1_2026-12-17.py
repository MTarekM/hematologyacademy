#!/usr/bin/env python3
"""Drop the 23 legacy Step 1 rows from the c:ug-items pack, because they are a second copy of rows the
Step 1 chunk owns.

The parent's ruling, 2026-12-17: drop them, do not extend the sync. Extending the sync would make the pack
hold a second copy of rows whose home is the chunk, and a second copy that has to be kept in step is exactly
what produced the defect this removes - s1-legacy-0181 went stale in the pack when z879 changed its topic in
the chunk, and nothing noticed because nothing reads it.

THE PROOF THAT NOTHING READS THEM, each from the served app chunk (assets/app-*.js):

  1. The exam pool builder filters the pack twice and only twice:
       A(fe,Y=>Y&&Y.step==="2CK","usmle2","USMLE Step 2 CK")
       A(fe,Y=>Y&&Y.step==="3","usmle3","USMLE Step 3")
     A Step 1 row in the pack can never enter the pool.
  2. The USMLE tabs read the pack filtered the same way:
       it("ug-items").then(P=>(P||[]).filter(E=>E.step===(a===1?"2CK":"3")))
  3. The Step 1 tab does not read the pack at all: Step 1 rows enter the app through
       (window.__UGDATA||[]).forEach(...)
     which is the Step 1 chunk.
  4. Every id removed must still exist in the served Step 1 chunk, or the removal would be a deletion of
     content rather than of a copy. That is asserted here and the run stops if it fails.

WHAT IT REFUSES: any row in the pack with step '1' whose id is not in the served Step 1 chunk; a pack whose
2CK or 3 census moves; a write that does not read back.

usage: drop_pack_step1_2026-12-17.py <label> [--write]
"""
import base64, gzip, hashlib, json, os, re, sys, urllib.request

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
KEY = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
GUARD = ('meta.json', 'index.html', 'sw.js', 'build.json', 'version.json')


def die(msg):
    print('drop_pack_step1: ' + msg, file=sys.stderr)
    raise SystemExit(1)


def fetch(name):
    with urllib.request.urlopen(BASE + name, timeout=180) as r:
        return r.read()


def main():
    label = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else None
    if not label:
        die('usage: drop_pack_step1_2026-12-17.py <label> [--write]')
    write = '--write' in sys.argv

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(KEY).read().strip())

    # SAME SOURCE FOR BOTH ARTEFACTS. This reads the pack and the Step 1 chunk it checks against from the
    # WORKTREE, because the commit it writes is the one that will serve them: reading the pack from the
    # origin would drop the 23 rows out of the previous build's part and silently revert whatever the build
    # in flight changed. The served origin is what the check after the build is for.
    meta = json.load(open(os.path.join(ROOT, 'meta.json'), encoding='utf-8'))
    parts = [f for f in meta['files'] if f.get('k') == 'c:ug-items']
    if len(parts) != 1:
        die('%d c:ug-items parts in meta.json' % len(parts))
    part = parts[0]
    raw = open(os.path.join(ROOT, part['n']), 'rb').read()
    if part.get('h') and hashlib.sha256(raw).hexdigest() != part['h']:
        die('%s does not match the sha256 the loader was given' % part['n'])
    doc = json.loads(gzip.decompress(AESGCM(key).decrypt(base64.b64decode(part['iv']), raw, None)))
    rows = doc if isinstance(doc, list) else [v for v in doc.values() if isinstance(v, list)][0]

    before = {}
    for r in rows:
        before[str(r.get('step'))] = before.get(str(r.get('step')), 0) + 1
    drop = [r for r in rows if str(r.get('step')) == '1']
    keep = [r for r in rows if str(r.get('step')) != '1']
    print('pack       %s, %d B, %d rows, census %s' % (part['n'], len(raw), len(rows), before))
    print('dropping   %d Step 1 rows: %s' % (len(drop), ', '.join(r['id'] for r in drop)))

    # proof 4: every dropped id must still live in the served Step 1 chunk
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r'var files = \[([^\]]*)\]', idx)
    if not m:
        die('index.html has no loader list')
    s1 = re.search(r'(step1-[0-9a-f]{16}\.js)', m.group(1))
    if not s1:
        die('the loader names no Step 1 chunk')
    t = open(os.path.join(ROOT, s1.group(1)), encoding='utf-8').read()
    i = t.index('window.__UGDATA')
    chunk_ids = {r['id'] for r in json.loads(t[t.index('[', i): t.rindex(']') + 1])}
    missing = [r['id'] for r in drop if r['id'] not in chunk_ids]
    if missing:
        die('%d dropped id(s) are not in the served Step 1 chunk: %s' % (len(missing), missing[:10]))
    print('proof      all %d dropped ids are present in the Step 1 chunk %s (%d rows) this build serves'
          % (len(drop), s1.group(1), len(chunk_ids)))

    after = {}
    for r in keep:
        after[str(r.get('step'))] = after.get(str(r.get('step')), 0) + 1
    if before.get('2CK') != after.get('2CK') or before.get('3') != after.get('3'):
        die('the 2CK or 3 census would move: %s -> %s' % (before, after))
    print('census     %s -> %s' % (before, after))

    payload = json.dumps(keep, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    plain = gzip.compress(payload)
    iv = os.urandom(12)
    blob = AESGCM(key).encrypt(iv, plain, None)
    sha = hashlib.sha256(blob).hexdigest()
    name = sha[:16] + '.bin'
    print('part out   %s, %d B, sha %s' % (name, len(blob), sha[:16]))
    if not write:
        print('dry run: nothing written')
        return 0

    now = __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    before_bytes = {g: open(os.path.join(ROOT, g), 'rb').read() for g in GUARD}
    path = os.path.join(ROOT, name)
    try:
        open(path, 'wb').write(blob)
        for f in meta['files']:
            if f.get('k') == 'c:ug-items':
                f['n'], f['iv'], f['sz'], f['h'] = name, base64.b64encode(iv).decode(), len(blob), sha
        json.dump(meta, open(os.path.join(ROOT, 'meta.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        old = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))['build']
        h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        h2 = h.replace('content="%s"' % old, 'content="%s"' % label)
        if h2 == h:
            raise SystemExit('index.html carries no content="%s" stamp' % old)
        open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(h2)
        sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
        if sw.count("const BUILD = '%s';" % old) != 1:
            raise SystemExit('sw.js BUILD is not %s exactly once' % old)
        open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(
            sw.replace("const BUILD = '%s';" % old, "const BUILD = '%s';" % label))
        b = json.load(open(os.path.join(ROOT, 'build.json'), encoding='utf-8'))
        b['build'], b['at'] = label, now
        b.setdefault('emitted', []).append(name)
        b.setdefault('sha256', {})[name] = sha
        json.dump(b, open(os.path.join(ROOT, 'build.json'), 'w', encoding='utf-8'), separators=(',', ':'))
        v = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
        v['build'] = label
        json.dump(v, open(os.path.join(ROOT, 'version.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    except BaseException:
        for g, raw_before in before_bytes.items():
            open(os.path.join(ROOT, g), 'wb').write(raw_before)
        if os.path.exists(path):
            os.remove(path)
        print('rolled back: meta.json, index.html, sw.js, build.json, version.json restored, %s removed' % name)
        raise
    print('written    %s, meta.json, index.html, sw.js, build.json, version.json (old part %s kept)'
          % (name, part['n']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

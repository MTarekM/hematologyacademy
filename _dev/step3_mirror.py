#!/usr/bin/env python3
"""Step 3 mirror: a plaintext surface for the rows that exist only inside the served pack.

PROVENANCE, READ THIS FIRST.
  This file is a MIRROR of the encrypted pack c:ug-items, not a source of truth. It is produced by
  decrypting the served part and taking the rows whose step is "3". Nothing behind it exists: there is
  no Step 3 plaintext in the repo, no fold input, no payload family that carries these rows.
  Every number this script prints is therefore PACK-INTERNAL: it describes the text a student reads
  from the pack, judged against itself. It cannot prove a row is the row that was written, only that
  the row is internally consistent.

DIRECTION OF REPAIR, and it only runs one way.
  A defect found in the mirror is fixed IN THE PACK, and the mirror is regenerated from the pack
  afterwards. Never edit the mirror and repack from it: that would make the pack its own source of
  truth, which is worse than having no plaintext at all.

NOT SERVED. This artefact lives in _dev/ and is never referenced by index.html or served at the origin.

Checks, all pack-internal:
  1. length cue: key strictly longer than every other option by 11+ characters, or strictly shorter
  2. self-commenting: an option's own text repeated inside the explanation
  3. spelling: British forms that the Step 1 and Step 2 CK repairs normalised
  4. answer key: index out of range, missing options, duplicate options, empty option text
Plus: the pack's id sets against the served plaintexts, both directions, for the CK and Step 1 halves.
"""
import base64, collections, gzip, hashlib, json, os, re, subprocess, sys, datetime

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
BRITISH = re.compile(r'\b(haem\w*|anaem\w*|leuc\w*|leuko?peni\w*|oedema\w*|oesophag\w*|paediatr\w*|gynaecolog\w*|orthopaed\w*|'
                     r'dyspnoea\w*|diarrhoea\w*|aetiolog\w*|tumour\w*|colour\w*|programme|caec\w*|foetal|haemorrhag\w*|'
                     r'haemat\w*|thrombocytopaeni\w*|neutropaeni\w*|cytopeni\w*)\b', re.I)


def fetch(name):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', '/tmp/m.bin', BASE + name], capture_output=True)
    return open('/tmp/m.bin', 'rb').read()


def js_rows(b):
    t = b.decode('utf-8')
    return json.loads(t[t.index('['): t.rindex(']') + 1])


def main():
    meta = json.loads(fetch('meta.json'))
    part = [x for x in meta['files'] if x['k'] == 'c:ug-items'][0]
    raw = fetch(part['n'])
    rows = json.loads(gzip.decompress(AESGCM(KEY).decrypt(base64.b64decode(part['iv']), raw, None)))
    s3 = [r for r in rows if str(r.get('step')) == '3']

    idx = fetch('index.html').decode('utf-8', 'replace')
    s2name = re.findall(r'src="\./(s2data-[0-9a-f]+\.js)"', idx)[0]
    s2 = {str(r['id']) for r in js_rows(fetch(s2name))}
    s1name = [n for n in re.findall(r'src="\./([a-z0-9-]+\.js)"', idx) if n.startswith('step1-') and 'subtopics' not in n][0]
    s1 = {str(r['id']) for r in js_rows(fetch(s1name))}

    pack_ck = {str(r['id']) for r in rows if str(r.get('step')) == '2CK'}
    pack_s1 = {str(r['id']) for r in rows if str(r.get('step')) == '1'}
    idcheck = {
        'ck_pack_only': sorted(pack_ck - s2), 'ck_plaintext_only': sorted(s2 - pack_ck),
        's1_pack_only': sorted(pack_s1 - s1), 's1_plaintext_only': sorted(s1 - pack_s1),
    }

    findings = []
    per_chapter = collections.Counter()
    cue_long = cue_short = selfcom = spell = keybad = 0
    for r in s3:
        ch = str(r.get('chapter') or '?')
        per_chapter[ch] += 1
        opts = r.get('options') or []
        try:
            ai = int(r.get('answer'))
        except Exception:
            ai = None
        bad = []
        if not isinstance(opts, list) or len(opts) < 2:
            bad.append('fewer than two options')
        elif ai is None or not (0 <= ai < len(opts)):
            bad.append('answer index out of range')
        else:
            texts = [str(o) for o in opts]
            if any(not t.strip() for t in texts):
                bad.append('empty option text')
            if len(set(texts)) != len(texts):
                bad.append('duplicate option text')
            key = texts[ai]
            others = [len(t) for i, t in enumerate(texts) if i != ai]
            if others and len(key) - max(others) >= 11:
                cue_long += 1
                bad.append('length cue long side %d' % (len(key) - max(others)))
            if others and min(others) - len(key) >= 11:
                cue_short += 1
                bad.append('length cue short side %d' % (min(others) - len(key)))
            expl = str(r.get('explanation') or '')
            if len(key) >= 12 and key.strip().lower() in expl.lower():
                selfcom += 1
                bad.append('explanation repeats the key text')
            for t in texts:
                if len(t) >= 25 and t.strip().lower() in expl.lower() and t != key:
                    bad.append('explanation repeats a distractor text')
                    break
        text = ' '.join(str(r.get(f) or '') for f in ('stem', 'ask', 'explanation')) + ' ' + ' '.join(str(o) for o in opts)
        m = BRITISH.findall(text)
        if m:
            spell += 1
            bad.append('British form: ' + ','.join(sorted(set(x.lower() for x in m))[:3]))
        if bad:
            keybad += 1
            findings.append({'id': r.get('id'), 'chapter': ch, 'findings': bad, 'provenance': 'pack-internal'})

    mirror = {
        '_mirror': {
            'what': 'Step 3 rows decrypted out of the served pack c:ug-items',
            'not_a_source_of_truth': True,
            'every_finding_is': 'pack-internal: the text judged against itself, not against what should be',
            'pack_part': part['n'], 'pack_bytes': len(raw), 'pack_sha256': hashlib.sha256(raw).hexdigest(),
            'generated_utc': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
            'direction_of_repair': ('a defect found in the mirror is fixed IN THE PACK and the mirror is regenerated from the pack '
                                    'afterwards; never edit the mirror and repack from it, because that would make the pack its own '
                                    'source of truth'),
            'not_served': 'this file lives in _dev/ and is never referenced by index.html',
            'rows': len(s3),
        },
        'rows': s3,
    }
    out = os.path.join(ROOT, '_dev', 'step3-mirror-%s.json' % hashlib.sha256(raw).hexdigest()[:16])
    open(out, 'w').write(json.dumps(mirror, separators=(',', ':')))
    print('mirror written', out, os.path.getsize(out), 'B')
    print('rows %d | options %d | chapters %d' % (len(s3), sum(len(r.get('options') or []) for r in s3), len(per_chapter)))
    print()
    print('PACK-INTERNAL COUNTS (not an audit of the Step 3 bank; the pack is the only record of these rows)')
    print('  rows with any finding: %d of %d' % (keybad, len(s3)))
    print('  length cue, key longer by 11+: %d' % cue_long)
    print('  length cue, key shorter by 11+: %d' % cue_short)
    print('  explanation repeats an option text: %d' % selfcom)
    print('  British spelling forms: %d' % spell)
    print()
    print('per chapter, pack-internal:')
    fc = collections.Counter(f['chapter'] for f in findings)
    for ch in sorted(per_chapter):
        print('  %-32s rows %4d  with a finding %3d' % (ch, per_chapter[ch], fc.get(ch, 0)))
    print()
    print('id sets against the plaintexts, both directions:')
    for k, v in idcheck.items():
        print('  %-20s %d %s' % (k, len(v), v[:5]))
    print()
    print('first 12 findings, each labelled pack-internal:')
    for f in findings[:12]:
        print('  %-10s %-28s %s' % (f['id'], f['chapter'][:28], '; '.join(f['findings'])))
    json.dump({'findings': findings, 'per_chapter': dict(per_chapter), 'idcheck': idcheck},
              open(os.path.join(ROOT, '_dev', 'step3-mirror-findings.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()

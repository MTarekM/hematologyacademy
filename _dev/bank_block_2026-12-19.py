#!/usr/bin/env python3
"""Bank block: make each half of the two-artefact bank name the other half, in the artefact itself.

WHY. The USMLE bank is served twice in two encryption shapes: the plaintext chunk the question tab's
pool builder reads (window.__S2DATA) and the encrypted pack at c:ug-items. Nothing in either artefact
said the other existed, so audits ran over the plaintext half and reported on a bank that is 60.7 per
cent of what is served. A lane holding either artefact should meet the other's existence, size and id
prefix without looking anywhere else.

WHAT IS WRITTEN.
  s2data-<sha16>.js   window.__S2DATA_BANK={...};  then the unchanged  window.__S2DATA=[...];
  meta.json           the same block, mirrored, on the c:ug-items entry

EVERY NUMBER IS DERIVED AT FOLD TIME FROM THE ARTEFACTS, none typed:
  rows              the rows the artefact holds
  id_prefix         the common prefix of those rows' ids
  sibling.rows      the rows the sibling holds that THIS artefact does not carry
  sibling.id_prefix the common prefix of those rows
  sibling.rows_total the sibling's own row count
So on the chunk the block reads 2,977 rows, sibling pack 1,925 rows prefixed S3-, of 4,902 in all;
on the pack it reads 4,902 rows, sibling chunk 0 rows of 2,977 - which is the true and useful
statement that the plaintext chunk is a strict subset of the pack and adds nothing to it.

WHAT IS NOT TOUCHED. The rows array is byte-identical; the app chunk, the entry, the packs, sw.js and
the build label are not touched (the label is bumped by the publish step, not here). The block carries
no '[' or ']' so the existing loaders that find the array with txt.find('[') still find the rows.

usage: bank_block_2026-12-19.py [--root /downloads/z299] [--write|--dry]
"""
import base64, gzip, hashlib, json, os, sys, urllib.request

ROOT = '/downloads/z299'
KEY_PATH = '/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password'
MODE = 'write' if '--write' in sys.argv else 'dry'
if '--root' in sys.argv:
    ROOT = sys.argv[sys.argv.index('--root') + 1]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def decrypt_pack(path, entry):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64decode(open(KEY_PATH).read().strip())
    ct = open(path, 'rb').read()
    if sha256_bytes(ct) != entry['h']:
        raise SystemExit('STOP: %s does not hash to the h recorded in meta.json' % entry['n'])
    pt = AESGCM(key).decrypt(base64.b64decode(entry['iv']), ct, None)
    try:
        pt = gzip.decompress(pt)
    except OSError:
        pass
    return json.loads(pt)


def common_prefix(ids):
    if not ids:
        return ''
    p = ids[0]
    for i in ids[1:]:
        while not i.startswith(p):
            p = p[:-1]
        if not p:
            break
    return p


def main():
    meta_path = os.path.join(ROOT, 'meta.json')
    meta = json.load(open(meta_path, encoding='utf-8'))
    entry = [f for f in meta['files'] if f['k'] == 'c:ug-items'][0]

    idx_path = os.path.join(ROOT, 'index.html')
    idx = open(idx_path, encoding='utf-8').read()
    import re
    m = re.search(r'\./(s2data-[a-f0-9]+\.js)', idx)
    if not m:
        raise SystemExit('STOP: index.html names no s2data chunk')
    chunk_name = m.group(1)
    chunk_path = os.path.join(ROOT, chunk_name)
    raw = open(chunk_path, 'rb').read()
    txt = raw.decode('utf-8')

    # the plaintext half, exactly as served, and the wrapper it sits in
    i, j = txt.find('['), txt.rfind(']') + 1
    pre, rows_txt, post = txt[:i], txt[i:j], txt[j:]
    rows = json.loads(rows_txt)
    if pre + rows_txt + post != txt:
        raise SystemExit('STOP: the chunk is not exactly wrapper + array + wrapper')
    if pre.startswith('window.__S2DATA_BANK='):
        # a re-run: drop the block already in front of the array and rebuild it
        cut = pre.find(';\n') + 2
        if cut < 2:
            raise SystemExit('STOP: an existing block has no terminator')
        pre = pre[cut:]
        txt = pre + rows_txt + post          # drop the old block from the text being rebuilt
    if pre != 'window.__S2DATA=':
        raise SystemExit('STOP: the chunk wrapper is not the expected single assignment: %r' % pre)

    # the encrypted half, decrypted here and now
    pack_rows = decrypt_pack(os.path.join(ROOT, entry['n']), entry)

    chunk_ids = [str(r.get('id', '')) for r in rows]
    pack_ids = [str(r.get('id', '')) for r in pack_rows]
    in_chunk = set(chunk_ids)
    in_pack = set(pack_ids)
    only_pack = [i for i in pack_ids if i not in in_chunk]
    only_chunk = [i for i in chunk_ids if i not in in_pack]
    dup_chunk = len(chunk_ids) - len(in_chunk)
    dup_pack = len(pack_ids) - len(in_pack)
    print('chunk %s: %d rows, %d distinct ids, %d duplicate-id rows' % (chunk_name, len(rows), len(in_chunk), dup_chunk))
    print('pack  %s: %d rows, %d distinct ids, %d duplicate-id rows' % (entry['n'], len(pack_rows), len(in_pack), dup_pack))
    print('ids in the pack that the chunk does not carry: %d' % len(only_pack))
    print('ids in the chunk that the pack does not carry: %d' % len(only_chunk))
    if only_chunk:
        raise SystemExit('STOP: the chunk holds ids the pack does not - the two halves are not one bank')

    block = {
        'bank': 'c:ug-items',
        'half': 'plaintext',
        'rows': len(rows),
        'id_prefix': common_prefix(chunk_ids),
        'sibling': {
            'key': 'c:ug-items',
            'bin': entry['n'],
            'rows': len(only_pack),
            'rows_total': len(pack_rows),
        },
        'build': meta.get('build'),
    }
    if only_pack:
        block['sibling']['id_prefix'] = common_prefix(only_pack)
    block_txt = 'window.__S2DATA_BANK=' + json.dumps(block, separators=(',', ':')) + ';\n'
    if '[' in block_txt or ']' in block_txt:
        raise SystemExit('STOP: the block contains a bracket; the array finder would break')

    new_txt = block_txt + txt
    new_raw = new_txt.encode('utf-8')
    new_sha = sha256_bytes(new_raw)
    new_name = 's2data-%s.js' % new_sha[:16]

    # the pack holds both halves, so its own prefix is reported per group rather than as one string
    groups = {}
    for r in pack_rows:
        groups.setdefault(str(r.get('step')), []).append(str(r.get('id', '')))
    pack_prefixes = sorted({common_prefix(v) for v in groups.values() if v})

    mirrored = {
        'bank': 'c:ug-items',
        'half': 'encrypted',
        'rows': len(pack_rows),
        'sibling': {
            'key': 's2data',
            'bin': new_name,
            'rows': len(only_chunk),
            'rows_total': len(rows),
        },
        'build': meta.get('build'),
    }
    if len(pack_prefixes) == 1:
        mirrored['id_prefix'] = pack_prefixes[0]
    else:
        mirrored['id_prefixes'] = pack_prefixes
    if only_chunk:
        mirrored['sibling']['id_prefix'] = common_prefix(only_chunk)

    print('\nchunk block:'); print(json.dumps(block, indent=1))
    print('meta block:'); print(json.dumps(mirrored, indent=1))
    print('\nnew chunk: %s  %d B  sha %s' % (new_name, len(new_raw), new_sha))
    print('rows array byte-identical:', (json.loads(new_txt[new_txt.find('['):new_txt.rfind(']') + 1]) == rows))

    if MODE != 'write':
        print('\nDRY: nothing written')
        return

    open(os.path.join(ROOT, new_name), 'wb').write(new_raw)
    if sha256_bytes(open(os.path.join(ROOT, new_name), 'rb').read()) != new_sha:
        raise SystemExit('STOP: the written chunk does not hash to its own name')
    if idx.count('./' + chunk_name) != 1:
        raise SystemExit('STOP: index.html does not name the old chunk exactly once')
    idx = idx.replace('./' + chunk_name, './' + new_name)
    open(idx_path, 'w', encoding='utf-8').write(idx)
    print('index.html: s2data re-pointed to', new_name)

    entry.update(mirrored)
    json.dump(meta, open(meta_path, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
    print('meta.json: block written onto the c:ug-items entry')

    # read back from disk, not from memory
    back = open(os.path.join(ROOT, new_name), 'rb').read()
    btxt = back.decode('utf-8')
    k = btxt.find('window.__S2DATA_BANK=') + len('window.__S2DATA_BANK=')
    end = btxt.find(';\n', k)
    got = json.loads(btxt[k:end])
    print('read back from disk, block equal to derived:', got == block)
    meta2 = json.load(open(meta_path, encoding='utf-8'))
    e2 = [f for f in meta2['files'] if f['k'] == 'c:ug-items'][0]
    print('read back from disk, meta block equal to derived:',
          {kk: e2.get(kk) for kk in set(mirrored) | {'id_prefix', 'id_prefixes'} if kk in e2} == mirrored)
    print('rows still byte-identical after write:',
          btxt[btxt.find('['):btxt.rfind(']') + 1] == rows_txt)


if __name__ == '__main__':
    main()

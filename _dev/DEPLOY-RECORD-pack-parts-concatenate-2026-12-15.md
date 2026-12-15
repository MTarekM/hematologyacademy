# Hazard: a pack split into parts must be concatenated before gunzip

Found 2026-12-15 while building the lecture export. Recorded because it will be hit again by anyone
who touches the l family, and because the pattern was already in the tree.

## What happens
meta.json may carry MORE THAN ONE entry with the same key. The l pack has two:

| meta key | bin | bytes |
| --- | --- | --- |
| l | 130583d71d885c5e.bin | 4,197,097 |
| l | 0a4825a982d445e2.bin | 1,065,354 |

Each part decrypts on its own with the content key. What comes out of ONE part is a slice of a single
gzip stream, so it is high-entropy bytes with no gzip magic, and it reads exactly like a wrong key or a
corrupt pack. It is neither.

## What to do
Decrypt every part whose key matches, CONCATENATE the plaintexts in meta order, then gunzip once:

    parts = [x for x in meta['files'] if x['k'] == 'l']
    blob = b''
    for p in parts:
        ct = fetch(p['n'])
        assert sha256(ct) == p['h']
        blob += AESGCM(KEY).decrypt(b64decode(p['iv']), ct, None)
    payload = json.loads(gzip.decompress(blob))

Verify each part's bytes against its meta `h` before decrypting, and print each part's name, size and
sha in whatever report follows, so a two-part read is visible as a two-part read.

## Where the pattern already was
_dev/classify_lectures_2026-12-12.py does exactly this for the d family (it collects every part with
k == 'd', decrypts each and concatenates before gunzip). The d family has two parts today as well
(5a9a8b2a62e059c3.bin 4,194,320 B and 2e4ae12523808361.bin 164,422 B) and carries the ash24 and
chapter stores. So this is a property of the packing, not of one pack.

## What the l payload holds
Five source paths: data/lectures, data/lecwmap, data/lecfigs1, data/nofig, data/qimages.
data/lectures carries LECTURES, a list of 403 records keyed individually, so a per-record export is
possible even though the container is per source path.

## The rule this leaves
A decryption that produces plausible garbage is not evidence of a wrong key. Before concluding that,
count the parts: if meta names more than one entry under the key, the read was incomplete.

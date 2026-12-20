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

## Part names are identifiers; `h` is the evidence (measured at z710, 2026-12-16)

The same known-accepted difference as the s2data feed's md5 name, recorded here because this is the
parts file and because the shortcut it invites is cheap and wrong: "a part is intact if its name is
its sha256 prefix". It holds for most of the manifest and not for all of it.

Census over the 976 meta entries as served at z710, measured from the files on disk:

| property | entries | what it means |
| --- | --- | --- |
| name == sha256(ciphertext)[:16] | 964 | content-addressed by sha256 |
| name == md5(ciphertext)[:16] | 10 | the c: conference packs: ash-2026, ash-2026-ab, ebmt-2026, ebmt-2026-ab, eha-2026, eha-2026-ab, index, notes, soho-2026, tandem-2026 |
| name matches neither the ciphertext's md5 nor its sha256 | 2 | the two `x` pack slices, 9d3195f07fb7b2ad.bin and eba392111c518506.bin |
| `h` is a full 64-hex sha256 | 942 | the evidence, full strength |
| `h` is a 20-hex prefix (80 bits) | 34 | every `dl:md-*` key, 39,437,558 B of parts |

The 12 non-sha256-named parts total 17,661,453 B. The md5 naming came from `_dev/add_ak.py`, which
writes `hashlib.md5(ct).hexdigest()[:16] + '.bin'`; it was the estate's convention before the switch
to sha256, and these parts predate the switch and were not re-cut.

**No entry is corrupt.** Every one of the 976 files on disk hashes to its `h` - 942 exactly, 34 by
the 20-hex prefix they carry. The name is an identifier that happens to be derived from the content
in 964 cases; `h` is the claim, and `h` is what a verifier must use.

The rule this leaves: **verify a part against `h`, never against its name.** A checker that compares
a full `sha256(file)` to `h` and calls the 34 a mismatch is reporting the assumption, not the file,
in the same way that a checker comparing a name to a hash reports twelve false alarms. And a checker
that truncates `h` to its length before comparing is correct for all 976; one that assumes 64 hex
characters is correct for 942 and wrong for 34.

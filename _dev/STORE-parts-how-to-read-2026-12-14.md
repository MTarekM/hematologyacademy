# Reading the content packs: per-part IVs, plaintext first

Written 14 December 2026 after a run was lost to the other order. The packs are not one
ciphertext split into files. Each part is its own AES-GCM ciphertext with its own IV, and
the parts decrypt to consecutive slices of ONE gzip stream.

Correct:

    ps = [AESGCM(key).decrypt(base64.b64decode(rec['iv']), open(rec['n'],'rb').read(), None)
          for rec in meta['files'] if rec['k'] == family]
    plain = gzip.decompress(b''.join(ps))

Wrong, and it fails with "Compressed file ended before the end-of-stream marker":

    ciphertext = b''.join(open(rec['n'],'rb').read() for rec in parts)
    plain = gzip.decompress(AESGCM(key).decrypt(iv_of_first_part, ciphertext, None))

Single-part families (most `c:*` keys, `c:index`, the `L*` figures) decrypt directly.

Families as served on 14 December 2026, measured:

| family | parts | decrypts to |
|---|---|---|
| `c:index` | 1 | five conference catalogues with counts |
| `l` | 2 | `data/lectures` (383 records), `data/lecfigs1`, `data/lecwmap`, `data/nofig`, `data/qimages` |
| `d` | 2 | 418 `data/<slug>` conference lecture records |
| `s` | 4 | 262 `data/<slug>` records |
| `x` | 1 | `morph/lhimg` |
| `L0`..`L15` | 1 each | AVIF figures, not JSON |

A record in `data/lectures` carries `key`, `name`, `sub`, `subg`, `grp`, `sections`, `srcs`
and no download field. Its download is resolved by name, not carried on the record: see
`window.__dlN` in the served entry, which tries `dl:<name>` and then `dl:md-<name>`.

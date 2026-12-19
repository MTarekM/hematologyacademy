# Payload receipt ledger

Two states per payload, each naming WHO recorded it and WHEN. RECEIVED means a file with that sha is
in the handover directory. FOLDED means a read-back from the built chunk finds every one of its ids.
A publish refuses when a payload another lane recorded as gated is in neither state.

| payload sha | what | gated by | received | folded |
|---|---|---|---|---|
| 7463170f | s2ck-msk-4008/4009/4010 | writer lane, 19 Dec 10:50 | NEVER - stopped with main, never reached this directory | never |
| ba9fdf3e | s2ck-msk-4008/4009/4010, re-headed for z946 | writer lane, 19 Dec (re-gated) | main, 19 Dec 11:02; file /downloads/s2ck-msk-4008-4010-rows-v205-z946-2026-12-19-6d00be8a.json, 14,544 B, sha256 verified ba9fdf3e | FOLDED 19 Dec 11:02 by the deploy lane into s2data-e13dc97e348d2b9a.js |

## ba9fdf3e, checked on arrival 19 Dec 11:02 (deploy lane)

  bytes 14,544, sha256 ba9fdf3e (matches the sha it was announced with)
  rows 3: s2ck-msk-4008, s2ck-msk-4009, s2ck-msk-4010, chapter Musculoskeletal, step 2CK, 23 fields
  each row carries option_notes as a five-entry list
  header names served_file s2data-1dd61ca4ebfab210.js, served_sha256 1dd61ca4..., served_bytes
  8,073,387, served_rows 2,977, base_build z946, store 112295a9 - which is the chunk in force
  row shas as held: 4008 0aa157822ae9, 4009 bd627043d33d, 4010 e716374e9954
  the served chunk does not contain any of the three ids: 72 msk rows, ids s2ck-msk-1..72

EXPECTED AFTER THE FOLD: the built chunk reads Musculoskeletal 75 and the three ids are present. The
SERVED chunk will still read 72, because nothing may be pushed - the fold is local until a word comes.

## 7463170f

Superseded and must never be folded, even if it turns up. It is kept as the record of a payload that
was gated and never delivered.

## FOLDED, 19 Dec 11:02, deploy lane

  built chunk  s2data-e13dc97e348d2b9a.js, 8,085,984 B, sha256 e13dc97e348d2b9a...
  base         s2data-1dd61ca4ebfab210.js, 2,977 rows, Musculoskeletal 72
  built        2,980 rows, Musculoskeletal 75
  the three ids present: s2ck-msk-4008, -4009, -4010
  every base row preserved in its original order, the three appended at the end
  index.html NOT re-pointed: the chunk sits in the tree unreferenced, so nothing is served from it

TWO THINGS THIS BUILD NEEDS BEFORE IT CAN PUBLISH, both of which the fold deliberately did not touch:
  1. THE PACK IS NOT REPACKED. c:ug-items still holds 4,902 rows and does not contain the three, so
     the plaintext half now holds three rows the encrypted half lacks. That is the exact divergence
     todo 01M9QY13JC8EH463BXNTSXVN3R exists to end, so the pack must be rebuilt with these rows in
     the same build - not the old behaviour of writing only the plaintext.
  2. THE BANK BLOCK IS STALE. It still reads rows 2977 in front of a 2,980-row array. The writer
     refuses to regenerate it while the chunk holds ids the pack does not, which is correct: the
     block and the pack have to move together.

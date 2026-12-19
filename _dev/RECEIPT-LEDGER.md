# Payload receipt ledger

Two states per payload, each naming WHO recorded it and WHEN. RECEIVED means a file with that sha is
in the handover directory. FOLDED means a read-back from the built chunk finds every one of its ids.
A publish refuses when a payload another lane recorded as gated is in neither state.

| payload sha | what | gated by | received | folded |
|---|---|---|---|---|
| 7463170f | s2ck-msk-4008/4009/4010 | writer lane, 19 Dec 10:50 | NEVER - stopped with main, never reached this directory | never |
| ba9fdf3e | s2ck-msk-4008/4009/4010, re-headed for z946 | writer lane, 19 Dec (re-gated) | main, 19 Dec 11:02, forwarded to the lane; file /downloads/s2ck-msk-4008-4010-rows-v205-z946-2026-12-19-6d00be8a.json, 14,544 B, sha256 verified ba9fdf3e | PENDING |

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

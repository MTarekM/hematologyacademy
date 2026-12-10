
## Known divergence: 20 live lectures differ from payload-42-lectures-content-2026-12-09

Decision 2026-12-09: the live versions stay. A lecture a student reads today is not replaced by a draft we cannot date.

payload-42-lectures-content-2026-12-09.json.gz, decompressed 60,258,182 bytes, sha256 30b17a30db8d0a2479ca38d93a699f24af52fcd8fec946fa9830cd993d7c299e.

| key | fields that differ | local bytes | live bytes | local sec/chk/refs | live sec/chk/refs |
| --- | --- | --- | --- | --- | --- |
| mcl | sections | 58535 | 58519 | 8/10/18 | 8/10/18 |
| sickle | check, objectives, props, sections | 54939 | 54911 | 12/8/16 | 12/8/16 |
| transfusion | check, current, props, refs, sections | 58244 | 55059 | 12/8/19 | 12/8/17 |
| myeloma | check, props, sections | 56858 | 56727 | 12/8/17 | 12/8/17 |
| aa | check, current, props, sections | 52277 | 52243 | 12/8/16 | 12/8/16 |
| iron | current | 32315 | 32314 | 9/8/8 | 9/8/8 |
| conditioning | check, objectives, sections | 57788 | 57690 | 12/9/18 | 12/9/18 |
| cord | check, props, sections | 64328 | 63950 | 12/9/21 | 12/9/21 |
| aml | check, sections | 60348 | 60261 | 12/6/18 | 12/6/18 |
| gsource | current | 35045 | 35044 | 12/10/17 | 12/10/17 |
| all | check, sections | 61385 | 61227 | 10/11/13 | 10/11/13 |
| cll | check, props, sections | 49379 | 49280 | 10/11/13 | 10/11/13 |
| cml | check | 46800 | 46782 | 10/11/13 | 10/11/13 |
| mds | check, sections | 47081 | 46991 | 10/11/13 | 10/11/13 |
| mpn | check, sections | 45447 | 45312 | 10/11/13 | 10/11/13 |
| hcl | check, sections | 37047 | 36984 | 10/11/12 | 10/11/12 |
| mzl | check, sections | 35555 | 35543 | 10/11/12 | 10/11/12 |
| ptcl | check, sections | 39895 | 39888 | 10/11/12 | 10/11/12 |
| wm | check, sections | 38046 | 38021 | 10/11/12 | 10/11/12 |
| b12folate | check | 42358 | 42323 | 10/11/12 | 10/11/12 |

transfusion is the first to settle: 19 refs in the local build against 17 live is a content difference, not a copy-edit. The other nineteen differ by 16 to 378 bytes.

## Chunk naming rule (10 Dec 2026)

The entry chunk and the app chunk import each other, so a plain content hash cannot
close the cycle. The rule, which is what the original Vite build did:

  a chunk's name is the hash of its bytes with the cyclic import name replaced by the
  placeholder ./__ENTRY__.js

The entry's name is the plain hash of its bytes, because the app's name is fixed by
the time the entry is written. Any readback that compares a chunk name to a byte hash
must apply the same substitution first, or it reports a correct file as wrong.

Tools: /tmp/build/fix_cycle.py performs the rename. graph_check must apply the rule.

NAMED JOB, not done: move the shared vendor exports into the app chunk so the app no
longer imports the entry at all. That removes the cycle and the need for this special
case. It is a real rebuild, not a patch.

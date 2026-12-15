# Ten Worden edition prints, published as md-<key> entries

Each print is its own catalogue entry, keyed `md-<key>`, which is the pattern `md-pv`, `md-et` and
`md-rdd` already use. The entry's download control resolves `<record key>.pdf` and `<record key>.pptx`,
so `md-follicular` resolves `md-follicular.pdf` directly and nothing is shadowed by, or from, a bare name.
Downloads are left undeclared, as on the three existing md- entries.

## The five that sit beside an existing entry

These five topics already had a catalogue entry under another key. That entry keeps its record, its
title and its lecture, untouched. The edition is a separate entry, not a second download on the
lecture, because the download control takes the record's own key: attaching md-<key> to an entry
whose bare file exists would leave the edition unreachable.

**Two texts on one topic. The record is not derived from the print and the print is not the record's
source.** A student who reads one and downloads the other gets a different edition of the same
subject, not the same text in another format.

| edition entry | live entry | edition words / sections | live words / sections | shared section titles |
| --- | --- | --- | --- | --- |
| md-follicular | fl | 3,190 / 6 | 6,833 / 8 | 0 |
| md-thalassemia | thalassaemia | 3,487 / 6 | 3,869 / 10 | 0 |
| md-histiocytosis | histiocytes | 3,687 / 6 | 4,386 / 10 | 0 |
| md-donor-selection | gsource | 4,378 / 6 | 3,710 / 12 | 0 |
| md-tcell-lymphoma | ctcl | 4,163 / 6 | 3,710 / 10 | 0 |

## The five with no near-topic entry

| entry | group / subgroup | sections |
| --- | --- | --- |
| md-bleeding-workup | Adult haematology / Classical | 6 |
| md-hemostasis | Adult haematology / Classical | 6 |
| md-hla-typing | Adult haematology / Transplant | 6 |
| md-hus | Adult haematology / Classical | 6 |
| md-targeted-al | Adult haematology / Malignant | 6 |

Word counts above are prose read from the served record's sections, not a count over serialised JSON.

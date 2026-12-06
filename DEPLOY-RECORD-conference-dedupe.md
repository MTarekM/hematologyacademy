# Deploy record: conference packs deduplicated, low-resource split from cautionary

Build: ugx-2026-12-06t
App chunk: App-af4a396e.js
Entry: index-5d620939.js

Data layer (the payload itself, not the view)

The five 2026 conference packs were rewritten so each abstract is stored once. Records were grouped by
title normalised to lower case with punctuation and spacing collapsed, then one record was kept per group,
choosing the richest record in the group (most populated fields, and a flagged record over an unflagged one).
The same abstract submitted under two ids (ASH 2431 and ASH2431, Tandem S148 and T185) collapses to one.

  ASH 2026     5,685 -> 4,034
  EHA 2026     3,723 -> 2,730
  EBMT 2026    1,354 ->   922
  SOHO 2026    1,138 ->   805
  Tandem 2026    754 ->   593
  total       12,654 -> 9,084

No abstract was dropped where the full text differed: where two records shared a title and both had a body
in the ASH full-text map, both were kept. There were none, so no abstract was kept twice.

The index entries in the payload now carry counts that match the packs: n (records), lr (records flagged
low-resource, lr = 1), ca (records flagged cautionary, lr = 2), ab (records with full text).
ASH also drops from 5,520 to 1,994 "abstracts with full text", because 5,520 counted stored bodies, not records.

View layer

The single "Low-Resource Only" control that kept lr = 1 or lr = 2 is now two controls, "Low-Resource" (lr = 1)
and "Cautionary" (lr = 2), each filtering on the stored lr value, with its own count. "All" counts the
deduplicated total. The area chips count with the same filter.

Coach facts

The coach line called the cautionary count "clinical abstracts" and the low-resource count "late-breaking".
It now reads "low-resource" and "cautionary", using the same numbers the page shows.

Other

The console line that printed the first four characters of the content key on every open is removed.
ASH Image Bank credit links are labelled "ASH Image Bank page (ASH login required)" because the link
redirects to ASH single sign-on. A favicon.ico is added and linked from index.html.

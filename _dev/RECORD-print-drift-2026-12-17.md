# Record: how many served lecture prints differ from what their record now renders

Dated 17 December 2026, measured against build z893 from the origin: 433 records from the class l pack,
433 served prints fetched, decrypted and read with pdftotext. Nothing rendered, nothing published.

## Why

carttox's record already begins its captions "Table 1." while the served print shows "Figure: Table 1.", so the
print was made from an older version of the record. agvhd's print carries none of the two characters its record now
carries. The question is therefore not parity with the 432 but whether each print still says what its lecture says.

## Method

Every body unit of a record - each section lead, each p block, each key and trap item, each summary line, and the
cover's props, objectives and provenance paragraph - is normalised to lowercase alphanumerics and its first 60
characters are looked for in the print's text. Sixty characters survives the renderer's own truncation (leads at
190, bullets at 240), so a unit that is absent is absent from the print, not merely clipped.

## Numbers, populations named

| class | records | what it means |
|---|---|---|
| no difference found | 391 of 433 | every body unit of the record appears in the print |
| cover wording differs only | 20 of 433 | only the cover's props, objectives or provenance paragraph is absent |
| take-away list differs only | 13 of 433 | only summary lines are absent; body text matches |
| substance: body text missing | 9 of 433 | at least one lead, p, key or trap unit is absent from the print |

### The 9 substance records, with the units missing

- `mastocytosis` 149 of 152 units missing (cover.current, cover.objectives, cover.props, key, lead, p, summary, trap)
- `mpn` 134 of 135 units missing (cover.current, cover.objectives, cover.props, key, lead, p, summary, trap)
- `pnh` 116 of 116 units missing (cover.current, cover.objectives, cover.props, key, lead, p, summary, trap)
- `haplo` 90 of 90 units missing (cover.current, cover.objectives, cover.props, lead, p, summary)
- `survivorship` 50 of 108 units missing (lead, p, summary)
- `neutropenia` 41 of 114 units missing (cover.current, key, lead, p, summary)
- `paedtransfusion` 36 of 124 units missing (cover.current, p, summary)
- `paediatric-itp` 24 of 131 units missing (cover.current, cover.objectives, key, lead, p, trap)
- `eosinophilia` 2 of 66 units missing (cover.props, p)

The first four are wholesale: their prints carry "Review lecture exported 4 December 2026" and an older page
structure, so they are older-format prints of their own lectures rather than a print of some other lecture.
The rest are partial drift: a print made before later text was added to its record.

### Take-away-only records (13)

`vwd`, `vod`, `paediatricscd`, `hdfn`, `hctintro`, `tatma`, `methb`, `oncologicalemergencies`, `mobilisation`, `supportive`, `pulmonary`, `viral`, `maintenance`

### Cover-wording-only records (20)

`paediatricthalassaemia`, `paediatricredcell`, `hctinfection`, `mixingstudies`, `paediatricanaemia`, `paediatricredcellmarrow`, `paediatrichsct`, `paediatrichsctcourse`, `paediatricbleeding`, `paediatricthrombosis`, `paediatricscid-cid`, `paediatric-pid-entry`, `paediatric-transfusion-reactions`, `paediatric-haemoglobinvariants`, `paediatricerythrocytosis`, `paediatric-iut`, `paediatric-marrowfailure-genes-2`, `paediatrichistiocytoses`, `paediatricmdsjmmlcml`, `antiinfectives`

## What this does not establish

That the 391 are correct. It establishes that none of their body text is missing from the print. A sentence
edited inside a section, where the print carries the older wording, would show as a unit present in the print and
absent from the record - the reverse direction - and that is not measured here.


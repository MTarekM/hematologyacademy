# The served guideline prints cannot be reproduced from the builder we hold

Measured 15 December 2026 at z693, from served bytes.

## What made the two prints in question

| artefact | bytes | pages | Producer | CreationDate |
| --- | --- | --- | --- | --- |
| dl:gl-aml.pdf | 33,533 | 13 | ReportLab PDF Library | D:20220101050000+00'00' |
| dl:gl-apl.pdf | 26,239 | 10 | ReportLab PDF Library | D:20220101050000+00'00' |
| house rebuild of gl-aml | 1,070,775 | 12 | Qt 5.15.3 / wkhtmltopdf 0.12.6 | the real build time |

The fixed 2022-01-01T05:00:00Z stamp is the signature: it is the same on every ReportLab print
in the estate, so it identifies a builder and not a build. The house builder stamps a real time.

## It is the corpus, not two files

All 89 served `dl:gl-*.pdf` prints were opened and their producer read:

- 88 ReportLab, all carrying D:20220101050000+00'00'
- 1 Qt 5.15.3: `dl:gl-cold-agglutinin.pdf`, 750,524 B, 9 pages - the document produced at 15:31
  on 15 December and given a door at z691. The newest arrival is the one in the other house style.

The `dl:md-*.pdf` prints are a third story. Of the first 40: 23 PDFKit, 11 Qt 5.15.3,
6 ReportLab. Three builders in one estate and nothing in the tree says which is canonical.

## The house builder is not the one

`mkprint-2026-12-12-canonical-d65b8fbb.py` (sha256 d65b8fbb...) runs in this box - wkhtmltopdf
0.12.6, reportlab 3.6.8, pypdf - and built gl-aml from its served record without error. The
output is a different document:

| | served | rebuilt |
| --- | --- | --- |
| pages | 13 | 12 |
| words | 5,934 | 5,790 |
| bytes | 33,533 | 1,070,775 |
| "SECTION" headings | 0 | 14 |
| images | 0 | 0 |

## The content still matches the record

Fragment by fragment against the served record: gl-aml 197 of 199 present, gl-apl 145 of 153.
The differences are typographic, not editorial:

- the record writes "10 × 10⁹/L" with a superscript character and the print renders "10 × 10^9/L";
- a sentence that appears cut at a page break ("...with a hypomethylating agent and venetoclax, or a"
  at the foot of page 1) is not cut: its remainder is in the document once, continuing after the
  break, and pdftotext put the page footer between the halves.

So the prints are UNREPRODUCIBLE, not STALE. Those are different claims and only the first is measured.

## Where the builder is

Nowhere reachable. No script in this box renders with ReportLab (mkprint uses it only to stamp a
head and footer onto a wkhtmltopdf page). Drive holds ten mkprint files, every one the wkhtmltopdf
builder and its superseded variants, and nothing named for a ReportLab guideline print. The PDFs
themselves name a library, not a program. The builder is not reconstructed here: a rebuilt one
would produce a third artefact nobody has audited.

## What this means for any wording change

A note edited in the record cannot reach the print or the deck without a rebuild, and a rebuild by
the house builder would re-flow the document (one page shorter, section numbering appearing where a
student currently sees none). That is a new print, not a wording change. Any note change on a
guideline page is therefore blocked on the builder question, not on the wording.

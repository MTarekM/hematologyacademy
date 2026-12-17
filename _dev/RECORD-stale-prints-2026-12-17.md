# Record: how many served lecture prints still match their own record

Dated 17 December 2026, measured against build z893 from the origin: the 433 records in the class l pack
(parts 8822b36e4d03d2e1.bin + c9e2e5a523b9b57f.bin) and the 433 prints in their dl: parts, each fetched,
decrypted and read with pdftotext. Nothing rendered, nothing changed.

## Why this was measured

agvhd's served print contains ZERO occurrences of 景 and 背, and its current record carries one of each. So a
print can predate its own record's text: the PDF a student downloads then says something the record no longer
says, or omits something it now says. That is worse than an orphan (a served file nothing reaches), because a
stale print is reachable and wrong.

## Method

For every record: normalise its title and section titles to lowercase alphanumerics, then ask whether each
section title's first 40 characters appears in the print's text, and whether the title itself appears with
whitespace removed (the cover sets the title with letter-spacing, so "H E M A T O L O G Y" style runs would
defeat a plain comparison).

## Numbers (populations named)

- prints measured: 433 of 433 records; every record has a print
- agrees on section titles AND title: 201 of 433
- section titles all or mostly present but the title string not found: 228 of 433. Only one of those 228
  (hctintro) is also missing the first three words of its title, so this class is a title-wording or
  title-formatting difference, not a content difference, and the test cannot separate the two further.
- NO current section title appears in the print: 4 of 433 - mpn (0/10), mastocytosis (0/11), pnh (0/10),
  haplo (0/10). All four prints carry the line "Review lecture exported 4 December 2026" and an older page
  structure with a subtitle line, and all four are the right lecture by subject. So these four are older-format
  prints of their own lectures, made before the current section structure.

## What this does not establish

That the 228 are correct. It establishes only that their section structure matches; a sentence edited inside a
section would not be caught. Catching that needs the print's text compared sentence by sentence against the
record, which the truncation in the renderer (leads clipped at 190, bullets at 240) makes unreliable as a
straight diff.

## The four, with their served sizes

  mpn           dl:md-mpn.pdf          and its deck, both served
  mastocytosis  dl:md-mastocytosis.pdf
  pnh           dl:md-pnh.pdf
  haplo         dl:md-haplo.pdf

Re-rendering them is blocked by the same thing that blocks the 95: no renderer in the estate reproduces the
served prints, so a re-render would replace an older-format print with a differently-formatted one.

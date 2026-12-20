# The citation rule

A page's stored text is not a title. A reader that cannot parse a citation must fail
loudly rather than fall back to the first line of the document it holds.

Every citation is written from the source's own bibliographic fields: the book or site,
the section, the locator, the licence, the URL. Never from the text of the page as it was
fetched.

## Why this is written down

On 14 December 2026 a 574-row repair was delivered on the MRCP pharmacology bank. The
page store holds the whole fetched document, navigation and consent banner included, and
the citation had been derived by taking the first line of that document as the title.
Four page layouts produced four prefixes across 583 rows on 112 pages.

The rule that produced it was never committed to the repository. A scan of every `.py`
and `.js` in the tree on 14 December (311 non-data files, 0 fetch errors) found no
first-line title derivation anywhere: no `splitlines()[0]`, no `.split('\n')[0]`, no
`partition('\n')`, no `indexOf('\n')`, no first-line identifier, and no title assigned
within 40 characters of a newline split. The only newline splitting in the tree parses
tool output or a markdown list.

A pipeline property that lives only in someone's habit gets reinvented. This one was.

## What is enforced

`check_citation_shape-v1-2026-12-14.py` screens the served Step 1 and Step 2 CK banks at
head, resolved from `index.html`, over every field a citation can ride (`source`,
`source_page`, `page`, `source_book`, `tag`, `topic`). Two screens:

- **prefix**: the value begins with a known page-layout prefix ("Bookshelf", "An official
  website of the United States government", "Skip to main content"), or with a navigation
  opener that stands in for a layout nobody has seen yet.
- **shape**: the value looks like page text whatever it begins with: it carries a newline,
  it carries a run of navigation vocabulary, or it is more than 800 characters with no URL.

It prints both directions every run: a planted fixture must fail, and the live banks must
pass. A miss in either direction exits non-zero, so a clean line means something.

Measured on the served bytes at head on 14 December: zero in both banks, on both screens.
The guard's value is prospective.

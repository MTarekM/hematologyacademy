# Atlas paging: the shape, as approved 19 December 2026

For the source lane. No chunk patched, nothing queued, nothing near the publish that is holding.
Amended by main at 10:59: composites get their width in a tap-opened viewer, never in the grid.

## 1. Paging and the count

The viewer keeps the array it already holds and renders a window over it. Page size 10. A sentinel
element after the grid; an IntersectionObserver with a 600 px bottom rootMargin appends the next ten
and re-arms; when shown reaches the array's length the sentinel is removed and the footer reads "end
of set". Without IntersectionObserver, a "Show the next ten" button appends through the same path.

The count lives in the viewer header, one element: "Showing 20 of 214 · Bain 3". Total is
array.length of the array the viewer maps over, so count and set cannot disagree, and no number is
typed into a string, a comment or a config. Total is the SET, not the rendered cards: a count that
climbs as you scroll tells the student nothing about where they are.

## 2. The first ten, and how it is measured

Primary acceptance test, because it cannot pass while the defect is present: THE FIRST WINDOW ISSUES
EXACTLY TEN IMAGE REQUESTS. Not eleven, not the whole book.

Secondary, the numbers to hold to: first image painted within 400 ms of the atlas view mounting, all
ten painted within 1.5 s, on Chrome Fast 3G (1.6 Mbps down, 750 kbps up, 300 ms RTT) with 4x CPU
throttling, timed from opening the atlas rather than from page load - and the same two numbers
measured on the served site, not only on the gate. Measured with resource timing (max responseEnd
minus the view-open stamp) plus a paint check that the tenth thumbnail is painted, not merely
requested. The measured numbers go into the build record with the profile named.

Page two is not prefetched until page one has painted, and not prefetched at all under saveData.

## 3. Composites: the width rule lives in the viewer, not the grid

AS AMENDED: the grid serves every image at the standard width, composites included. A composite
opens a full-resolution viewer on tap - one image, on demand - carrying the count and the panel chip
into it. A nine-panel figure at 6,300 px in a ten-per-page grid would be a multi-megabyte thumbnail
and would blow the first-ten budget on exactly the pages a student is browsing.

The rule applies to what the student sees when they open it: served width scales with panel count so
every panel keeps at least 700 px - a single panel keeps 1100 px, four panels 2,800 px or more, nine
panels 6,300 px or more - and nothing is upscaled past the source file's native width. Where the
source cannot give 700 px per panel, the VIEWER carries one line saying panel detail is below the
legibility threshold. It does not go in the grid, where every image is a thumbnail and the line
would be noise on nine cards in ten.

Panel counts come from a census first and the viewer follows the census. The viewer change does not
land before the census does, or the rule is applied to a population nobody has counted.

Binding until the viewer changes, and recorded in the caption lane's rules file as well as here: no
composite report carries a nucleolar count or a chromatin-texture claim.

## 4. Panel labels at render

Where a card's title carries a panel reference, print it with the image as a caption chip, exactly
as the title writes it - "Image A", "1(b)", "Figure 2" - never normalised or renumbered. Images and
keys untouched, nothing recombined, no card retired.

The population is 13 cards: 60855, 60856, 1818, 1819, 1820, 64984, 65646, 65647, 62128, 62130,
65799, 65800, 64985. PROVISIONAL, and the data says so: the list carries "provisional": true and the
name of the pass that produced it, because the pass searched titles only and the defect that started
this was an option referring to a panel the image does not carry. When the option-text pass reports,
the list grows by data, not by a code change.

64012 is excepted in words, not by a pattern: "q(34;11.2)" is a chromosome coordinate, not a figure
number. A regex matching digits in brackets will always find it.

## 5. What does not change, and how that is guaranteed

Membership and order come from the array the viewer already reads; paging slices it and never sorts,
filters or de-duplicates. Three checks:

  a. Build time: the served image list for each book - name, order, count - captured before and
     compared after, on the list itself and not on a count.
  b. Render time: open the atlas, append to the end, and assert the rendered id sequence equals the
     source array exactly - same length, same order, no duplicate, no omission. This is the test that
     catches a paging bug which drops the eleventh item and that a count-only test would pass.
  c. The width rule changes which file an image key resolves to, never which images exist: one image
     per card after the change as before, asserted rather than assumed.

Nothing in this shape writes to the packs, the keys or the card records. The files that change are
the viewer's render path; any new width derivatives are added beside the existing files, originals
retained.

# The app chunk rename series, z855 to z920

Measured from the commits, not remembered: for each commit, `git show <c>:index.html`, take the entry
from the ha-entry meta, `git show <c>:<entry>`, take the single `app-*.js` it names. Each row is checked
for a single match rather than a first pick.

## The series

    z855-z863   entry index-11b8708e   app-ef8aa0b4
    z864        entry index-6ab211ee   app-5848373f   renamed at d58e3d86 - the shell rebuild
    z865-z878   unchanged
    z879        entry index-eb4c0ab8   app-5719c820   renamed at d94df738 - "being written" -> "Loading"
    z880-z887   unchanged
    z888        entry index-a0d9bfda   app-0446b21d   renamed at 697489a4
    z889-z918   unchanged
    z919        entry index-177acb67   app-13b508a3   renamed at 08afd2f6 - answer coercion + two plates removed
    z920        unchanged

Two renames in the 78 commits from z886 to z920 (z888 and z919). The other 76 commits changed the bank,
the records, the registry or the page without touching the app chunk.

## What a rename costs a returning student

Transfer sizes measured from the origin with Accept-Encoding: gzip, not computed:

    app-13b508a3.js   15,204,658 B plain -> 3,863,303 B transferred   (0.254)
    app-5719c820.js   15,206,375 B plain -> 3,863,718 B transferred   (0.254)
    app-0446b21d.js   15,206,672 B plain -> ~3,863,900 B transferred  (estimated, see below)

The old chunk is no longer served (it was deleted in 88601cb), so its transfer size is estimated from its
committed bytes: gzip -9 locally gives 3,755,411 B, and the same method on app-5719c820.js gives
3,755,267 B against 3,863,718 B actually served - the origin compresses 2.9% less well than Python's
level 9. Applying that factor: about 3,863,900 B.

So each app-chunk rename costs a returning student about 3.86 MB of transfer, and it costs every
first-time visitor the same bytes on top of the entry (26,510 B gzipped).

For comparison, a bank-only publish costs the Step 1 chunk: 19,216,856 B plain -> 5,386,691 B
transferred. The app chunk is smaller than the bank chunk, which is why a code change is the cheaper
kind of publish per student, and why the app chunk not renaming on a bank publish is what makes the
cold open a one-time cost.

## Still owed, and blocked

The timed cold-start on a phone-like profile. It has been asked for repeatedly and has never been done:
it needs a browser session on a phone profile. Until it exists there is no target start time and no way
to say what 3.86 MB costs in seconds on the connection a student actually has.

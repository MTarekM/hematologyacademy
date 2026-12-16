# The loader comment's transfer figure: where it came from

Committed with the first FOLD4 group. The comment itself shipped in z753 (commit 7691cdf).

The defer-loader comment in `index.html` used to say the two banks come to 7,148,592 B
compressed. That figure was zlib level 9 applied to each bank separately and then added.

This host serves gzip at level 5. Measured on the wire on 16 December 2026, against the served
files with `Accept-Encoding: gzip`:

- `step1-2293864da24e2ed8.js` 5,258,247 B
- `s2data-e08978ab.js` 2,058,039 B
- together 7,316,286 B

The old figure understated the transfer by 167,694 B. It is not brotli: a `br` request comes back
with no content-encoding at all.

The replacement wording in the page is the deploy lane's, not the app lane's. The app lane's
replacement text lived in `/downloads/LOADER-COMMENT-FIX-2026-12-16.md`, which was gone from
`/downloads` by the time the publish ran, so the deploy lane measured the numbers again from the
served bytes and wrote the sentence around them. The numbers are measured; the phrasing is the
deploy lane's.

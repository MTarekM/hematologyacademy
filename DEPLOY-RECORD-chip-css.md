# Deploy record: chip overflow fixed at the stylesheet, not inline

Parent commit: 65c618f
This commit: build id ugx-2026-12-06g, stamped 2026-12-06T15:57:38Z

## What changed
The tree chips carry a class (ugtree-chip) and a rule in the site stylesheet, so the fix lives in CSS rather than in inline styles.

.ugtree-chip{flex:0 1 auto;min-width:0;max-width:100%;white-space:normal;overflow-wrap:anywhere;text-align:left}

Files that differ from the parent:
- added assets/App-c94d76e3.js (rebuilt app chunk, chips carry the class)
- deleted assets/App-ca69423a.js
- added assets/index-38111f83.js (new entry chunk)
- modified assets/index-440ed53e.js (fallback copy of the new entry)
- modified assets/index-CuE59WOq.css (the .ugtree-chip rule appended)
- modified entries.json, build.json, index.html (entry reference and build stamp)

No payload chunk changed.

## Proof at 390 wide
Measured in a 390x844 viewport on a local copy of this exact tree, Microbiology open: window.innerWidth 390, document.documentElement.scrollWidth 390, body.scrollWidth 390 (no horizontal scroll), every chip's right edge <= 346, and the "Bacterial infections (26)" chip has clientWidth 155 and scrollWidth 155, so its text is not clipped. The earlier apparent cut was the floating round button sitting over that chip at that scroll position, not the chip overflowing; the render attached puts the row mid-viewport so the label is fully visible.

## Rollback
Revert this commit.

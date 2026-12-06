# Deploy record: build v, regressions from the conference dedupe

Build: ugx-2026-12-06v

Data
- The ASH full-text pack is rebuilt to match the deduplicated ASH record set: one key per record id, 5,520 keys -> 4,000, and 4,000 of the 4,034 ASH records resolve to a full-text entry. The index `ab` field now equals that 4,000.
- EHA PS1930 was the same abstract stored twice with the title in different case. The two records are merged to one; EHA goes 2,730 -> 2,729.
- Tandem S544 and T202 each carried two different abstracts under one id, so one of each pair could never be opened. The second record of each pair now has its own id (S544B, T202B). Tandem stays at 593 records. No id in any of the five packs is now shared by two different titles.

Code
- The ASH Image Bank credit is plain text, not a link. The old link redirected to ASH single sign-on, so it was a dead end. Nothing else in the app links to a login wall: ASH abstract pages (onlineprogram.hematology.org) return 200, PMC and HaemBase return 200, Nature redirects through its cookie check to the article, ePosterOnline blocks curl as a bot but opens in a browser.

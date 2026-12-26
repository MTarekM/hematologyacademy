# Bank additions: MRCP and USMLE Step 1

Original questions written to bring the MRCP and Step 1 banks up to the size and subject spread of the
two reference banks in the owner's Drive (MRCP 23,731 questions; Q-Arena Step 1 17,486). No question is
taken from those banks; they set the target only.

- `rows/<batch>.json` - one file per batch, the record of every added row (what gets sealed later).
- `build.py add <batch> <authoring.json>...` - converts authoring items, shuffles options by id, numbers ids.
- `build.py emit` - writes `bank-add-<h>.js` (data + Step 1 push) and `bank-add-loader-<h>.js`
  (wraps `window.__getConf` so "mrcp-items" = sealed base + additions) and wires both into index.html.
  Then run `python3 -I _dev/offline/bump.py <next build>`.

Served open by the owner's choice (26 Dec 2026) until the target is reached; then both banks are sealed.
Each batch spreads across every short subject in proportion to its gap, MRCP and Step 1 together.

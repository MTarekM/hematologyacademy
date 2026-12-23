# Conference key updates and essay questions (build z1058)

What it is: a panel under the Area chips of Conference Updates. Per disease area it lists key 2026 updates
(diagnosis, classification, prognosis, treatment efficacy and safety) and essay questions with model answers,
each point linked to the abstract it comes from.

Files served: conf-updates-<sha16>.js (wired in index.html) and conf-updates-data-<sha16>.json (fetched by it).
Neither touches the App chunk.

Source of the text: content_malignant.py, content_transplant.py, content_classical.py. Written only from the
screened abstract rows in MTarekM/hematologyacademy-source data/academy-conf-2026-12-05.json.gz (the live
conference packs are encrypted and were not readable). Area keys equal the app's `a` field.

Rebuild: `python3 build.py <path>/academy-conf-2026-12-05.json.gz` from this folder writes conf-updates-data.json
and prints any number in the text that does not appear in its cited abstracts (must print nothing).
Then hash: data name = first 16 hex of sha256; put it in conf-updates.js for __DATA_FILE__; hash the result for
the script name; point index.html at it and add both names to keep-list.txt.

Test: `node test-run.mjs <conf-updates-*.js> <conf-updates-data-*.json>` (fake DOM; checks mount, all 15 tabs,
model answers, Area-chip follow, hide/show, removal).

Not checked: a signed-in render on the live site.

## v2 (build z1059)
Diseases come from the app's own lists (the 49-chapter map and the disease clause map in the App chunk), regrouped
into 52 entities under Transplant, Malignant and Classical (entities.py). build2.py maps every screened abstract to
its diseases by title, scores it (phase 3, randomised, late-breaking, phase 2, size, meta-analysis), keeps every
phase 3, randomised and late-breaking abstract plus the strongest others per section, and writes
conf-updates-data-v2.json. Run: python3 build2.py <academy-conf-2026-12-05.json.gz>. Panel: conf-updates-v2.js.
Test: node test-run-v2.mjs conf-updates-db81e2d22cd4da6d.js conf-updates-data-404ab893b61135ff.json

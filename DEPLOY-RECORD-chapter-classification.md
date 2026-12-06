# Deploy record: the 170 classified, sixteen chapters, no Other

Parent commit: 4e837ba
This commit: build id ugx-2026-12-06h, stamped 2026-12-06T16:18:23Z

## What changed
Every one of the 450 Step 1 items now carries a First Aid chapter. The 170 items that were under Other were classified by item id in step1-firstaid-chapters-170-49b40db2.csv and stamped with the chapter number and label, so the tree rebuilds from the data. Musculoskeletal and Skin and Connective Tissue are merged into one chapter (chapter 11, fifth of the organ systems) in data/step1-firstaid-chapters.json, not by relabelling items; the organ systems renumber to 7-16 and the book is sixteen chapters.

Files that differ from the parent:
- added assets/App-e3a2c49e.js; deleted assets/App-c94d76e3.js
- added assets/index-c3df63c6.js; deleted assets/index-38111f83.js
- modified assets/index-440ed53e.js (fallback copy of the new entry)
- modified entries.json, build.json, index.html (entry reference and stamp)

No CSS and no payload chunk changed.

## Distribution (items per chapter)
SECTION II, 335: Biochemistry 17, Immunology 67, Microbiology 183, Pathology 34, Pharmacology 22, Public Health Sciences 12.
SECTION III, 115: Cardiovascular 18, Endocrine 9, Gastrointestinal 1, Hematology and Oncology 37, Musculoskeletal, Skin and Connective Tissue 20, Neurology and Special Senses 9, Psychiatry 14, Renal 3, Respiratory 4.
Reproductive has no items and is not rendered. Other: 0, so the chip is gone.

## Rollback
Revert this commit.

# dev

## Next structural jobs

### Progress should belong to the question, not to a position

A student's saved block answer is stored against the item's `n`, a number the packer assigned by position. Until 9 December 2026 every rebuild reassigned it: comparing the 8 December chunk with the 9 December chunk, **3,560 of 3,590 ids that exist in both carried a different n**. Every stored block session from before such a rebuild therefore pointed at different questions, silently, and nothing reported an error because nothing was wrong by any measure the site could take.

The stop-gap is in place: `dev/step1-id-n-map.json` freezes n per id for all 3,630 served ids, the build assigns n from it, new ids take the next numbers after the highest, and the build refuses to write a chunk that renumbers an existing id (exit 3).

The repair, not yet built: store the item's bank id in the saved answer and read progress back by id, so progress survives any rebuild. Small change to the write, small change to the read. Until then the position is the identity, so the position must not move.

The lesson, in one sentence: the site was storing a student's answer against a position in a list rather than against the question, so every rebuild silently re-pointed their answers at different questions, and nothing reported an error because nothing was wrong by any measure the site could take. A fix that makes the client detect the move treats the symptom; a fix that stops the move is the repair.

## gate.js

Browser-free startup gate for the app.

Why it exists: the site serves a sign-in gate to everyone, and the App chunk is only imported after unlock, once the payload has been decrypted into `window.__D`. An anonymous page load therefore never loads the App chunk at all, and will report a site healthy while every signed-in user is broken. This gate loads the App chunk the way a signed-in user does: payload in `window.__D`, chunk imported as an ES module with a stub DOM, then the real lecture index builder, the word counter (`Cl`) and the figure builder (`wl`) are run over real lecture data.

Run it before pushing, on the chunk about to deploy and the plaintext payload:

    node dev/gate.js --chunk assets/App-xxxxxxxx.js --lectures payload.json

or, with a build directory holding `App-*.js`, `index-*.js` and `lectures.json`:

    node dev/gate.js --build z63

`--lectures` accepts a bare array, `{"LECTURES": [...]}`, or the whole payload object.

Exit codes:

- 0 pass
- 1 the index builder threw: do not push
- 2 the gate could not find its anchors in the chunk: it fails closed, so this is a block too, and it means the gate needs updating

What it does not cover: the lecture render components are React components and cannot be called outside a render, so hook-time crashes inside them, and anything behind a click, are outside the gate. A pass means the startup crash class is gone, not that the app is perfect.

This copy is the source of truth. Working copies elsewhere are convenience.

## mrcp-panel.js

Panel gate for the MRCP screen and its three subtabs.

Why it exists: PACES used to render unconditionally at the top of the MRCP panel, above the Part 1 / Part 2 selector, so it read as its own section rather than as a third subtab. z64 moved it behind the third subtab and z65 renamed the sidebar source label to match. A source-level search cannot tell whether the panel still renders in that order, so this gate extracts the chunk's own `MrcpPanel` function by brace matching and runs it in a stub hook runtime against the real payload.

Run it the same way as the startup gate:

    node dev/mrcp-panel.js --chunk assets/App-xxxxxxxx.js --lectures payload.json

What it asserts:

- A10 exactly one PacesPanel render in the chunk, and it sits behind the `part==='paces'` ternary
- A11 the subtab row caption is `MRCP`, and no `MRCP parts` caption is left
- A12 the part filter and the p1/p2 counts are untouched, plus a p3 count of the PACES pages
- A13 the MrcpPanel body extracts cleanly by brace matching
- A14 the sidebar MRCP source label names the same three tabs
- B1 to B5, behavioural: the default subtab shows the bank flow and no PacesPanel; the three subtabs read Part 1, Part 2, PACES; the PACES subtab shows the panel and hides the bank flow; Part 2 restores it; the PACES label carries the payload's page count

Exit codes: 0 pass, 1 fail, 2 missing arguments.

Run against the z63 chunk it fails eight of ten lines, which is the point: a test that passes on the build before the change proves nothing.

What it does not cover: no React render happens. The stub runtime supports `useState` and `useEffect` only, so a crash inside a child component, such as PacesPanel's own body or the question card, is outside this gate. The startup gate covers the index builder; neither replaces a check on a real screen.

This copy is the source of truth. Working copies elsewhere are convenience.

## Deploy notes, learned the hard way

- A path in a message is a name, not a delivery. A file that exists in one sandbox and is named in another has not travelled; attach it, or it does not exist for the reader.
- A chapter file with fewer ids than served is a deploy that removes content. Count the ids a build would drop and print them, or refuse; a count against served catches this, a count against a file never will.
- An exclusion is not a repair. An item held out of a deploy for a defect is an item with a defect that is still there when someone finally includes it.
- Served is the baseline, not a file. A dump whose part has been retired is a STALE BASELINE: its numbers can still be true of the content, but the comparison is no longer reproducible and must not be quoted as if it were. dev/served_vs_branch_census.py prints the dump sha, the part and, with --live, marks a retired baseline.
- Expect an option-order divergence between any chapter file and the served chunk: the same options in a different order with the answer index moved to match. It is a property of how the served chunk was built. Two namespaces showed it tonight (legacy 350 items, ugA 294). Do not apply options or answer from such a file.
- When a diff count moves after a deliberate change, split it into intended changes and unintended ones before reporting the number. A number that mixes a fix with a divergence cannot be acted on: the ugA count went from seven to nine only because two items were renamed on purpose.
- A chapter file is not the site. An id in a file is a claim about what should be served; the served chunk is the only evidence of what is. Every duplicate count, id count and "we have N items" statement in this bank is checked against the chunk before it is believed. Four times in one night a file was believed about the site: a premise about 30 duplicated rep items, an organ systems count, a ugA slot that said awaiting-file while 334 items were served, and a manifest that said 198 where 334 were served.
- Never leave a chapter file empty. An empty chapter file is the fewer-ids-than-served fault at its maximum: the manifest reads 0, a build reports the chapter as absent, and the first person to trust it either restores the duplicates or concludes the chapter does not exist. A chapter with no content of its own still holds its ids and its served content.
- A change file must state the snapshot it was cut from and that snapshot's hash. A change file whose snapshot is older than the served chunk is refused, not reviewed. A diff is not evidence of intent: cut a change file against a bank older than the served chunk and every difference looks like a plausible correction, because each one is a real value from a real earlier version. Two Step 2 CK files were withdrawn on 9 December for exactly this. The pulmonary narration cut changed 15 stems, and 14 of the 15 carried the z130 bank's numbers while the served chunk said something else; the GI age and sex batch mixed restored ages with older values in the same stem. Check the base with a hash carried in the file, never with the file's own name or date. A description in a covering message is not provenance, however plainly it states a source: only the hash carried inside the file counts. On 8 December two change files were described to this repo as cut from the live v13 stems; they had been cut from z130, which was already older than live when the description was written, and the description was repeated onward without a hash to check it against.
- Every gate in this repo checks whether an item is sound; none checks whether a chapter is. Twenty-five new MSK items were all keyed A inside a chapter whose first seventy run 14/14/14/14/14, and no gate said a word, because each item was defensible on its own. dev/ug_add.py prints the key distribution per chapter for the incoming file and for every served chapter; read it before any chapter add. A chapter whose keys sit on one letter is a defect of the chapter even when every item passes alone. The served spreads for comparison: Dermatology 100/23/22/24/21 and Neurology 81/56/46/62/57 are the two most skewed, Pediatrics 28/28/28/28/28 the flattest.
- Fixing a skewed chapter is a permutation, not a rewrite: move the correct option to another position and carry every option's text and its note with it, so the item says exactly what it said and only the letter changes. The Step 3 writer did that on 22 items and both the ratio and the pairing classes still passed. Never fix a spread by rewriting stems or options.
- A repair that replaces a whole field can delete something the field was carrying. At z186 the twelve EM explanations were replaced with the owner's repaired text, and that text did not carry the objective line the served items had, so the repair removed a sentence the writers put there on purpose. The decision to replace the whole field was main's, given on the strength of a report from this agent that said twelve explanations changed and did not say what the replacement dropped; the record should carry both halves. When a patch sets a whole string, diff the old string against the new one and report what disappeared, not only what changed: the z186 guard checked that twelve explanations changed and nothing else, which was true and useless. Restored at z191 by prefixing each item's own objective phrase, recovered from the served text before z186, and nothing else in those explanations moved. The durable fix is in the working file, /downloads/usmle-step2ck-items-writing-w3-v1.json, which itself carried the unlabelled form on those twelve and would reproduce it on any re-run.
- The objective label is a chapter convention, not a bank rule. In usmle-step2ck-items-writing-w3-v1.json (2,629 rows) eight chapters label most items (Psychiatry 203 of 317, Gastrointestinal 215 of 275, Neurology 215 of 275, Pulmonary 216 of 275, Selected Topics in Emergency Medicine 172 of 220, Dermatology 105 of 165, Epidemiology 76 of 146, Infectious Disease 1 of 60) and nine label none at all (Cardiovascular, Pediatrics, Gynecology, Obstetrics, Endocrinology, Ethics and Legal Issues, Hematology/Oncology, Musculoskeletal, Renal/Genitourinary). Zero rows in the file open lowercase. Do not read a missing label in one of the nine as a defect, and do not add labels across a chapter to match another chapter.
- An id can mean two different questions. s2ck-em-40 is served as a delayed neuropsychiatric syndrome after carbon monoxide poisoning, and the writing file carries an acute barbecue carbon monoxide question under the same id; neither text appears under any other id in the other source. Publishing that file would swap a live question for a different one with nothing in either file looking wrong. Reconcile by question, not by id alone, before any re-run of a working file.
- The twelve lowercase openings were in the file, not in any pipeline: usmle-step2ck-items-writing-w3-v1.json carried them unlabelled and every step downstream copies that file. The search for an upstream transform that stripped the label was a search for something that did not exist, and the next person will assume the same thing, so: before looking for a transform, check whether the source already says what the output says.

- s2ck-em-40 carried two different carbon monoxide questions under one id. The live item keeps the id; the file's question was renumbered to s2ck-em-226, the next free id in the schema owner's map (work/step2ck-id-map.json, next_free 226), verified absent from the served part and from every row of the file before the rename. Record: /downloads/em-id-remap-2026-12-09.json. The file now reads 2,629 rows, 2,629 unique ids, 220 EM rows.
- A downloaded copy is not the master. usmle-step2ck-items-writing-w3-v1.json sat in /downloads at 2,629 rows and the Drive file it came from was replaced the next morning at 2,128 rows; an edit made to the copy and reported as "the file now carries it" described a local file, not the source. Before saying a working file carries something, read the Drive metadata for that id and compare size and modified time with the copy in hand.
- No build reads a Step 2 CK working file. There is no Step 2 CK assembly script in this repo: every Step 2 CK change is an id-based patch against the part the site serves (dev/ug_delta.py and dev/ug_add.py fetch meta.json, download the part it names, check it against its own hash, decrypt, patch by id, re-encrypt). The working banks (writing-w3-v1, writing-bank-w2-v1) are scratch, nothing reconciles them with the live chunk, and a chapter that exists in only one of them is unmaintained while looking fine.

## Known defects in the tooling

- **dev/ug_add.py key-spread table groups by chapter name, not by step.** A Step 3 add into a chapter that also exists in Step 2 CK is reported as one bucket: the 22 Step 3 Musculoskeletal items were printed merged with the 60 Step 2 CK ones as "82 items". The table is a report and not a gate, so nothing was blocked, but the number it prints for such a chapter is a number about the tool and not about the bank. Symptom to look for: a per-chapter count that is larger than the items the run added plus the items that chapter holds in the step being changed. Not fixed yet; the fix is to key the grouping on (step, chapter).

- A vignette batch is assembled from three kinds of artifact and each id's source must be recorded. On 9 December the 56 unserved Cardiology vignettes came from vignette-cardio-3-r2.json (S3-03-201, 202, 203), vignette-cardio-8.json (208) and one individual file per id for 210 to 261; the per-id map is /downloads/vignette-cardio-56-provenance-2026-12-09.json. Neither pack was used. The names lie in both directions: vignette-cardio-61.json holds vignette number 61, not sixty-one vignettes, and vignette-cardio-3-r2.json holds three, not one. Open the file before believing the name, and record the source file per id, because the next reader cannot recover it from the set. Two further notes for that batch: S3-03-201 is identical in the 8 December pack and in the 9 December r2, so for that one id the age of the source made no difference, while 202 and 203 differ between the same two artifacts on stem, options, distractors, explanation and option_notes. And three copies sitting in /downloads (vignette-cardio-8-cf4b1928.json, "vignette-cardio-10 (1).json", "vignette-cardio-61 (1).json") exist nowhere on Drive; they were excluded by reading only the plain vignette-cardio-<number>.json form plus the r2 file, and a reader who finds them should not treat them as part of the set.

- A spread check cannot see a fixed-period key cycle, so check the served sequence for one. Measured on the served Step 3 items in display order, 9 December, the cycles are 47 items across two chapters: Cardiology 20 consecutive items reading ABCDE four times (S3-3-091 to S3-3-110, chapter positions 61 to 80, every one carrying member=None while its neighbours carry member=ug-step3-batch1), Ethics and Statistics 14 items (S3-06-009 to S3-06-022, keys CDEABCDEABCDEA) and Ethics and Statistics 13 more (S3-06-041 to S3-06-053, keys DEABCDEABCDEA). Ethics positions 61 to 68 read BCDEBCDE, eight items at period 4, which may be chance. Every other Step 3 chapter tops out at 4 to 7 same-period matches. The deployed chapter file step3-ch3-cardio-105-v26.json carries the same cycle over 35 items (S3-3-096 to S3-3-130); where an id exists in both, served and file agree on the key in all 80 cases, so this is a live defect and not a file-against-served divergence. The repair is a permutation, never a rewrite. Measuring this is easy to get wrong by one period: a chain of r matches starting at index i spans items i-p+1 to i+1, not i to i+r, and reporting the raw match indices made the first version of this entry call 14 items ten and miss a whole block.
- The served Step 3 set is seven chapters, not eight: Ambulatory Medicine, Cardiology, Emergency Medicine, Endocrinology, Ethics and Statistics, Gastroenterology and Obstetrics. There is no served Neurology chapter at all, which is why no served key sequence can be compared with a ch13 neurology file; the twenty-five items keyed A were an incoming Musculoskeletal batch that was held, not published.

## Spec: a returning student lands where they were, still signed in

Two faults, one fix each, both in the app chunk (the source is not reachable; see BUNDLE-PATCHES.md).

1. Position. The app keeps the current page in React state and writes nothing to the URL (no pushState, no replaceState, no hash write anywhere in the entry or the App chunk). Any document reload starts the student at the gate and then the bank home. The fix writes the current position into the address and reads it back on load. The address has to carry the position the student was actually at, not the section they started in: if they were on question 34 of a block with 12 answered, coming back must put them on question 34 with those 12 still answered, not on the block's first question. A hash that only restores a chapter is the failure mode this spec exists to prevent.
2. Session. The unlock fetches the content key with the session token and maps a 401 to signed_out, which the gate renders as "Your sign-in has expired. Sign in with Google again." and the Google round trip returns to the site root, which is why a re-sign also loses the page. The fix refreshes when the stored session is at or near expiry before that call, and on a 401 refreshes once and retries before the sign-in message is ever shown. auth-js 2.120.0 already refreshes on visibilitychange when autoRefreshToken is on, so the missing piece is the retry on 401, not a foreground refresh.
Do not add a second supabase client to do this from outside the bundle: refresh tokens rotate, and a client that refreshes a session the app also holds in memory makes the app's next refresh fail, which produces the sign-out it was meant to prevent.

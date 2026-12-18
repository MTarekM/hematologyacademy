# The answer field: twelve sites default a bad value to index 0, and two of them are bank loops

Ordered by main on 17 December 2026 at 21:45; scope settled at 21:46 as two bank loops, then widened
to three sites at 21:47 when the view model was named. Not a build that night. This note is committed
with the change it describes.

## What the served app chunk does (assets/app-0446b21d.js, 15,196,221 B, at z915)

The MRCP deck builder coerces and drops:

    O=(ee,fe,_)=>{let pe=G(ee&&ee.options); if(pe.length<2)return null;
                  let j=Number(ee&&ee.answer);
                  if(!isFinite(j)||j<0||j>=pe.length)return null; ...}

The Step 1 bank loop does not:

    (window.__UGDATA||[]).forEach(o=>{t.push({id:o.id, ak:o.ak, q:{... answer:typeof o.answer=="number"?o.answer:0, ...}})})

A row whose answer is not a number therefore renders with option A marked correct and the page looks
normal: a plausible wrong answer instead of a refusal.

## The twelve sites, all of them

The pattern `answer: typeof X.answer=="number" ? X.answer : 0` appears twelve times. In source order:

   1. function Cn(a)        captures a row's ORIGINAL values for the owner-override diff (a.__ovOrig).
                            A default here affects what an override is compared against, not what renders.
   2. Morphology atlas, grouped (oi / "Morphology atlas" labels)
   3. Morphology atlas, grouped, for(let t of ir)   - Blood Cells Atlas plates
   4. Morphology atlas, grouped, for(let i of a)    - the same grouping for a third plate set
   5. function oa(a)        THE PACK-ROW VIEW MODEL (pack: true), which the deck and the MRCP tab
                            render every question through. Its input IS fold-written: it takes pack and
                            deck rows after the builders have shaped them. - changed
   6. fp().forEach          owner uploads
   7. tr.forEach            Clinical Hematology Atlas (book 6)
   8. ir.forEach            Blood Cells Atlas (book 9)
   9. Xn.forEach            Bain lymphoid atlas (book 10)
  10. Zn.forEach            Bain myeloid atlas (book 11)
  11. (window.__UGDATA||[]).forEach   THE STEP 1 BANK LOOP  - changed
  12. (window.__S2DATA||[]).forEach   THE STEP 2 CK BANK LOOP - changed

## Scope, decided by main: three sites change, nine keep the default

Sites 5, 11 and 12 change: coerce with Number(), and drop the row when the result is not finite or is
out of range for its options, rather than defaulting to index 0.

Site 5 was in the first draft of this note among the ten left alone, on the argument that the builders
upstream already drop a bad answer. That argument was rejected, and rightly: it makes one component's
safety depend on another component staying correct, which is the dependency this estate spent the day
removing. oa() is the view model a student's question renders through, so it is the exact path a bad
row would take to the page, and it must refuse on its own.

The other nine - Cn(a), the three grouped morphology-atlas builders, fp() owner uploads, and the
Clinical Hematology Atlas, Blood Cells Atlas, Bain lymphoid and Bain myeloid loops - keep the default
because their input is local data that no fold writes. They carry the same hazard and are listed here
so that a future reader does not have to rediscover them: if any of those sources ever becomes
fold-written, or a pack starts feeding them, each one is the same plausible-wrong-answer bug.

## Measured on the served bytes, 17 December, before the change

    step1  (__UGDATA, 5,871 rows)  answer is an int on every row - 0 bad
    s2data (__S2DATA, 2,977 rows)  answer is an int on every row - 0 bad
    mrcp   (c:mrcp-items, 8,236)   answer is a STRING on 238 rows, values '0' to '4'
                                   (MRCP1-CARD-302, MRCP1-CARD-304, MRCP1-STAT-383 and 235 more)

Nothing is wrong on the site today. The 238 MRCP rows are the proof that the data can arrive as a
string, and the MRCP path already handles it; the Step 1 and Step 2 CK paths would have marked A.

## How the change is verified

Three cases, each shown to DROP the row rather than render with A marked correct, with the rest of the
section still rendering:

  1. a planted STRING answer in a copy of the Step 1 chunk, through the __UGDATA loop;
  2. a planted OUT-OF-RANGE answer (99 on a five-option row), through the same loop;
  3. a planted bad answer that reaches oa() WITHOUT passing a builder that drops it - its input arrives
     after the builders rather than through them, so the two cases above do not exercise it. Feed oa()
     the row directly and confirm it drops rather than rendering A.

Then remove the planted rows and read the served build back to show the real row counts. A test that
only proves the happy path proves nothing here.

## The same build carries a second payload: 21 doubled-label rows

Ordered by main at 22:10 on 17 December. step1-DIST-LABEL-21rows-v1-2026-12-17-a80d2bc6.json,
82,006 B, sha256 a80d2bc6a6f825b36ffa887ec4e269b16efa856b5d21fa6b80c69e5f5cbd1fb3, 21 rows, all
overwrites. Gated on n149 as PASSED PARTIAL, exit 0, 0 fail rows - the verdict is the gate's own words
and goes into the receipt verbatim, PARTIAL included.

The pipeline lane holds the file and hands it over; it is not in the worktree yet. When it arrives:
verify its sha against the one above before reading a single row, then fold it with the same writer as
the 57-row repair, `_dev/fold_step1_replace57_2026-12-17.py --expect-replacements 21`. That writer
refuses a payload whose ids are not all served, whose digests do not reproduce, whose replacement set
is not the number named, and whose rows are identical to the ones they replace - so a v1 payload of a
different shape fails loudly rather than half-folding.

Nothing else rides on that publish.

## Third change in the same publish: the meta tags get their own lines

Ordered by main at 22:59 on 17 December, after a witness read the z916 index and reported that "line 2,
the inline startup-error script" had changed. It had not: a character-level diff of the two builds shows
exactly one change, index 966, '5' to '6', inside name="ha-build" content="z915" -> "z916", and the
inline script is byte-identical at 870 characters.

The cause is layout. The ha-build and ha-entry meta tags sit on the same physical line as the inline
boot script - a 1,098-character line - so every publish reads, to any line-based comparison, as a boot
script edit. The thing you most want to see unchanged is welded to the thing that changes every build.

The change: put the ha-build and ha-entry meta tags on their own lines, nothing else about the page
touched. Then a label bump shows up as a one-line diff forever after.

How to verify it: diff the built index.html against the z916 one and confirm the only differences are
the label value and the line break that separates the metas from the script; then confirm the served
page's boot script is still byte-identical to z916's, and that check_preloads and the bootmap guard
still pass (the bootmap guard reads the ha-entry meta, so it is the one that would notice a mistake
here).

When it lands, main relays to the witness lane: this lane can only message its parent, so the note
about the baseline is main's to pass on.

## Fourth change: the registry's bank field names the chunk the page loads

Ordered by main at 23:07 on 17 December, from the served monitor. Measured from the origin at 23:07:

  page chunk        step1-7e7e322b991ba070.js
  registry file     registry-fb75ac41aff97d65.js
  registry ug.bank  step1-4434a98ac2016eca.js   <- the z913 chunk
  items             5,871, agreeing with the chunk

So the counts are right and the bank name is two builds stale. Inert today - the app never reads that
field, for either .bank or ["bank"] - but it is a record naming a chunk the page does not serve, which
is the class this week has been about.

HOW IT HAPPENED, because the fix depends on it: derive_registry_2026-12-12.py takes the bank name from
index.html at generation time, so at z914 it was correct. The registry was not regenerated at z915, on
the reasoning that the counts had not moved - true of the counts, false of the bank name, which records
a chunk name that changes whenever the chunk does.

THE FIX, both halves:
  1. check_registry.py asserts banks.ug.bank equals the step1 chunk index.html names, and refuses when
     it differs or when the field is absent. That is what makes the mistake impossible to leave behind:
     the check runs in the pre-push hook, so a chunk that moves without its registry re-derived stops
     the push.
  2. The generator keeps deriving the field from the chunk index.html names - it already does - and the
     next publish regenerates the registry because the 21-row fold moves the chunk anyway. From then on
     every fold that renames the chunk must re-derive the registry or it cannot be pushed.

Prove it: run the new check against the tree as it stands and show it refusing with the two names; then
after the re-derive, show it passing with both naming the same chunk.

## What happened when it shipped, 18 December

All four items went up, in two builds rather than one because the app chunk was blocked for an hour.

z918 carried the 21-row doubled-label fold, the meta tags on their own lines and the registry re-derive.
z919 carried the coercion at the three sites and the removal of two morphology plates that the image-key
gate refused; z920 scrubbed those two frames out of the L13 pack bytes and deleted the superseded part.

Two corrections to this note, both measured:
- the inline boot script is 887 characters as compared here (the element from `<script>` to `</script>`),
  not 870. The byte-identity is the claim that matters and it held; the length in the paragraph above
  was measured on a different span.
- the split did not break the bootmap guard, but it did break `_dev/stamp_build_meta.py`, whose regex
  required the meta tag to be preceded by `>`. It failed loudly instead of writing nothing, and the
  lookbehind now accepts `>` or a line start. Any tool that reads the page by position rather than by
  content will have the same fault after this change.

The coercion's verification was executed, not reasoned: 23 checks in node against code lifted verbatim
from the patched bundle, including the case this note did not anticipate - `Number(null)` is 0 and
`Number("")` is 0, so a plain coercion turns an absent answer into option A. The patch tests the raw
value's type before coercing.

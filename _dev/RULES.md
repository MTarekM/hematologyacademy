# Rules that came out of a failure

Each rule here was learned by getting it wrong once, and each names the failure so a later
reader can tell whether the rule still applies to what they are doing.

## When a check compares identifiers, say whether it compares the whole value or a prefix

Both comparisons are legitimate and they fail differently, so a check that does not say which
one it uses cannot be reviewed.

- **Whole value.** Set membership. `s1-neu-19` and `s1-neu-19001` are different items. This is
  what an append guard needs: a prefix test on 2026-12-13 would have called three new Step 1
  rows a collision with a served row from an older numbering scheme, and refused a clean
  append. Set membership let them through, and the near miss was worth naming because the
  guard could so easily have been written the other way.
- **Prefix, deliberately.** A family or shape test. `ak` values are grouped by their first
  character with the rest collapsed (`q…`, `a…`), and the Step 2 CK lane separates two
  same-size candidate files by whether the `ak` begins `q` or `nr`. That is a prefix rule, and
  it is only sound because the prefix is what carries the meaning.

The two rules collided twice on one evening from opposite directions. The Step 1 append was
saved by whole-value comparison; the Step 2 CK duplicate was resolved by prefix comparison.
Neither check was wrong. Both were unreviewable until someone said which one it was.

## A rule that passes the past and refuses the future is the worst failure a gate has

The `ak` gate's third draft normalised each `ak` character by character. It accepted every
`ak` the pack already held and refused every new one, because the pack contains 321 distinct
character patterns among its `q`-hashes, so a fresh hash matches none of them. It would have
blocked all new Step 2 CK work while looking healthy on the existing population.

The fix is a family rule rather than a pattern rule: the first character literal, every later
run of lowercase letters and digits collapsed to one token. Its controls are the point - the
pack audits clean, a fresh `q`-hash passes, and the lane's original `nr<sha>` form is refused
with the row named. A control that cannot fail is worse than no check.

## Two candidates with the same size are not the same file

Two Step 2 CK payloads, same four ids, same 9,797 bytes, different bytes: the difference was
the `ak` format after a re-key. Compare the `ak` prefix, not the size.

## A rename is a content change to a field you did not open

The Step 2 CK `distractors` field keys its notes by the option text. Lengthening a distractor
renamed the option and orphaned its note, and the alignment check caught it as MISSING 110 to
111. If you rename an option, rename the note key in the same edit.

## Old payloads stay at the origin, and the manifest says why each one is there

`step1-5f7be5fd.js` was named by nothing served and looked like dead weight. It is the live
Step 1 payload for z454 through z459, so deleting it would break forward-rollback for six
builds. The manifest line must print every payload present at the origin and mark which one the
entry loads and which are rollback targets: one live and one way back is a design, not a fault.

## A fold receipt states what the publish does NOT establish

Every gate in this project is an identity or shape gate. A green publish says the rows are unique,
present, correctly named and contained. It says nothing about whether an option note denies a drug
its role, whether an explanation argues its own case, or whether the medicine is right. Those
belong to the authoring lane's own guard and to a clinical reader, neither of which is in the
publish path.

So every fold receipt carries the limit in its own line:

    identity and containment verified; content rules owned by the authoring lane, clinical
    correctness not checked.

A receipt that states its own limits is worth more than a longer one that stays silent about them,
because the silence reads as coverage.

## A number in a receipt comes from the artefact that shipped

A lane reported option lengths that were real when it printed them, then rebuilt and delivered
after a final edit pass, then wrote the report from the earlier print and called it read from the
delivered file. The read was honest and stale, and the sentence describing it was false. It looked
checked, which is worse than an obvious error.

The test for every number in a receipt: did it come from the artefact that shipped, or from a
working copy of it? If it came from before the publish, say which artefact it describes and
re-derive it from the served bytes after the publish, and report the served value separately. If
the two ever differ, the served one is the receipt and the difference is the finding.

## Verify a pack correction against the served bytes, not your own copy of them

The Step 3 correction on 14 December was cut by a lane that could not decrypt the target pack, so
its payload carried before-values and the consumer enforced them row by row against the served
bytes. That is the shape to copy. Two rows the deploy-side scan missed were found only because the
check read the shipped part rather than the patch or a local copy of it: a scan of the options and
the note labels could not see a single word changed inside a note body.

So: a correction to a pack is verified by decrypting the served part and comparing its values to
the payload's before-values, and by reading the served part again after the publish for the
after-values. A local mirror, a working copy or the payload's own account of itself is a lead, not
a verification.

## A pack's decrypted mirror is regenerated in the same commit as the pack it mirrors

The Step 3 rows exist only inside the encrypted pack, so the plaintext mirror under `_dev/` is the
only surface any audit lane can read. On 14 December a repack shipped without regenerating it and
the audit lane was left reading a mirror that had become a 404, unable to check the pack a student
was reading at that moment.

So: any commit that changes `c:ug-items` regenerates `_dev/step3-mirror-<new-bin-sha16>.json` in
the same commit. If a fold has to ship without it, the receipt names the missing mirror as a known
blind spot on that publish. Both rules were added to this file alongside z535, by the commit whose subject begins "RULES.md: verify a pack correction".

## Exempt the removal, assert the removal happened

The archived-page check exists so that no served item teaches guidance its source has replaced. A
row being removed teaches nothing, so the check firing on the removal refuses the one operation that
fixes the fault. That is what happened to `s1-end-1198` on 14 December: a correct fact, duplicated
by a stronger keeper on a withdrawn page, could not leave the bank by any route through the gate.

So a payload carrying `disposition: retire` and `exclude_from_cut: true`, with its keeper named, is
exempt from the archived-page check. The exemption is paired with an assertion or it becomes a way
to keep a bad row served by labelling it: after the fold the id must be ABSENT from the served
chunk. If it is still served, the exemption is void and the finding stands.

Exempt the removal, assert the removal happened. Two halves, neither valid alone.

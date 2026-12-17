# Record: the row `status` field is not read by the app

Dated 17 December 2026. Measured from the served bytes, not from a working file: app chunk
`assets/app-5848373f.js` (15,206,393 B), Step 1 chunk `step1-7d6f197d86105ee1.js` (19,031,312 B) at the
time of the read, Step 2 CK chunk `s2data-b2ef04bccade1568.js` (8,073,344 B), and the two encrypted packs
decrypted from the origin.

## What the banks carry

| population | rows | rows carrying a status field | values |
|---|---|---|---|
| Step 1 chunk `step1-7d6f197d86105ee1.js` | 5,814 | 742 | unreviewed 436, new 181, draft 125 |
| Step 2 CK chunk `s2data-b2ef04bccade1568.js` | 2,977 | 6 | draft 6 |
| ug-items pack, step 2CK rows | 2,977 | 6 | draft 6 |
| ug-items pack, step 3 rows | 1,925 | 0 | no status field on these rows |
| ug-items pack, step 1 rows (legacy duplicates) | 23 | 0 | no status field on these rows |
| mrcp-items pack, part 1 | 5,732 | 0 | no status field on these rows |
| mrcp-items pack, part 2 | 2,485 | 0 | no status field on these rows |

The six Step 2 CK drafts are `s2ck-eth-4001`, `s2ck-eth-4002`, `s2ck-eth-4004`, `s2ck-en-4005`,
`s2ck-en-4006`, `s2ck-en-4007`. The Step 1 states are 436 `unreviewed` (`s1-legacy-*`), 181 `new`
(`s1-w9-*`) and 125 `draft` (`s1-bio-3003`, `s1-msk-3003` and others).

## What the app does with it

**Nothing. There is no comparison on the row `status` field anywhere in the served app chunk.** Every row
in the array renders.

The 26 occurrences of `status` that have an operator within 60 characters belong to four other subjects,
none of them a bank row:

- AI job state: `if(A.data&&A.data.status!=="pending"){if(A.data.status==="done")return{ans:String(A.data.answer)`
- owner access codes: `["approved","declined","rejected","denied"].includes(String(M.status||"").toLowerCase())`
- saved-answer record migration: `if(a.v===2)return{rec:{...},status:"v2"}` and `F.status==="unmapped"`
- the admin console's question list (see the distinction below)

The tabs filter on step and on nothing else:

    it("ug-items").then(P=>(P||[]).filter(E=>E.step===(a===1?"2CK":"3")))

and the MRCP tab loads its part whole: `__bankLoad("mrcp",()=>it("mrcp-items"))` with no filter.

The Step 1 rows enter the app through the flat index built from the chunk, whose field map carries no
status key at all:

    (window.__UGDATA||[]).forEach(o=>{t.push({id:o.id,ak:o.ak,q:{n:o.n,topic:o.topic,stem:o.stem,
      ask:o.ask,options:o.options,answer:...},sec:"ug",grp:o.grp,ch:o.ch,morph:!1,extra:null})})

A row whose status is `draft` is mapped exactly like a row with no status field.

## The distinction that must not be lost

`admin_questions` is a different table on a different surface, and `published`/`draft` there is a
different field from the bank rows' `status`:

    children:T.status==="published"?"Published":T.status==="retired"?"Retired":"Draft"
    ...status:D.publish?"published":"draft"}   // written into admin_questions by the authoring console

Nothing in the 742 Step 1 rows is an admin draft, and nothing in `admin_questions` reaches a served bank
without a fold. A later reader must not read the 742 as admin drafts.

## The other filters, checked rather than assumed

Every row-hiding control on the page starts open:

- supplied/generated: `[k,S]=(0,d.useState)("both")`
- case/short: `[R,V]=(0,d.useState)("all")`
- chapter grouping buckets an unlabelled row into `Unfiled` rather than dropping it: `(P.chapter||"Unfiled")`
- the lists paginate at 30 per page (`pa=30`, `.slice(V*pa,V*pa+pa)`) rather than truncating
- the `derived`/`hold` filters in the chunk (`filter(a=>!a.derived)`, `filter(a=>!a.hold)`) belong to the
  CH and ASH chapter definitions, which the USMLE tabs do not read

## What this record does not settle

What `unreviewed`, `new` and `draft` mean in the writer's schema is a writer-lane question and is not
answered here. The finding is only that no gate reads the field: a field nothing reads cannot be wrong,
which is why 742 rows have sat in three states for as long as they have. If status is meant to gate
anything, the gate has to live where rows are built, because a render-time check on a field the render
path never maps is not a gate.

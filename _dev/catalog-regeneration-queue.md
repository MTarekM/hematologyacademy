# Catalog regeneration: queued work, not started

Recorded 14 Dec 2026 at the parent's decision (06:18). Status: queued, nothing regenerated, nothing
deployed. This note exists so the next run reads the conditions as written rather than remembered.

## What the work is

The morphology ASH cards are gated by the app's own compiled catalog, inlined in the served chunk as
the literal array `io`: 3,544 ids with fields `id`, `t` (title), `a` (authors), `c` (categories),
`p` (paragraph). A pool row becomes a card only if its id is in `io`, because the builder
`__poolExtraRaw` does `new Map(io.map(o=>[o.id,o]))` and then `if(!r)return`.

Measured against the image bank lane's eligible list: 5,504 rows, of which 2,930 have an id in `io`
and 2,574 do not. Of the 649 ash report keys served in z483, 302 reach a card and 347 sit on rows
`io` excludes, so those 347 cannot render. That is the gain on offer: up to 2,574 more cardable rows
and up to 347 reports lighting up.

## Conditions, all four

1. **Coverage first.** It happens when ASH coverage of the 2,930 cardable rows is far enough along
   that the marginal rows matter more than the risk.
2. **Per-id source check.** An id goes in only if the image page answers with a title. The count of
   ids that did not answer is reported with the change, not silently dropped.
3. **Gain proved, not assumed.** Card count per pack and reachability of the 649 served keys are
   measured before and after, from served bytes.
4. **Never at the end of a context.**

## What it would take, measured

- The `io` literal is 2,441,457 characters of the 11,081,055-byte chunk, so this is a byte patch of
  about a fifth of the file.
- Row shape is `id`, `t`, `a`, `c`, `p`. All four non-id fields are on the public image page,
  `https://imagebank.hematology.org/image/<id>`; the image itself is `getimagebyid/<id>`.
- Deploy path is the ordinary one: the chunk name is the first 16 hex of its own sha256, so a patched
  chunk is a new file, which needs a new entry, a new index.html reference, a `sw.js` BUILD bump, a
  `version.json` bump, and the image-key gate on the way in.
- There is no generator to edit. `BUNDLE-PATCHES.md` records that the app source is not reachable and
  that every change to the running app since 6 December is a byte patch to the built chunk. A
  regenerated catalog therefore survives only until the next chunk arrives from outside.

## The other side of the same work: 455 catalog ids with no pool row

`io` holds 3,544 ids; the app's pool holds 5,839 distinct ids; 455 catalog ids have no pool row.

- 225 of the 455 appear in the payload only inside `morph/ashindex`.
- 230 appear nowhere in the payload at all.
- Three of the 230 answered live at source on 14 Dec, with real titles:
  - 10062, "Alkaline and acid gel electrophoresis and HPLC patterns for a patient with SC disease and
    SS disease"
  - 1234, "CLL - 1."
  - 1302, "Bone marrow germinal center - 1."

So they are images the pool has no question for, not dead catalog entries: rows the pool should have
and does not. Same piece of work from the other side.

## Populations used here

- Lane eligible list: 5,504 rows, 5,504 distinct keys, every one of them a real pool row (id and qn
  matching exactly).
- App pool: 6,004 distinct row keys across 60 spreads (`data/imgsbaAsh21`, `data/imgsbaAsh20..1`,
  `data/imgsbaHbh`, `data/imgsba1..38`).
- `io`: 3,544 ids, which produce 3,162 ash cards over 3,089 distinct ids, because 161 ids appear in
  two packs under two different qn values.
- Served ash keys in z483: 649, of which 302 cardable and 347 not.

# Review-key migration (job zero): alias map + read-time pass

## The defect it closes
A review record is stored under the key the app computes for the item when the
student answers: `jt(stem, ask)`. Change a stem or an ask and that item's key
moves, so every stored record for it is orphaned on landing. Nothing in the
served code re-keys a stored record: `Qt(e)` prefers `e.ak` when present and
otherwise derives `jt(stem, ask)`, and no bank row carries `ak` (0 of 5,086).
Tonight's pending text work moves 2,905 keys (2,852 stems, 251 asks, overlap),
so a student's history on those items would silently reset.

## Why ak-on-every-row was dropped
`Qt`'s return value is the lookup key for four served maps, all keyed on the text
hash today: `Ht` (the 16-entry cart-held set, `Zt(e)=!!Ht[Qt(e)]`), `Vt` (781
entries in the served chunk, 5,729 in the map measured earlier, applied in
`en(e)` as `Vt[Qt(e)]`), the server override map (`Ut.map[Qt(e)]`), and the
runtime tag map (`yn[Qt(e)]`). Giving every row an `ak` would have made all four
lookups miss in one build: held-out items reappearing in the carts, served text
updates reverting, every owner override stopping. Deferred as its own build; it
needs the server lane and a config change for `Ut.map`.

## What ships
1. `review-alias-map.json` at the site root: `{v, map:{OLD KEY: ITEM ID}}`,
   append-only, never pruned. Emitted by `dev/review_alias.py` from inside
   `dev/pack_step1_v2.py` before the first payload byte is written.
2. `dev/review_alias.py`: the emitter, with the app's `jt` reproduced exactly
   (5,086 of 5,086 served keys equal; UTF-16 walk, because `charCodeAt` yields
   code units). Refuses on an append-only conflict.
3. The read-time pass, spliced into the served App chunk (three insertions,
   3,279 bytes, no re-serialisation):
   - `useState(Mt)` -> `useState(()=>__migrateStore(Mt()))`
   - `i=It(i,r)` (the Drive merge) -> `i=__migrateStore(It(i,r))`
   - the helpers appended at module scope.
   Removing the three insertions reproduces the original chunk byte for byte.

## Which text the old key is hashed from
The previously served chunk bytes, as the browser received them. Never rendered
text: `en(e)` calls `Qt(e)` before it mutates `stem` and `ask`, so a key derived
from rendered text would produce a map that is structurally sound, plausible, and
wrong for every item `Vt` touches.

## Three states
- map loaded, old key present -> the record moves onto the item's current key.
- map loaded, old key absent -> drop, **but only for text-hash keys** (`^q[0-9a-z]{4,}$`)
  and only when `__ALIAS_DROP` is true.
- map not loaded / fetch failed / parse failed -> touch nothing, retry next load.

## `__ALIAS_DROP` ships false
The pass builds its current-key set from `window.__UGDATA` (5,086 Step 1 items).
The app's pool also draws from `window.__D` (635 references across dozens of data
keys, populated at runtime) and owner uploads, which carry `ak = 'aq'+id`. Atlas
items carry no `ak` and are keyed on `jt(stem,'')`. Those keys are not in
`__UGDATA`, so with drop enabled a loaded map would delete every atlas and upload
record on the first load. Drop stays off until the current-key set is provably
complete; the path is implemented and proven, not activated.

## Proofs (shipped bytes, not a re-implementation)
The harness extracts the appended block from the spliced chunk itself.
- Positive, synthetic: record on an old key migrates onto the current key, answer
  and timestamp intact; unchanged key kept; upload key kept; unmapped text key
  kept while drop is off.
- Negative: map withheld (fetch throws, no cache) -> the store object comes back
  identical, all four keys intact, nothing dropped.
- 304 with a cached map -> migrates from cache.
- No `__UGDATA` -> untouched.
- Drop path, flag on: unmapped text key dropped, upload key still kept.
- Real data: 2,905 records built on the 2,905 real old keys, against the real
  5,086-item new build and the real map -> 2,905 moved, 0 dropped, 0 missing at
  their current key, 0 answers changed, 0 old keys left behind, and 1,000 records
  on ids whose key did not move left untouched.

## Numbers
- keys that move in the pending build: 2,905 of 5,086 served (57.12 per cent);
  the same 2,905 is 74.8 per cent of the 3,882-item swept subset.
- map: 2,905 rows, 77,276 bytes with the `{v,map}` wrapper.
- spliced chunk: 10,971,786 -> 10,975,065 bytes, sha256 3d5c1b84615a5676...;
  original 70b32ee64fd49f39...

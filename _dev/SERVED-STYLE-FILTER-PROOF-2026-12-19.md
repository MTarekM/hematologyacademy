# Stored style filter - served-bytes proof, four parts

Read from the served app chunk, not from source and not from a build in the tree:
`assets/app-DJAKIyx-.js`, 7655542 B, sha256 96290d3e37b11140ea8e753a46efe814ef8f92a6b9a421750ee5daa67dc25c79, imported by the served entry `assets/index-Bz-b-Tc6.js` (82,648 B) as `./app-DJAKIyx-.js`. Static reading of the shipped bytes; no source map exists for this file, so every claim below names the identifier and its byte offset in the served file.

There are TWO stored filter dimensions, identical in shape:
- question style: key `qb-style-filter`, stored value `Kn`, session value `Jn`, effective value `_s()` = `Jn || Kn`, allowed values all | case | short
- show questions (origin): key `qb-origin-filter`, stored value `fs`, session value `bs`, effective value `Pl()` = `bs || fs`, allowed values generated | supplied | both

## 1. The recovery path fires once per tab, and writes nothing

`q1(a){Jn=a, ci.forEach(i=>i())}` at 245,617 and `b6(a){bs=a, ci.forEach(i=>i())}` at 7,389,097. Both set a module-level session variable and notify subscribers. Neither touches localStorage - there is no `setItem` anywhere in either function body.

Effective value is `Jn || Kn` (245,656) and `bs || fs` (7,389,112). So once the session value is set, the stored value is shadowed for the rest of that JS context: the stored filter cannot re-assert itself in the tab, and nothing has to be written to make that true.

Lifetime is the tab: `Jn`/`bs` are module-scope `var`s initialised to "" at module evaluation, so a reload drops them and the stored filter returns. That is the "once per tab" property - the recovery is one click, session-scoped, non-persistent, and it is the only way out of a filter that hides everything. The two buttons are rendered by `dh` (405,808): "Show all styles this session" -> `q1("all")` at 406,237 and "Show both this session" -> `b6("both")` at 406,532.

Honest limit: the button reappears if the user explicitly clicks a style button again in the same tab. That is a deliberate act on a visible control, not the stored value re-asserting.

## 2. The hidden-by sentence is kept

`hh(a,i,o,t)` at 405,466 returns, verbatim from the served bytes at 405,769:

    " 0 shown: " + a.length.toLocaleString() + " hidden by " + r

where `r` is one of three strings, all present: "Question style and Show questions", "Question style", "Show questions" (the last two singular, chosen by which dimension is actually hiding). So a reader who lands on an empty view is told the count, that something is hidden, and which control is hiding it, rather than seeing a bare empty list.

## 3. The stored choice is read, never written by the app

Reads: exactly one per key, both at module evaluation, both validated against a closed set before use:
- `localStorage.getItem(bm)` at 331,201 - `(a==="all"||a==="case"||a==="short") && (Kn=a)`
- `localStorage.getItem(dp)` at 7,446,171 - `(a==="generated"||a==="supplied"||a==="both") && (fs=a)`

Anything else in either key is ignored, so a corrupt or stale value cannot produce a filter the UI has no button for.

Writes: exactly one per key, both inside the explicit setter, both called only from the three visible buttons:
- `localStorage.setItem(bm,a)` at 245,718, inside `Rt(a)` (245,684), called from three buttons at 228,112 / 228,212 / 228,321 ("All styles", "Clinical vignette", "Short stem")
- `localStorage.setItem(dp,a)` at 7,389,207, inside `_t(a)` (7,389,173), called from three buttons at 227,489 / 227,589 / 227,705 ("Both", "HaemAcademy only", "From a source book only")

Every other `setItem` in the chunk was enumerated and named so none can carry these keys: 22 `setItem` calls, 20 distinct key expressions, and the variable-key ones are `It` (drive-ready flag), `_m` (profiles), `k` and `k+".bak"` (ug block and its backup), `z` (blitz score), `i` (`tabank-plan-v1:` + scope), `a+".log"` (run log). `bm` and `dp` appear exactly once each, in the setters above.

So: the app reads the stored choice at load and writes it only when a person clicks a style or origin button. Nothing in the recovery path, the notice, the exam runner or the sync path writes it.

## 4. It fires only on fulfilled-empty

`hh` and `dh` both open with the same guard:

    if(!Array.isArray(a) || i!==0 || a.length===0) return "" / null

`i` is the SHOWN count and `a` is the unfiltered list; both call sites pass them that way - `hh(D,o.length,f,x)` at 1,148,065 and `hh(g,i.length,u,k)` at 7,619,302. So the sentence and the recovery buttons appear only when the list is non-empty (the bank has loaded - fulfilled) and the filtered count is exactly 0 (empty). While data is still loading the list is empty and nothing shows; when rows exist and the filter lets some through, nothing shows either. No notice on a slow load, no notice on a filter that is merely narrow.

## What this does not prove

It is a reading of the served bytes, not a run. It does not exercise the React render or the click, and it does not prove the buttons are visible on every screen that calls `hh`/`dh` - it proves the functions return them and where they are rendered (two call sites, both in a `cf-note` paragraph next to the count line). A live confirmation would be one tab with a stored filter that hides everything; the release gate can do that if a run is wanted.

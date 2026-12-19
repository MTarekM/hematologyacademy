# Route restore and Drive state: what to build next

Written 19 December 2026 by the deploy lane, on main's instruction of 10:44 and 10:45. It is a
specification with the exact code sites, the storage, the failure states and the acceptance tests.
It is not a patch: the app source belongs to the source lane, and a hand-edit to a minified chunk
is the change class that produced z943. Nothing here goes into the publish that is waiting.

## What the app stores today, measured on z944

  ha.lastloc.v1                    {t:"ug", s:<step index>, c:<chapter id>} - the module
                                   browser's last chapter, written in the effect that also rewrites
                                   the hash. Nothing else.
  tabank.profiles.v1[email].home   {view:"browse", page:0, last:"<question id>", seed, at} - the
                                   bank's home view and the last question touched.
  the hash                         #/grp/sub, #/practice, #/ugN/<chapter>. Written on navigation.
                                   On a bare URL the app writes its own default module route, so a
                                   hash present after a return is NOT evidence of a restore.

Not stored anywhere: which tab or panel is open, which lecture is open, the scroll position, and
whether a restore was ever attempted. Three returns on 19 December - from a lecture at y=6000, from
a browse page at y=802, and from a fresh tab - all landed on Home / Start Here at y=0.

## 1. Route restore

ONE KEY, one object, written on every navigation:

  ha.route.v1 = {v:1, at:<ms>, build:"z944",
                 tab:"home"|"src"|"mod"|"tabs"|"test"|"progress"|"conf"|"ug"|"mrcp"|"guide"|"lecture",
                 grp:<group>, sub:<sub>, section:<index>, chapter:<id>,
                 lecture:<lecture key>, q:<question id>, page:<n>}

  ha.route.y.v1 = {at:<ms>, y:<scroll px>}     separate, so scrolling does not rewrite the record

WRITE POINTS - all of them, or the record lies:
  1. every nav handler: onHome, onQbSource, onQbModule, onTabs, onTest, onProgress, onConf, onUg,
     onMr, onGuide. Each already sets its own state; the save goes after the state change.
  2. opening a lecture: lecture key plus the section index it was opened at.
  3. opening a question: the question id and the page it was on.
  4. scroll: one passive listener, debounced 400 ms, writing ha.route.y.v1 only.
  5. tapping Home CLEARS the record. A student who taps Home wants Home, not a restore.

RESTORE POINT: the app already subscribes to the qb-packs event in several places, which is the
moment the pool is in place. Restore on the first qb-packs after boot, and on first mount if the
pool was already there. Guard it twice: a module-level boolean so a second dispatch cannot re-run
it, and sessionStorage "ha.route.restored:<build>" so a reload does not restore into a place the
student has already moved on from. Order: tab, then grp/sub/section/chapter, then lecture or
question, then two requestAnimationFrame, then scrollTo(0, y). Silent: no banner, no toast.

WHY NOT THE HASH: a fresh tab opened on the bare URL comes up with #/transplant/ch-01 written by the
app itself, with no stored route key anywhere. The hash is the default module route. A restore keyed
off it restores the default every time and looks like it works.

THE TWO FAILURE STATES, which the app must know even when it says nothing:
  never had a place   no ha.route.v1 - nothing to restore, nothing to record.
  place lost          a record exists and cannot be honoured: the lecture key is not in the served
                      lecture set, the question id is not in the pool, the chapter is gone.
                      Record it: ha.route.lastRestore = {at, result:"missing", missing:"lecture:<key>",
                      requested:<the tab and key>}. Leave the student on Home.
That object is the whole difference between "he never had a place" and "his place was lost" when he
reports it, and it costs one write.

ACCEPTANCE TESTS, on the release gate and once live after publish:
  T1 lecture    open a lecture, scroll to 6,000, leave, return -> same lecture, y within 50 px,
                and nothing on screen saying a restore happened.
  T2 browse     open Browse by Source page 3, leave, return -> page 3.
  T3 question   open a question, leave, return -> the same question.
  T4 home       tap Home, leave, return -> Home, not the previous place.
  T5 missing    on a test build with one lecture key removed, return -> Home, and
                ha.route.lastRestore says result "missing" with that key.
  T6 once       a second qb-packs dispatch after a restore does not move the student.
  T7 cost       add stamp("restore") to the existing ha.timings in the index.html loader and assert
                the restore completes within one frame of settled; the return budget today is 3-5.5 s
                and the restore must not add to it.

## 2. Drive state: say which of the four things is true

The token is localStorage qb-drive-tok2 = {t:<token>, e:<expiry ms>}. So the app can already tell
"never connected" from "connected once and expired" - the second is a token that exists with e in
the past - and today it prints the never-connected sentence for both. That is the silent state
change: a student told "not connected yet" when they connected yesterday learns to distrust the
header, and their progress is device-only while they believe otherwise.

FOUR STATES, FOUR SENTENCES:
  1. not configured      "Google Drive is not configured."                              unchanged
  2. never connected     "Not connected to Google Drive yet. Progress is kept on this
                          device only." + Reconnect                                     unchanged
  3. expired             "Your Google Drive link has expired. Progress is kept on this
                          device only until you renew it." + Renew
  4. connected           "Synced to your own Google Drive, <time>."                     the existing
                         synced sentences plus the last successful sync time

AND THE RETRY MUST REPORT: on Renew (or any silent retry), the header passes through "Renewing..."
and then either state 4 or "Could not renew just now. Progress is still on this device only." Today
the retry fires qb-drive-ready and the header jumps between sentences with no statement that an
attempt happened - the same silence one layer down.

ONE MORE STORED FIELD so 2 and 3 can never be confused, including after a browser clears the token:
  ha.drive.seen.v1 = {first:<ms>, lastOk:<ms>}
A token absent with ha.drive.seen.v1 present is "expired or removed", not "never connected".

ACCEPTANCE TESTS:
  D1 qb-drive-tok2 = {t:"x", e: past}   -> the expired sentence, not the never-connected one.
  D2 key absent, ha.drive.seen.v1 absent -> the never-connected sentence.
  D3 Renew with a live Google session    -> "Renewing...", then synced with a time.
  D4 Renew refused                        -> "Could not renew just now...", token untouched.
  D5 fresh browser                        -> no token is ever written without a click. This is why
                                             the lane did not test the retry on his account: an empty
                                             profile connecting to his Drive is the one mistake here
                                             that could overwrite what his phone wrote.

## Order of work

Both changes are student-visible behaviour and belong in a build of their own, after the queue now
at the head (z946 page_pin, the bank block, v2 reshuffle). The Drive state change is the one to do
first if only one can ship: it is the only one where the app currently states something untrue.

# /test/ harness: the app with one file swapped

Temporary. This directory exists to let a browser open the app running the rebuilt app chunk
App-853f091c.js instead of the live App-dd716f3d.js, without touching the live page.

Everything here is a copy except the swapped chunk: index.html, version.json and a copy of the live
entry with three strings changed (dependency map, dynamic import, pack base path). The registry, the
step1 bank and the .bin packs are the live ones, referenced from the site root so this directory
carries no second copy of them.

A pass looks like this, in this order:
1. The header renders: logo, "Hematology Academy", the sub-line, no red "Startup error" banner.
2. "Counts" appears as a collapsed disclosure. Closed, the page shows no counts table.
3. Opening Counts fills the table with per-section rows and an "All questions" footer.
4. The MRCP panel renders its contents.
5. The ug panels render for each step.
6. No red error banner anywhere and no uncaught error on mount.

The page already paints uncaught errors into a red banner at the bottom of the window, which is what
makes a failure visible in a screenshot rather than only in a console.

Deleted in the same push that ships the real change.

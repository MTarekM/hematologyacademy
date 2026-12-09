# Preview wiring: the preview was loading the live tree, not itself

Date: 9 December 2026. Fixes the `/preview/` page that was published at 09:31 and
reported clean at 09:32. It was not clean; it was loading the reverted build from
the root of the site.

## The fault

`preview/index.html` carried `<base href="/hematologyacademy/">` and named its
scripts with absolute paths under `/hematologyacademy/`. With that base, every
script resolved into the live tree:

- `/hematologyacademy/assets/index-eb7f30f1.js` is the entry from this morning's
  reverted build. It is still served at the root, 285,119 bytes, and it imports
  `App-cd242c55.js`, the chunk that crashed. Both were still in the tree, which is
  what made the mistake possible.
- `/hematologyacademy/preview/assets/index-eb7f30f1.js` returned 404, so nothing
  under `preview/` was ever reached.

The page therefore rendered the yellow banner and the sign-in gate on top of the
broken build, signed out. That looks right in curl, because the HTML is correct and
the scripts all return 200.

## The fix

- `<base href="/hematologyacademy/preview/">`, and every script referenced
  relatively (`./registry-...`, `./step1-...`, `./assets/index-...`).
- The entry and the chunk it imports now live at `preview/assets/index-eb7f30f1.js`
  and `preview/assets/App-cd242c55.js`, so the entry's relative
  `import("./App-cd242c55.js")` resolves inside the preview directory.
- The preview carries its own copies of the data and page files it needs
  (`registry-33696f3e.js`, `step1-6c123399.js`, `config.json`, the CSS, the icons,
  `admin-config.js`, `presence.js`, the linked pages).
- `assets/index-eb7f30f1.js` and `assets/App-cd242c55.js` are removed from the root
  tree: nothing loaded them, and their presence is what let the preview resolve to
  the wrong build. `entries.json`, `sw.js` and `manifest.webmanifest` never named
  them.
- The live app's version-check script is not carried in the preview page: it
  compares `meta[name=ha-build]` against `version.json` and reloads on a mismatch,
  which a preview page should not do.
- No service worker is registered by the preview (`navigator.serviceWorker.controller`
  is `none`), and the storage namespace is the page's own origin plus path.

## The proof

Headless chrome, 430x932 viewport, request log read rather than the HTML:

- Script requests, all five of the site's own: `preview/registry-33696f3e.js`,
  `preview/step1-6c123399.js`, `preview/assets/index-eb7f30f1.js`,
  `preview/admin-config.js`, `preview/presence.js`. Every one starts with
  `https://mtarekm.github.io/hematologyacademy/preview/`.
- The only script outside the preview is the Supabase library from jsDelivr, which
  is an external dependency of the live app too.
- Zero requests to `/hematologyacademy/assets/`.
- Zero failed responses (checked on the local server before the push, and on the
  live URL after it).
- Rendered text begins with the yellow "Test copy" banner and the page shows the
  sign-in gate: "Continue with Google".

## Two lessons, for the next person

A preview whose base href points at the parent tree is not a preview. It is the one
configuration that looks right in curl and fails in a browser: the HTML names the
preview's own chunks, the server answers 200 for every script, and the page is
running the live build.

Signed-out rendering proves nothing about a change behind the sign-in gate. The
gate lives in the entry chunk and the App chunk is imported only after unlock, so
an anonymous visit never reaches the screen a patch changes. The only browser check
that counts for a gated screen is one performed signed in. Where that is impossible,
the honest statement is that the page loads and the gate renders, not that the
change works.

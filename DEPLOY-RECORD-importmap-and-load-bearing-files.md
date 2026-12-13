# The import-map key in index.html, and files that are load-bearing without being served

Written 13 Dec 2026, after the import-map key was read as a preload by two of us in one day.

## The rule

The key in the inline import map in `index.html` must always point at the newest entry:

```html
<script type="importmap">{"imports":{"./assets/entry-4ce9ba657d8b.js":"./assets/entry-<newest>.js"}}</script>
```

It must never be "tidied" so that the key matches the file of the same name. The key is a stable
specifier, not a file reference. Its whole job is to be an old name that still resolves to the
current build.

## What breaks if it is tidied

`./assets/entry-4ce9ba657d8b.js` is the specifier that already-cached app chunks import. The import
map rewrites that specifier to the active entry before any import resolves. Point the key at the
file of the same name and every cached chunk resolves to a build from before the question-style
filter fix: `Show all styles`, `Show both` and `hidden by` are absent from that build, so a student
with a stored question-style filter sees zero items and no button to change it.

It fails silently. There is no error, no console warning and nothing on screen that says the wrong
build loaded. It also fails for a long time, because the browser keeps the cached chunk until it is
evicted, so a rollback of the deployment does not fix it for those students.

## Files that must stay on the server although nothing serves them

- `assets/entry-4ce9ba657d8b.js` (72,118 B) - the specifier above must be resolvable. Deleting the
  file while the map still names it is harmless only because the map redirects the specifier before
  the file is fetched; deleting the key while the file remains is the dangerous edit, and deleting
  both breaks every cached chunk that imports that specifier.
- `assets/app-9968a2592a92.js` (8,818,775 B) - the app chunk that old entry shipped with. Stale, and
  a reminder of the build above: it predates the filter fix.
- Every entry and app pair listed in `build.json` under `retainedModules` - these are the rollback
  targets. Rollback is a one-line change to `meta[name=ha-entry]` and to the import map's value;
  the files themselves stay.

A cleanup that deletes unreferenced files in `assets/` will delete all of these. Before deleting
anything there, check `build.json` (`emitted`, `retainedModules`, `sha256`) and the import-map key.

## Checking which entry is actually live

Read it, do not infer it:

```
curl -s "https://mtarekm.github.io/hematologyacademy/index.html?_=$(date +%s)" | grep -o 'ha-entry" content="[^"]*"'
curl -s "https://mtarekm.github.io/hematologyacademy/version.json?_=$(date +%s)"
```

Then fetch that entry with a cache-buster and compare its sha256 with the committed file. A GitHub
Pages build that has not finished leaves the previous deployment serving, so `index.html` names the
old entry and the new entry returns 404 until the build completes. That is a slow build, not a
failed one; check `pages/builds/latest` for `status` and `error.message` before concluding anything.

A 404 on a new entry is a slow build, not a failed one. On 13 Dec 2026 a build sat in `building` for
five minutes against a four-and-a-half-minute norm, and two of us read the resulting 404 as a failed
or replaced deployment. The two commands that tell the difference, before drawing any conclusion:

```
curl -s -H "Authorization: Bearer $TOKEN" \
  https://api.github.com/repos/MTarekM/hematologyacademy/pages/builds/latest
curl -s "https://mtarekm.github.io/hematologyacademy/index.html?_=$(date +%s)" | grep -o 'ha-entry" content="[^"]*"'
```

`status: building` with a null `error.message` means the previous deployment is still live and the new
files are not published yet. Only `status: errored`, or a build that has not moved for well past the
norm, is a fault. Do not push a second commit on top to restart it: a new push cancels the running
build and starts the clock again.

## Which artefact a fix touched

"A fix shipped" has meant both things in one morning. Say which one, every time:

- **entry** (`assets/entry-*.js`): the open step, the access gate, the payload merge, the boot
  check. Changes the entry name in `index.html`, `version.json` and `build.json`; the app chunk and
  the payload are untouched, so anything cut against that app chunk stays valid.
- **app chunk** (`assets/app-*.js`): the rendered app, the chapter bindings, the image viewers.
  Changes the app chunk name, which the entry imports by name, so the entry is rebuilt too and its
  name changes with it. A payload cut against the old app chunk is stale and must be re-cut, never
  rebased.

Read the served `index.html` for the entry and the served entry for the app chunk it imports; do not
infer either from the last commit message.

## A check on the input is not a check on the artefact

13 Dec 2026: the ASH lane's file-level checks all passed and its payload-level check found the defect
the others could not see, an option spelling corrected in one field and not in the field that quotes
it. The same shape as the 404 above: every check green, the shipped thing still wrong. Run the check
on the artefact you are about to serve, not on the input you built it from.

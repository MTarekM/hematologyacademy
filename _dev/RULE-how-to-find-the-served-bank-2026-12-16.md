# Rule: how a lane finds the served Step 1 bank, and why a hash check alone is not enough

Written 2026-12-16 after two lanes read the served page at the same moment and named two different chunks.
Corrected twice before publication: the page carries no `step1-<hash>.js` tag at all, so a grep for one finds
nothing and a rule built on that grep would have taught five lanes to look in the wrong file.

## The procedure

1. Fetch `index.html` **from the origin**: `https://mtarekm.github.io/hematologyacademy/index.html`.
   It names one registry: `<script defer src="./registry-<hash>.js">`, and it names the bank itself, but
   **not as a tag**: the Step 1 chunk and `s2data` are named in the inline defer-loader's literal array,
   `var files = ["./step1-<hash>.js", "./s2data-<hash>.js"]`. A reader who greps for a `step1` script tag
   finds none and concludes the page does not name the bank. It does; it is in that array.
2. Fetch that registry.
3. Take `built_against`. The bank is `step1-<first 16 hex of built_against>.js`.
4. Fetch it and hash what comes back. If `sha256` is not `built_against`, the copy is stale: stop and refuse
   rather than probe it.

`assets/index-<hash>.js` is the app entry, not the bank, and it is named by `<meta name="ha-entry">` rather
than by a script tag. `./assets/entry-4ce9ba657d8b.js` is the import map's **capability probe key**: it has no
file behind it and its 404 is the design. The boot guard resolves that key through the import map and requires
the result to equal `ha-entry`. If that key ever starts serving a file, say so; if it 404s, nothing is wrong. `version.json` carries `build` and `entry`, not the
bank. The registry carries no filename at any level, which is deliberate: z735 removed `banks.ug.bank` so the
name would not exist twice.

## The two clauses, and neither substitutes for the other

**One: fetch from the origin.** That is what makes the name the right one. No hash can check it; it can only
be a rule about where the fetch goes.

**Two: hash what you get against `built_against`.** That is what proves the bytes are the bytes the name
claims. It cannot tell you whether the name is current.

A verification proves internal consistency, not that you are looking at the right instance. The raw host
(`raw.githubusercontent.com/.../HEAD/`) serves a complete, self-consistent build whose `sha256` does equal
its own registry's `built_against`, so every check passes on a bank that no student loads. Written with only
clause two, this rule would give a lane a confident clean verdict on the wrong build, which is worse than the
refusal it replaces: a refusal announces itself, and a stale-but-consistent bank does not.

## The trap that started it

Pages never deletes an asset name. A retired chunk answers 200 at its old name with its own old bytes forever,
so a fetch by a remembered name always succeeds and always proves nothing. The name that counts is the one the
served page resolves today.

## A build lane's dist is assets, not a page

A lane that builds the app hands over a `dist/` whose `index.html` is a plain Vite page: one module script, a
modulepreload and a stylesheet. The live page is not that page. It carries the import map (with the probe key),
the inline defer-loader array that names the two banks, and the `ha-entry` and `ha-build` metas. Copying a dist
over the repo deletes all four, and the site then renders a shell that never fetches a question.

So publish a bundle's **assets** and rewrite only the names that must move in the page already served: the
entry, the stylesheet, the Step 1 chunk, the registry, and the page-comment sizes. Then prove the boot chain is
intact before writing: the import map still carries the probe key, its value still equals `ha-entry`, `ha-build`
is present, and the loader array still names both banks. `_dev/publish_app_bundle_2026-12-16.py` does exactly
this and refuses when any of the four is missing.

## Once `served-bank.json` exists

A `served-bank.json` beside `version.json`, carrying build, bank name and sha, written by the fold tools at
publish time, supersedes steps 1 to 3: a lane reads the name rather than deriving it. Steps 1 to 4 stay as the
fallback for a build where the file is missing, because the day it is missing is the day someone needs the
derivation.

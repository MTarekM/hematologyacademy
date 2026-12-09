# Why preview/meta.json is not a copy of the site's meta.json

The app resolves its payload against the document directory: `fetch(t + name)` where
`t` is `new URL('./', location.href)`. On a page under `/preview/` that means the
payload would have to be duplicated here, and the payload is 131 files and 266 MB.

So this file is the site's `meta.json` with every `n` prefixed by `../`, which resolves
each payload file to `/hematologyacademy/<name>`: the same bytes the live page reads,
fetched once, never copied. Nothing else in the file is changed: same `iv`, `k`, `sz`
and `h` for every file, so the decryption and the integrity check are the live ones.

The cache key the app derives from `meta.json` (a hash over `n + iv + k`) differs from
the live one, so a preview never reuses payload entries cached by the live app.

What is NOT duplicated here, on purpose: `sw.js`. The preview must not install a
service worker, because a cached build would make the next test a lie. Its 404 in the
console is the registration failing, which is the intended outcome.

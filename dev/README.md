# dev

## gate.js

Browser-free startup gate for the app.

Why it exists: the site serves a sign-in gate to everyone, and the App chunk is only imported after unlock, once the payload has been decrypted into `window.__D`. An anonymous page load therefore never loads the App chunk at all, and will report a site healthy while every signed-in user is broken. This gate loads the App chunk the way a signed-in user does: payload in `window.__D`, chunk imported as an ES module with a stub DOM, then the real lecture index builder, the word counter (`Cl`) and the figure builder (`wl`) are run over real lecture data.

Run it before pushing, on the chunk about to deploy and the plaintext payload:

    node dev/gate.js --chunk assets/App-xxxxxxxx.js --lectures payload.json

or, with a build directory holding `App-*.js`, `index-*.js` and `lectures.json`:

    node dev/gate.js --build z63

`--lectures` accepts a bare array, `{"LECTURES": [...]}`, or the whole payload object.

Exit codes:

- 0 pass
- 1 the index builder threw: do not push
- 2 the gate could not find its anchors in the chunk: it fails closed, so this is a block too, and it means the gate needs updating

What it does not cover: the lecture render components are React components and cannot be called outside a render, so hook-time crashes inside them, and anything behind a click, are outside the gate. A pass means the startup crash class is gone, not that the app is perfect.

This copy is the source of truth. Working copies elsewhere are convenience.

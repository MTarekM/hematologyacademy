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

## mrcp-panel.js

Panel gate for the MRCP screen and its three subtabs.

Why it exists: PACES used to render unconditionally at the top of the MRCP panel, above the Part 1 / Part 2 selector, so it read as its own section rather than as a third subtab. z64 moved it behind the third subtab and z65 renamed the sidebar source label to match. A source-level search cannot tell whether the panel still renders in that order, so this gate extracts the chunk's own `MrcpPanel` function by brace matching and runs it in a stub hook runtime against the real payload.

Run it the same way as the startup gate:

    node dev/mrcp-panel.js --chunk assets/App-xxxxxxxx.js --lectures payload.json

What it asserts:

- A10 exactly one PacesPanel render in the chunk, and it sits behind the `part==='paces'` ternary
- A11 the subtab row caption is `MRCP`, and no `MRCP parts` caption is left
- A12 the part filter and the p1/p2 counts are untouched, plus a p3 count of the PACES pages
- A13 the MrcpPanel body extracts cleanly by brace matching
- A14 the sidebar MRCP source label names the same three tabs
- B1 to B5, behavioural: the default subtab shows the bank flow and no PacesPanel; the three subtabs read Part 1, Part 2, PACES; the PACES subtab shows the panel and hides the bank flow; Part 2 restores it; the PACES label carries the payload's page count

Exit codes: 0 pass, 1 fail, 2 missing arguments.

Run against the z63 chunk it fails eight of ten lines, which is the point: a test that passes on the build before the change proves nothing.

What it does not cover: no React render happens. The stub runtime supports `useState` and `useEffect` only, so a crash inside a child component, such as PacesPanel's own body or the question card, is outside this gate. The startup gate covers the index builder; neither replaces a check on a real screen.

This copy is the source of truth. Working copies elsewhere are convenience.

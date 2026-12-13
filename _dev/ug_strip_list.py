#!/usr/bin/env python3
"""The strip list for the served ug part (c:ug-items), and the assertion every writer of that part runs.

WHY THE WRITER REFUSES INSTEAD OF STRIPPING: a silent strip leaves the next reader unable to tell
whether the field was absent upstream or removed here, and the whole class of fault this list exists
for is fields whose absence was inferred from a file rather than asserted by the writer. So the writer
asserts. A part that carries a strip-list field is not written, and the refusal names every id that
carries it. Removing the field is a separate, named step that records the ids it touched.

THE RULING, in the words it was given: a served row carries no fact_source by the licence ruling, so
on a served item the quote check is not applicable and asserts nothing; the field buys no verification
while putting a verbatim page sentence into a blob anyone can download; a field that adds no
verification and adds a distribution is the wrong way round whichever list it is on.

THIS IS NOT THE LICENCE QUESTION ANSWERED. The record supports "deliberate"; nothing in 42 record
versions supports "permitted". The conservative reading is taken until whoever made the ruling says
whether a stored-but-unrendered copy is a distribution, and it is reversible in one line if they do.
THE QUOTE SURVIVES WHERE IT IS CHECKED: working files and the gate's view keep every field.
"""

STRIP = ('fact_source', 'evidence', 'evidence_second')


def carried(items):
    """field -> sorted ids of the rows carrying it, for fields present on at least one row."""
    out = {}
    for f in STRIP:
        ids = sorted(str(x.get('id', '?')) for x in items if f in x)
        if ids:
            out[f] = ids
    return out


def assert_clean(items, where):
    """Refuse to write a part whose rows carry a strip-list field. Names the ids."""
    c = carried(items)
    if c:
        lines = ['REFUSED: %s would be written carrying a strip-list field.' % where]
        for f in STRIP:
            if f in c:
                lines.append('  %-16s on %d row(s): %s' % (f, len(c[f]), ', '.join(c[f])))
        lines.append('  A served row carries no fact_source by the licence ruling; evidence and')
        lines.append('  evidence_second likewise. Remove the field in a named step that records the')
        lines.append('  ids it touched, then write. The writer asserts absence; it does not infer it.')
        raise SystemExit('\n'.join(lines))
    return True


def clear(items, fields=STRIP):
    """The explicit removal step. Returns [(field, id)] of what it removed; the caller prints it."""
    removed = []
    for x in items:
        for f in fields:
            if f in x:
                del x[f]
                removed.append((f, str(x.get('id', '?'))))
    return removed

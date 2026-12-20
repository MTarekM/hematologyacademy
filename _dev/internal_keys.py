#!/usr/bin/env python3
"""Internal build keys that must never reach a served item.

Anyone can read the item objects from the page data whether or not the UI renders them, so a key that
records our own process (review status, who reviewed, which QA file and Drive id a verdict came from)
is disclosure, not metadata. One list, imported by every build step, so a chapter file cannot put one back.

usage: from internal_keys import KEYS, strip_all, count, gate
"""
import collections

KEYS = ('status', 'writer_chapter', 'review_kind', 'verdict_file', 'verdict_file_id', 'reviewer', 'qn')


def count(items):
    c = collections.Counter()
    for x in items:
        for k in KEYS:
            if k in x:
                c[k] += 1
    return c


def strip_all(items):
    """Remove every internal key in place. Returns the counts it removed, per key."""
    removed = collections.Counter()
    for x in items:
        for k in KEYS:
            if k in x:
                x.pop(k)
                removed[k] += 1
    return removed


def gate(items):
    """Failure strings for any internal key that survived. Empty list means clean."""
    c = count(items)
    return ['internal key %s survives on %d items' % (k, c[k]) for k in KEYS if c[k]]

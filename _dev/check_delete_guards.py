#!/usr/bin/env python3
"""Read the two per-question delete paths out of an app chunk and say whether a note stops them.

usage: check_delete_guards.py <chunk.js> [<chunk2.js> ...]

WHY THIS IS NOT A FINGERPRINT CHECK. Two paths delete a whole per-question record when
nothing else is set on it:

  bookmark:  toggling the bookmark OFF deletes the record when c<0 && !f && !w
  unanswer:  "Clear my answer" deletes the record when !f && !b && !w and the answer was
             not a wrong one

A student note stored on that record would go with it, silently, and no marker count
would show it, because both paths keep their function names and their shapes. So this
prints the delete condition verbatim for each path and looks for anything in it that
would keep the record alive for a note. A person reads the condition; the tool only makes
sure the exact text is in front of them and that both paths are still found at all.
"""
import re
import sys


def slice_handler(s, name):
    i = s.find(name + ':')
    if i < 0:
        return None
    # the handler ends at the next top-level property of the same object; take a bounded window
    return s[i:i + 700]


def report(path):
    s = open(path, encoding='utf-8', errors='surrogateescape').read()
    print('== %s (%d B)' % (path, len(s.encode('utf-8', 'surrogateescape'))))
    for name in ('bookmark', 'unanswer'):
        h = slice_handler(s, name)
        if not h:
            print('   %-9s NOT FOUND - the handler was renamed or removed, read this by hand' % name)
            continue
        # the delete expression itself
        m = re.search(r'(delete [A-Za-z_$][\w$]*\.recs\[[^\]]+\])', h)
        cond = ''
        if m:
            before = h[:m.start()]
            # the ternary condition is the text between the last '?' or ':' and the delete
            cond = before[-160:].strip()
        print('   %-9s delete: %s' % (name, m.group(1) if m else 'no delete found'))
        print('   %-9s guard : ...%s' % ('', cond))
        # ONLY THE CONDITION decides this. Searching the whole handler window reported
        # YES on a chunk with no note field in it at all, which is the same class of
        # instrument error as a matcher that truncates: the check must be able to say NO.
        guarded = bool(re.search(r'\bnote\b|\.note\b|note:', cond, re.I))
        print('   %-9s note-aware: %s' % ('', 'YES' if guarded else 'NO - a note on this record would be deleted'))
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for p in sys.argv[1:]:
        report(p)

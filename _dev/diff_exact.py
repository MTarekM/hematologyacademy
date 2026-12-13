#!/usr/bin/env python3
"""Name every difference between the served app chunk and a candidate, byte for byte.

Two files that differ by 87 bytes could differ in one place or twenty. This walks both strings and
prints each contiguous run where they diverge, with its context, so the count of edits is a
measurement rather than a claim.
"""
import sys


def runs(a, b):
    """Yield (start_a, end_a, start_b, end_b) for each contiguous divergence."""
    n = min(len(a), len(b))
    i = 0
    while i < n:
        if a[i] == b[i]:
            i += 1
            continue
        # find the end of the divergence: the longest suffix from here that matches again
        j = i
        k = i
        out = []
        while j < len(a) or k < len(b):
            if j < len(a) and k < len(b) and a[j] == b[k]:
                # confirm the rest matches for a stretch before declaring the run closed
                stretch = 0
                while (j + stretch < len(a) and k + stretch < len(b)
                       and a[j + stretch] == b[k + stretch] and stretch < 40):
                    stretch += 1
                if stretch >= 40 or (j + stretch >= len(a) and k + stretch >= len(b)):
                    break
            j += 1
            k += 1
        out.append((i, j, i, k))
        yield out[0]
        i = j


def main():
    a = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    b = open(sys.argv[2], encoding='utf-8', errors='replace').read()
    print('served  %d chars' % len(a))
    print('candidate %d chars' % len(b))
    n = 0
    for sa, ea, sb, eb in runs(a, b):
        n += 1
        print('\n--- difference %d at served %d, candidate %d (served %d chars -> candidate %d chars)'
              % (n, sa, sb, ea - sa, eb - sb))
        print('  served   : %r' % a[sa:ea][:400])
        print('  candidate: %r' % b[sb:eb][:400])
    print('\ntotal divergent runs: %d' % n)


if __name__ == '__main__':
    sys.exit(main())

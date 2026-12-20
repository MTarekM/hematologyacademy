#!/usr/bin/env python3
"""The page's own byte figure must equal the two bank chunks the page loads.

WHY: the loader comment states the combined size of the step1 and s2data chunks in bytes. It was fixed by
hand at z915 and drifted again by z924 - 27,290,025 printed against a measured 27,286,642, 3,383 B over.
A number in the page that describes the page is the same trap as a registry naming a chunk it does not
serve, and the fix is the same: derive it or check it. This checks it, in the pre-push hook.

usage: check_page_comment.py [--root DIR]
"""
import argparse, os, re, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    ap.add_argument('--fix', action='store_true', help='recompute the figure in the page from the two chunks')
    a = ap.parse_args()
    html = open(os.path.join(a.root, 'index.html'), encoding='utf-8').read()
    m = re.search(r'([\d]{2},[\d]{3},[\d]{3}) B cannot compete', html)
    if not m:
        print('PAGE COMMENT FAIL: the loader comment carries no figure to check')
        return 1
    printed = m.group(1)
    s1 = re.search(r'\./(step1-[a-z0-9]+\.js)', html)
    s2 = re.search(r'\./(s2data-[a-z0-9]+\.js)', html)
    if not s1 or not s2:
        print('PAGE COMMENT FAIL: the page does not name both bank chunks')
        return 1
    b1 = os.path.getsize(os.path.join(a.root, s1.group(1)))
    b2 = os.path.getsize(os.path.join(a.root, s2.group(1)))
    want = format(b1 + b2, ',')
    print('page comment %s | %s %d + %s %d = %s' % (printed, s1.group(1), b1, s2.group(1), b2, want))
    if printed != want and a.fix:
        path = os.path.join(a.root, 'index.html')
        open(path, 'w', encoding='utf-8').write(html.replace(printed, want, 1))
        print('PAGE COMMENT FIXED: %s -> %s (derived from the two chunks, not typed)' % (printed, want))
        return 0
    if printed != want:
        print('PAGE COMMENT FAIL: the page prints %s and loads %s B. Recompute it from the two chunks; '
              'it is not a number to keep by hand.' % (printed, want))
        return 1
    print('PAGE COMMENT OK: the figure equals the two bank chunks the page loads')
    return 0


if __name__ == '__main__':
    sys.exit(main())

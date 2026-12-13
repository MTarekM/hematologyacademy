#!/usr/bin/env python3
"""Find uses of the derived FIELD (not the English word) in the app chunk."""
import re
import sys

APP = '/downloads/z299/assets/app-8caec67935ec9a32.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    for pat in (r'\.derived\b', r'derived\s*:', r'derived\s*&&', r'!+\s*\w+\.derived', r'"derived"', r"'derived'"):
        ms = list(re.finditer(pat, s))
        print('%-18s %d hit(s)' % (pat, len(ms)))
        for m in ms[:4]:
            i = m.start()
            print('   ...', s[max(0, i - 220):i + 220].replace('\n', ' '))
        print()


if __name__ == '__main__':
    sys.exit(main())

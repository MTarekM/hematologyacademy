#!/usr/bin/env python3
"""Is the identifier the report ternary keys on actually bound in that component's scope?

The insertion is `haMorphReports[d]?...`, which parses whatever d is. If d is not bound where the
ternary sits, every card throws at render and a parse check would never say so. This prints the
component's opening lines and every binding of d inside it.
"""
import re
import sys

CAND = '/downloads/app-z476-030f55c9.js'


def main():
    s = open(CAND, encoding='utf-8', errors='replace').read()
    i = s.find('haMorphReports[d]?')
    print('ternary at %d' % i)
    # walk back to the component that contains it
    start = s.rfind('function _e({q:t,fresh:a}){', 0, i)
    print('component starts at %d, ternary is %d chars into it' % (start, i - start))
    head = s[start:start + 900]
    print('\n--- component head ---')
    print(head)
    print('\n--- bindings of d between component start and the ternary ---')
    seg = s[start:i]
    for m in re.finditer(r'\b(?:let|const|var)\s+d\b[^;,)]{0,40}|\bd\s*=\s*[^;,)]{0,40}', seg):
        print('   ', m.group(0)[:80])
    print('\ncount of "Le(t)" in the component head:', head.count('Le(t)'))


if __name__ == '__main__':
    sys.exit(main())

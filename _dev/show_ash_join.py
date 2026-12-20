#!/usr/bin/env python3
"""How is the ASH written-question image row (r) obtained, and from which index?"""
import sys

APP = '/downloads/z299/assets/app-cea1ec7fdd698f66.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    i = s.find('grp:"ASH Image Bank (written)"')
    print(s[max(0, i - 2200):i + 300])
    print('\n\n=== the dt figure component ===')
    j = s.find('function dt(')
    if j < 0:
        j = s.find('dt=({')
    print(s[j:j + 700] if j > 0 else 'dt not found by those anchors')


if __name__ == '__main__':
    sys.exit(main())

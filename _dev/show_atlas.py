#!/usr/bin/env python3
"""Where does the app get its atlas rows, and what are the four collections called in the data?"""
import base64, collections, gzip, json, re, sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = '/downloads/z299'
KEY = base64.b64decode(open('/home/sandbox/.vault/hap-academy-content-key-v2-rotated-content-key-b64-930269/password').read().strip())
APP = ROOT + '/assets/app-cea1ec7fdd698f66.js'


def main():
    app = open(APP, encoding='utf-8', errors='replace').read()
    for pat in ('Atlas', 'atlas'):
        print('=== %r: %d hits' % (pat, app.count(pat)))
    pos = -1
    shown = 0
    while shown < 8:
        pos = app.find('Atlas', pos + 1)
        if pos < 0:
            break
        shown += 1
        print('--- at %d' % pos)
        print(app[max(0, pos - 260):pos + 260].replace('\n', ' '))
        print()


if __name__ == '__main__':
    sys.exit(main())

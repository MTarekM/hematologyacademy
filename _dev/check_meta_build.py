#!/usr/bin/env python3
"""meta.json must describe the build the page is serving.

WHY: meta.json is rewritten by the records step and has twice been a build behind the page - at z924 it
read z923 while version.json and build.json read z924. Nothing it declares contradicts the page, so it is
lag rather than drift, but a record naming a different build from the one being served is the same class
as a registry naming a chunk it does not serve, and it is cheap to make impossible.

usage: check_meta_build.py [--root DIR]
"""
import argparse, json, os, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='/downloads/z299')
    a = ap.parse_args()
    ver = json.load(open(os.path.join(a.root, 'version.json')))
    meta = json.load(open(os.path.join(a.root, 'meta.json')))
    mb, vb = meta.get('build'), ver.get('build')
    print('meta.json build %s | version.json build %s | measured_at %s | %d files'
          % (mb, vb, meta.get('measured_at'), len(meta.get('files') or [])))
    if mb != vb:
        print('META BUILD FAIL: meta.json says %s and the page says %s. Run the records step for %s and '
              'stage meta.json in the same commit.' % (mb, vb, vb))
        return 1
    print('META BUILD OK: the record names the build the page serves')
    return 0


if __name__ == '__main__':
    sys.exit(main())

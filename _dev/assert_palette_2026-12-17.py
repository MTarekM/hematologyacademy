#!/usr/bin/env python3
"""Fail a publish if a served page cannot resolve the brand accent on its own.

Three times tonight a page rendered without the palette: once because the theme link sat inside the
page's style element, once because a rewrite dropped the link, and the failure was invisible to a grep
of the file, which still said theme.css. So this resolves the cascade the way a browser would, per page,
from the served bytes: it reads the page's own style block and every stylesheet it links, follows var()
references through :root, and asserts the accent lands on #b3141f. A page whose palette depends on a
file it does not load fails here instead of failing for a student.

usage: assert_palette_2026-12-17.py [--base URL]
"""
import argparse, re, sys, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument('--base', default='https://mtarekm.github.io/hematologyacademy/')
a = ap.parse_args()
PAGES = ['index.html', 'report.html', 'ask-abstracts.html']
WANT = '#b3141f'

def get(url):
    return urllib.request.urlopen(url, timeout=30).read().decode('utf-8', 'replace')

def root_vars(css):
    out = {}
    for m in re.finditer(r':root\s*\{([^}]*)\}', css):
        for d in m.group(1).split(';'):
            if ':' in d:
                k, v = d.split(':', 1)
                out[k.strip()] = v.strip()
    return out

def resolve(v, vars_, depth=0):
    if depth > 8:
        return v
    m = re.fullmatch(r'var\(\s*(--[A-Za-z0-9-]+)\s*(?:,\s*(.+))?\)', v.strip())
    if not m:
        return v
    name, fallback = m.group(1), m.group(2)
    if name in vars_:
        return resolve(vars_[name], vars_, depth + 1)
    return resolve(fallback, vars_, depth + 1) if fallback else ''

bad = 0
ALLOWED = {'#b3141f', '#ff8a95'}   # light brand red, and the dark-mode red the pages carry
TEAL = {'#0b7d75', '#0f766e', '#4fd1c5', '#508cdc', '#3ca078'}
for page in PAGES:
    html = get(a.base + page)
    css = ''.join(re.findall(r'<style[^>]*>(.*?)</style>', html, re.S))
    links = re.findall(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"', html)
    for href in links:
        try:
            css += '\n' + get(a.base + href.lstrip('./'))
        except Exception as e:
            print('%-18s stylesheet %s NOT FETCHED: %s' % (page, href, e)); bad += 1
    merged = root_vars(css)                       # whole document, as the cascade sees it
    declared = [root_vars(':root{' + m.group(1) + '}').get('--ds-teal')
                for m in re.finditer(r':root\s*\{([^}]*)\}', css)]
    declared = [d for d in declared if d]
    got = [resolve(d, merged).lower() for d in declared]
    teal = [g for g in got if g in TEAL]
    ok = bool(got) and all(g in ALLOWED for g in got) and got[0] == '#b3141f'
    print('%-18s %d :root blocks declaring the accent -> %s  %s%s'
          % (page, len(got), got, 'OK' if ok else 'FAIL',
             ('  TEAL: ' + ','.join(sorted(set(teal)))) if teal else ''))
    if not ok:
        bad += 1
print('%d of %d pages carry a brand accent in every :root block (light #b3141f, dark #ff8a95)'
      % (len(PAGES) - bad, len(PAGES)))
sys.exit(1 if bad else 0)

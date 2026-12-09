#!/usr/bin/env python3
"""Read the served graph and assert the app chunk imports the entry that is served.

Twice in two days a deploy renamed the entry and left the app chunk importing the
previous build's entry, which puts two copies of React on the page and throws
#321 on the first hook call. deploy.py asserts the import in the worktree it is
about to publish, which is necessary and not sufficient: it never looks at what
actually got served.

This is the post-publish half. It fetches version.json, takes the entry it names,
fetches that entry, collects the App-<md5> chunks it imports, fetches each one,
and requires exactly one from"./(index-<hex>.js)" specifier in it, equal to the
entry - or, when the named file is a sub-500-byte re-export, one hop through that
stub to the entry. Zero specifiers fails. More than one fails. A mismatch fails.

    python3 dev/served_graph_check.py                       # live site
    python3 dev/served_graph_check.py --base https://.../   # another target
    python3 dev/served_graph_check.py --expect-build z209

Exit 0 pass, 1 fail, 2 unusable input.
"""
import argparse
import json
import re
import sys
import urllib.request

BASE = 'https://mtarekm.github.io/hematologyacademy/'
ENTRY_RE = re.compile(r'assets/(index-[0-9a-f]{8}\.js)')
APP_RE = re.compile(r'App-[0-9a-f]{8}\.js')
SPEC_RE = re.compile(r'from"\./(index-[0-9a-f]+\.js)"')
STUB_MAX = 500


def http_text(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def check(base, fetch=http_text, expect_build=None):
    """Return (ok, lines). fetch(url) -> text, so a fixture can stand in for the site."""
    lines = []
    ok = True
    def bad(msg):
        nonlocal ok
        ok = False
        lines.append('FAIL  ' + msg)

    try:
        vtext = fetch(base + 'version.json')
        ver = json.loads(vtext)
    except Exception as exc:
        return False, ['FAIL  version.json unreadable: %s' % exc]

    entry = (ver.get('assets') or '')
    m = ENTRY_RE.search(entry if entry.endswith('.js') else str(ver))
    build = ver.get('build') or ver.get('version')
    if not m:
        return False, ['FAIL  version.json names no assets/index-XXXXXXXX.js entry: %r' % (entry,)]
    entry_name = m.group(1)
    lines.append('version.json  build %s  entry assets/%s' % (build, entry_name))
    if expect_build and build != expect_build:
        bad('version.json names build %s, expected %s' % (build, expect_build))

    try:
        etext = fetch(base + 'assets/' + entry_name)
    except Exception as exc:
        return False, lines + ['FAIL  served entry unreadable: %s' % exc]

    apps = sorted(set(APP_RE.findall(etext)))
    lines.append('entry         imports %d app chunk(s): %s' % (len(apps), ', '.join(apps) or 'none'))
    if not apps:
        bad('the served entry imports no App-<md5>.js chunk, so nothing renders')

    for app in apps:
        try:
            atext = fetch(base + 'assets/' + app)
        except Exception as exc:
            bad('%s unreadable: %s' % (app, exc))
            continue
        specs = SPEC_RE.findall(atext)
        if len(specs) != 1:
            bad('%s carries %d entry specifiers %s, expected exactly 1'
                % (app, len(specs), specs if specs else '(none)'))
            continue
        spec = specs[0]
        if spec == entry_name:
            lines.append('%-13s imports ./%s  (matches the served entry)' % (app, spec))
            continue
        # one hop through a stub re-export, which is a legitimate shape
        try:
            stext = fetch(base + 'assets/' + spec)
        except Exception as exc:
            bad('%s imports ./%s, which does not load: %s' % (app, spec, exc))
            continue
        if len(stext) < STUB_MAX and ('export * from "./%s"' % entry_name) in stext:
            lines.append('%-13s imports ./%s, a %d-byte stub re-exporting ./%s  (ok)'
                         % (app, spec, len(stext), entry_name))
        else:
            bad('%s imports ./%s but the served entry is %s: two copies of React in one page '
                'and #321 on the first hook call' % (app, spec, entry_name))
    return ok, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--expect-build')
    a = ap.parse_args()
    if not a.base.endswith('/'):
        a.base += '/'
    ok, lines = check(a.base, expect_build=a.expect_build)
    for ln in lines:
        print(ln)
    print('SERVED GRAPH %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Slice the compiled io array out of the app chunk and hand it to node for evaluation."""
import sys

APP = '/downloads/z299/assets/app-cea1ec7fdd698f66.js'


def main():
    s = open(APP, encoding='utf-8', errors='replace').read()
    i = s.find('io=[{id:"61536"')
    if i < 0:
        raise SystemExit('anchor not found')
    start = s.index('[', i)
    depth = 0
    j = start
    in_str = False
    esc = False
    while j < len(s):
        ch = s[j]
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch in '[{':
                depth += 1
            elif ch in ']}':
                depth -= 1
                if depth == 0:
                    break
        j += 1
    body = s[start:j + 1]
    open('/tmp/io_array.js', 'w', encoding='utf-8').write('module.exports=' + body + ';\n')
    print('sliced %d chars from %d to %d -> /tmp/io_array.js' % (len(body), start, j))


if __name__ == '__main__':
    sys.exit(main())

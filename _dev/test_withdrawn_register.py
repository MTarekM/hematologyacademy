#!/usr/bin/env python3
"""Two tests for the fold's withdrawal check, plus two controls that must NOT refuse.

Test 1, refused by sha: a payload whose bytes hash to a register entry is refused even when it carries no ids.
Test 2, refused by id on replay: a re-cut payload with a new hash that carries a withdrawn row id is refused.
Control 1: a payload that is not in the register folds.
Control 2: the s1-hem-2304 removal record is NOT refused - a removal record attaches the row so the fold can match
it by id, which is the opposite of re-adding it. If that control ever fails, the guard has started blocking the
one payload shape the bank needs to accept.

Runs against a temporary register for tests 1 and 2 so the real register is never edited to make a test pass.
"""
import hashlib, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import withdrawn_guard as wg

FAILED = []


def check(label, got, want):
    ok = got == want
    print('%-58s %s (got %r, want %r)' % (label, 'ok  ' if ok else 'FAIL', got, want))
    if not ok:
        FAILED.append(label)


def write(payload):
    fd, path = tempfile.mkstemp(suffix='.json')
    with os.fdopen(fd, 'wb') as f:
        f.write(json.dumps(payload).encode())
    return path


def main():
    # ---- tests 1 and 2 against a temporary register
    dead = {'id': 'x-1', 'items': [{'id': 's1-dead-0001', 'stem': 'a'}]}
    dead_path = write(dead)
    dead_sha = hashlib.sha256(open(dead_path, 'rb').read()).hexdigest()
    reg = {'withdrawn_payloads': [{'payload': 'dead.json', 'sha256': dead_sha, 'ids': ['s1-dead-0001'],
                                   'reason': 'test entry', 'superseded_by': 'nothing', 'recorded': 'test'}],
           'retired_ids': []}
    reg_path = write(reg)

    v, msg = wg.check_payload(dead_path, register_path=reg_path)
    check('test 1: same bytes refused by sha256', v, 'refused')
    check('test 1: refusal names the register entry', 'register entry 1' in msg, True)

    recut = write({'id': 'x-2', 'items': [{'id': 's1-dead-0001', 'stem': 'b'}]})
    v, msg = wg.check_payload(recut, register_path=reg_path)
    check('test 2: re-cut payload refused by row id', v, 'refused')
    check('test 2: refusal names the row id', 's1-dead-0001' in msg, True)

    clean = write({'id': 'x-3', 'items': [{'id': 's1-live-0001', 'stem': 'c'}]})
    v, _ = wg.check_payload(clean, register_path=reg_path)
    check('control 1: a payload not in the register folds', v, 'ok')

    # ---- control 2 against the REAL register
    real = '/downloads/step1-retirement-s1-hem-2304-2026-12-16-f7c0660d-b0274cf1.json'
    if os.path.exists(real):
        v, msg = wg.check_payload(real)
        check('control 2: the 2304 removal record is allowed', v, 'ok')
    else:
        print('%-58s skip (removal record not in this box)' % 'control 2: the 2304 removal record is allowed')

    # ---- the real register must refuse a payload carrying a withdrawn id
    replayed = write({'id': 'x-4', 'items': [{'id': 's1-hem-2300', 'stem': 'd'}]})
    v, msg = wg.check_payload(replayed)
    check('real register refuses a replay of s1-hem-2300', v, 'refused')

    for p in (dead_path, reg_path, recut, clean, replayed):
        os.unlink(p)
    print()
    print('withdrawn register: %d test(s) failed' % len(FAILED) if FAILED else
          'withdrawn register: all tests passed')
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())

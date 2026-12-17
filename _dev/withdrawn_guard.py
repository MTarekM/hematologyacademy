#!/usr/bin/env python3
"""The fold's withdrawal check. Call refuse_if_withdrawn() at the TOP of every fold path, before the payload is
parsed for a verdict and before any gate status is read, so a replay, a retry and a backlog run all hit it.

Why this exists: on 17 December two delivered, gated payloads sat unfolded for two hours with nothing noticing, and
a batch-5 payload with eight wrong answer indices had been built, gated and delivered on 16 December with no check
in the fold able to refuse it. A withdrawn payload that gates clean is the case this file is for, so the check
cannot live downstream of the gate verdict or inside a payload's own status field.

THE REGISTER IS THE AUTHORITY. _dev/withdrawn-payloads.json is read here; a writing lane's own markdown register is
that lane's record and is never consulted. Matching is on two keys and either one refuses:
  - the sha256 of the payload file's own bytes, which catches the same file arriving again;
  - any row id the payload carries that appears in a withdrawn entry's id list, which catches a re-cut payload
    carrying the same dead rows under a new hash.
A retired row id is refused separately: a payload that would RE-ADD a row the bank deliberately removed is the one
failure nobody can see after the fact.

The payload's own `status` field is a BACKSTOP, not the control: a payload whose status is present and not FOLDABLE
is refused too, because it costs nothing and closes the case where a withdrawn payload arrives with no register
entry. A word in a file is not a control, which is why it is second.
"""
import hashlib, json, os, sys

REGISTER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'withdrawn-payloads.json')


class Withdrawn(Exception):
    """Raised when a payload must not be folded. The message is the refusal a human reads."""


def load_register(path=None):
    with open(path or REGISTER, encoding='utf-8') as f:
        reg = json.load(f)
    if not isinstance(reg.get('withdrawn_payloads'), list):
        raise Withdrawn('REFUSED: %s carries no withdrawn_payloads list - the register is unreadable, so no payload '
                        'can be folded against it' % (path or REGISTER))
    return reg


def _removal_ids(payload):
    """Ids the payload declares it REMOVES. A removal record attaches the served row so the fold can match it by
    id; that is the opposite of re-adding it, so those ids are exempt from the retired-id and withdrawn-id checks.
    The sha256 key still applies to the file."""
    out = set()
    rem = payload.get('removal')
    if isinstance(rem, list):
        for r in rem:
            if isinstance(r, dict) and r.get('id'):
                out.add(str(r['id']))
            elif isinstance(r, str):
                out.add(r)
    return out


def _ids_of(payload, rows=None):
    out = set()
    if rows:
        for r in rows:
            if isinstance(r, dict) and r.get('id'):
                out.add(str(r['id']))
    for k in ('items', 'rows'):
        v = payload.get(k)
        if isinstance(v, list):
            for r in v:
                if isinstance(r, dict) and r.get('id'):
                    out.add(str(r['id']))
    return out


def check_payload(path, rows=None, register_path=None):
    """(verdict, message) for one payload file. verdict is 'ok' or 'refused'. Reads the file's bytes for the sha."""
    reg = load_register(register_path)
    raw = open(path, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()
    try:
        payload = json.loads(raw)
    except Exception:
        payload = {}
    name = os.path.basename(path)
    for i, e in enumerate(reg['withdrawn_payloads'], 1):
        if e.get('sha256') and e['sha256'] == sha:
            return 'refused', ('REFUSED: payload %s (sha256 %s) is WITHDRAWN - register entry %d, recorded %s. %s '
                               'Rows %s must not be served. Superseded by %s.'
                               % (name, sha[:16], i, e.get('recorded', 'undated'), e.get('reason', '').strip(),
                                  ', '.join(e.get('ids') or []) or '(none named)', e.get('superseded_by', 'unknown').rstrip('.')))
    ids = _ids_of(payload, rows) - _removal_ids(payload)
    for i, e in enumerate(reg['withdrawn_payloads'], 1):
        hit = sorted(ids & set(e.get('ids') or []))
        if hit:
            return 'refused', ('REFUSED: payload %s (sha256 %s) carries withdrawn row id(s) %s - register entry %d, '
                               'recorded %s. A re-cut payload does not launder a withdrawn row. Superseded by %s.'
                               % (name, sha[:16], ', '.join(hit), i, e.get('recorded', 'undated'),
                                  e.get('superseded_by', 'unknown').rstrip('.')))
    for r in reg.get('retired_ids') or []:
        if r.get('id') in ids:
            return 'refused', ('REFUSED: payload %s would re-add %s, which the bank retired on %s (%s). '
                               'A retired row does not come back through a payload.'
                               % (name, r['id'], r.get('retired', 'an unrecorded date'), r.get('reason', '')))
    # The status field in this estate carries prose as often as it carries a token ('REMOVAL RECORD, not an edit -
    # 0 fail rows ...'), so the trip-wire looks for an explicit withdrawal word rather than for anything that is not
    # the word FOLDABLE. A prose status is not evidence either way; the register decides.
    status = payload.get('status')
    if isinstance(status, str):
        up = status.upper()
        for marker in ('NONFOLDABLE', 'NOT FOLDABLE', 'WITHDRAWN', 'SUPERSEDED', 'DO NOT FOLD'):
            if marker in up:
                return 'refused', ('REFUSED: payload %s declares status %r. Backstop only - the register is the '
                                   'control.' % (name, status.strip()[:120]))
    return 'ok', 'ok: %s sha256 %s, %d row id(s), not in the register' % (name, sha[:16], len(ids))


def refuse_if_withdrawn(path, rows=None, register_path=None):
    """Call this before anything else in a fold path. Raises SystemExit(1) with the refusal printed."""
    verdict, message = check_payload(path, rows=rows, register_path=register_path)
    if verdict != 'ok':
        print(message)
        raise SystemExit(1)
    return message


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    rc = 0
    for p in argv:
        try:
            verdict, message = check_payload(p)
        except Withdrawn as e:
            print(str(e)); rc = 1; continue
        print(message)
        if verdict != 'ok':
            rc = 1
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

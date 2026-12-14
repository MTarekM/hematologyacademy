#!/usr/bin/env python3
"""Refuse a publish in which a served row carries a source_page and no source string.

WHY THIS EXISTS
The 502-row citation class was closed by a payload in the week before 14 December, and it reopened
within hours on new authoring: the nine pathology rows added at z557 landed with a source_page and no
source key at all, and the first repair payload for them declared "key present, value null" when the
key was absent - so the fold would have created nine keys and the receipt would have called that ten
field writes. A class closed by a payload is not closed. It is closed when a publish refuses to carry
the defect.

THE RULE
A row with a non-empty source_page and no source string is an offender. A publish refuses if any
offender is not named in the exemption file, and it also refuses if an exempt id is no longer an
offender - a rotted exemption and an unexplained one are the same defect, and both mean the file has
stopped describing the bank.

THE EXEMPTION FILE
_dev/source-defect-exemptions.json, {"ids": {"<id>": "<reason>"}}. It exists for rows that are already
served with the defect and are waiting on a repair, so that a guard can be whole-bank from the day it
lands instead of waiting for a clean bank that may never arrive. It is not a place to park new rows.

USAGE
    from source_page_without_source import offenders, check
    bad = check(rows, exempt_path='/downloads/z299/_dev/source-defect-exemptions.json')
    # raises SystemExit on an unexempted offender or a rotted exemption
"""
import json
import os


def offenders(rows):
    """Ids of rows carrying a non-empty source_page and no non-empty source string."""
    out = []
    for r in rows:
        sp = r.get('source_page')
        s = r.get('source')
        if not sp:
            continue
        if s is None or (isinstance(s, str) and not s.strip()):
            out.append(str(r.get('id')))
    return out


def check(rows, exempt_path):
    bad = offenders(rows)
    exempt = {}
    if exempt_path and os.path.exists(exempt_path):
        with open(exempt_path, encoding='utf-8') as fh:
            exempt = (json.load(fh) or {}).get('ids') or {}
    unexempted = [i for i in bad if i not in exempt]
    rotted = [i for i in exempt if i not in bad]
    if unexempted:
        raise SystemExit('STOP: %d served row(s) carry a source_page and no source: %s. '
                         'Name each in _dev/source-defect-exemptions.json with a reason, or fix the row.'
                         % (len(unexempted), ', '.join(unexempted[:10])))
    if rotted:
        raise SystemExit('STOP: %d exemption(s) no longer describe the bank (the id is not an offender '
                         'any more): %s. Delete the stale entry rather than carrying a rule that has '
                         'stopped applying.' % (len(rotted), ', '.join(rotted[:10])))
    return bad

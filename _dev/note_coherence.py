"""Coherence rule for served distractor notes.

A distractor note is written for a wrong option. If the keyed option's own text
appears as a note's label, the notes and the answer index disagree, and the
served item argues for the right answer in the middle of a list that argues
against the wrong ones. The label is matched at a segment start only, so
"Complicated diverticulitis" is not caught by "Uncomplicated diverticulitis".

This is a hard stop, not a warning: a payload that carries one of these is not
written at all.
"""
import re


def norm(x):
    return re.sub(r'\s+', ' ', str(x or '')).strip()


def failures(items):
    out = []
    for it in items:
        opts = [norm(o) for o in (it.get('options') or [])]
        a = it.get('answer')
        if not isinstance(a, int) or isinstance(a, bool) or not (0 <= a < len(opts)):
            continue
        d = norm(it.get('distractors') or '')
        if not d:
            continue
        for seg in re.findall(r'(?:^|\. )([^.]{8,200}?):', d):
            if seg == opts[a]:
                out.append((it.get('id'), opts[a][:70]))
                break
        # shape 2: the notes paragraph opens by stating the keyed option, as prose rather than as a
        # "label: note" pair, so the loop above walks past it. s2ck-em-106 opened "Observation with
        # analgesia and a repeat radiograph in a day or two is the key." A notes paragraph that names the
        # answer before it argues anything is the same fault in a shorter and more believable form.
        first = d.split('. ')[0]
        if first.startswith(opts[a]) and not first.startswith(opts[a] + ':'):
            out.append((it.get('id'), 'the notes open by stating the keyed option: %r' % first[:70]))
    return out


def assert_clean(items, where):
    f = failures(items)
    print('coherence      %d items, %d whose notes name the keyed option as a distractor' % (len(items), len(f)))
    if f:
        for i, why in f[:20]:
            print('       FAIL %s: %r' % (i, why))
        raise SystemExit(
            'STOP: %s would ship %d item(s) whose notes argue for the right answer as though it were wrong. Nothing written.' % (where, len(f))
        )

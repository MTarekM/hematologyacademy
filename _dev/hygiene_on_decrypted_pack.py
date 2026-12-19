"""Run the v2 source-hygiene check against the DECRYPTED pack, not the plaintext chunk.

v2's rules are applied to the artefact itself: the rows the app actually reads. The
plaintext s2data chunk and the pack can diverge, so a clean chunk says nothing about
what a student's app decrypts.
"""
import json
import re

FORBIDDEN = ('/downloads', 'sha256', 'provenance:', 'Store reference:', 'C:\\\\', '/tmp/')

pack = json.load(open('/tmp/ug-pack-plain.json'))
print('population: %d rows from the decrypted pack' % len(pack))

hits = []
for r in pack:
    for field in ('source', 'source_book', 'explanation', 'stem', 'ask'):
        v = r.get(field)
        if isinstance(v, str):
            for f in FORBIDDEN:
                if f in v:
                    hits.append((r.get('id'), field, f, v[:160]))
print('rows carrying an artefact form: %d' % len(hits))
for h in hits[:10]:
    print('   %s %s %r -> %s' % h)

def empty(field):
    n = sum(1 for r in pack if not (r.get(field) or '').strip())
    return n, len(pack)

for field in ('page', 'pdf_page', 'source_book', 'source', 'ak', 'objective'):
    n, tot = empty(field)
    print('empty %-12s %5d of %d' % (field, n, tot))

# a source that is only a URL or only a label is worth seeing
url_only = [r for r in pack if isinstance(r.get('source'), str)
            and re.fullmatch(r'\s*https?://\S+\s*', r['source'])]
print('rows whose source is nothing but a URL: %d' % len(url_only))

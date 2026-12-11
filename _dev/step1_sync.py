#!/usr/bin/env python3
"""Step 1 sync: audit writer frozen chapter files against the served payload.

Read-only. Packs nothing live, writes only the diff files named by --out.

Canonical key: the writer's item id, s1-<chapter>-NNNN. On the payload side that
key lives in the field `wid`. Items without `wid` are unkeyed: they are never
matched, only reported.

Exit codes: 0 clean audit, 2 manifest verification failed, 3 payload unreadable.
"""
import argparse, ast, hashlib, json, os, sys, collections, datetime

CMP_TEXT = ('topic', 'stem', 'ask', 'explanation', 'answer')
CMP_CODES = ('faS', 'faL', 'faC', 'faH', 'faK')
KEY_FIELD = 'wid'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def norm(value):
    return ' '.join(str(value if value is not None else '').split()).lower()


def as_list(value):
    if isinstance(value, list):
        return [norm(v) for v in value]
    if isinstance(value, str):
        text = value.strip()
        if text.startswith('['):
            try:
                parsed = ast.literal_eval(text)
                if isinstance(parsed, (list, tuple)):
                    return [norm(v) for v in parsed]
            except Exception:
                pass
        return [norm(text)]
    return []


def option_kind(value):
    if isinstance(value, list):
        return 'list'
    if isinstance(value, str) and value.strip().startswith('['):
        return 'stringified-list'
    if isinstance(value, str):
        return 'string'
    return type(value).__name__


def load_payload(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    start, end = text.find('['), text.rfind(']')
    if start < 0 or end < 0:
        print('payload: no JSON array found in %s' % path, file=sys.stderr)
        sys.exit(3)
    items = json.loads(text[start:end + 1])
    if not isinstance(items, list) or not items:
        print('payload: array empty or not a list', file=sys.stderr)
        sys.exit(3)
    return items


def field_diff(writer_item, payload_item):
    changed = []
    for field in CMP_TEXT:
        if norm(writer_item.get(field)) != norm(payload_item.get(field)):
            changed.append(field)
    if as_list(writer_item.get('options')) != as_list(payload_item.get('options')):
        changed.append('options')
    for field in CMP_CODES:
        if str(writer_item.get(field) or '') != str(payload_item.get(field) or ''):
            changed.append(field)
    return changed


def verdict_state(item):
    status = norm(item.get('status'))
    if status and status != 'unreviewed':
        return 'reviewed'
    if item.get('verdict_file') or item.get('reviewer'):
        return 'reviewed'
    return 'unreviewed'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--payload', required=True)
    ap.add_argument('--base', help='payload at the last sync, for three-way attribution')
    ap.add_argument('--out', required=True, help='output prefix, .md and .json are written')
    ap.add_argument('--stem-preview', type=int, default=95)
    args = ap.parse_args()

    manifest = json.load(open(args.manifest, encoding='utf-8'))
    problems = []
    for entry in manifest['chapters']:
        path = entry['path']
        if not os.path.exists(path):
            problems.append('%s: missing %s' % (entry['chapter'], path))
            continue
        size, digest = os.path.getsize(path), sha256(path)
        if size != entry['byte_size']:
            problems.append('%s: size %d != manifest %d' % (entry['chapter'], size, entry['byte_size']))
        if digest != entry['sha256']:
            problems.append('%s: sha256 %s != manifest %s' % (entry['chapter'], digest, entry['sha256']))
    if problems:
        print('MANIFEST VERIFICATION FAILED', file=sys.stderr)
        for line in problems:
            print('  ' + line, file=sys.stderr)
        sys.exit(2)

    payload = load_payload(args.payload)
    base_items = load_payload(args.base) if args.base else None
    base_by_wid = {}
    if base_items:
        for item in base_items:
            if item.get(KEY_FIELD):
                base_by_wid[str(item[KEY_FIELD])] = item

    writer = []            # (chapter, version, item)
    for entry in manifest['chapters']:
        items = json.load(open(entry['path'], encoding='utf-8'))
        for item in items:
            if isinstance(item, dict):
                writer.append((entry['chapter'], entry['version'], item))

    payload_by_wid = {}
    for item in payload:
        wid = item.get(KEY_FIELD)
        if wid:
            payload_by_wid[str(wid)] = item

    payload_stem_index = collections.defaultdict(list)
    for item in payload:
        if not item.get(KEY_FIELD):
            payload_stem_index[norm(item.get('stem'))].append(item)

    writer_stem_index = collections.defaultdict(list)
    for chapter, version, item in writer:
        writer_stem_index[norm(item.get('stem'))].append((chapter, item))

    classes = collections.Counter()
    writer_rows, payload_rows, conflicts = [], [], []
    mergeable = []
    duplicate_ids = collections.Counter()
    for chapter, version, item in writer:
        wid = str(item.get('id') or '')
        duplicate_ids[wid] += 1
        row = {
            'chapter': chapter, 'version': version, 'wid': wid,
            'topic': item.get('topic') or '', 'answer': str(item.get('answer') or ''),
            'verdict': verdict_state(item), 'stem': item.get('stem') or '',
        }
        if wid and wid in payload_by_wid:
            target = payload_by_wid[wid]
            changed = field_diff(item, target)
            if not changed:
                label = 'identical'
            elif base_items is None or wid not in base_by_wid:
                label = 'conflict'
                conflicts.append({'kind': 'no-base', 'wid': wid, 'chapter': chapter,
                                  'fields': changed, 'writer': item, 'payload': target})
            else:
                base_item = base_by_wid[wid]
                writer_moved = bool(field_diff(base_item, item))
                payload_moved = bool(field_diff(base_item, target))
                if writer_moved and payload_moved:
                    label = 'conflict'
                    conflicts.append({'kind': 'both-changed', 'wid': wid, 'chapter': chapter,
                                      'fields': changed, 'writer': item, 'payload': target})
                elif writer_moved:
                    label = 'changed-in-writer'
                elif payload_moved:
                    label = 'changed-in-payload'
                else:
                    label = 'conflict'
                    conflicts.append({'kind': 'unattributable', 'wid': wid, 'chapter': chapter,
                                      'fields': changed, 'writer': item, 'payload': target})
            row['class'] = label
            row['fields'] = changed
        elif norm(item.get('stem')) in payload_stem_index:
            row['class'] = 'conflict'
            row['fields'] = ['stem']
            conflicts.append({'kind': 'unkeyed-stem-collision', 'wid': wid, 'chapter': chapter,
                              'fields': ['stem'], 'writer': item,
                              'payload': payload_stem_index[norm(item.get('stem'))][0]})
        else:
            row['class'] = 'only-in-writer'
        classes[row['class']] += 1
        writer_rows.append(row)
        if row['class'] == 'only-in-writer' and row['verdict'] == 'reviewed':
            mergeable.append(row)

    for item in payload:
        wid = str(item.get(KEY_FIELD) or '')
        row = {'n': str(item.get('n') or ''), 'wid': wid, 'id': str(item.get('id') or ''),
               'topic': item.get('topic') or '', 'stem': item.get('stem') or ''}
        if wid and wid in {str(w.get('id')) for _, _, w in writer}:
            row['class'] = 'joined'
        elif norm(item.get('stem')) in writer_stem_index:
            row['class'] = 'conflict'
        else:
            row['class'] = 'only-in-payload'
        classes[row['class']] += 1
        payload_rows.append(row)

    option_census = collections.Counter(option_kind(w.get('options')) for _, _, w in writer)
    payload_option_census = collections.Counter(option_kind(p.get('options')) for p in payload)
    payload_ids = collections.Counter(str(p.get('id')) for p in payload if p.get('id'))
    max_n = max(int(p['n']) for p in payload)
    missing_chapter = [(c, w.get('id')) for c, _, w in writer if not w.get('chapter')]
    dup = {k: v for k, v in duplicate_ids.items() if v > 1}

    summary = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'payload': {'path': args.payload, 'byte_size': os.path.getsize(args.payload),
                    'sha256': sha256(args.payload), 'items': len(payload),
                    'with_wid': len(payload_by_wid), 'max_n': max_n, 'next_free_n': max_n + 1},
        'manifest': manifest,
        'writer_items': len(writer),
        'classes': dict(classes),
        'writer_classes': dict(collections.Counter(r['class'] for r in writer_rows)),
        'payload_classes': dict(collections.Counter(r['class'] for r in payload_rows)),
        'mergeable': len(mergeable),
        'refused_unreviewed': sum(1 for r in writer_rows if r['verdict'] == 'unreviewed'),
        'conflicts': len(conflicts),
        'duplicate_writer_ids': dup,
        'writer_items_without_chapter': len(missing_chapter),
        'options_type_writer': dict(option_census),
        'options_type_payload': dict(payload_option_census),
        'payload_id_prefixes': dict(collections.Counter(
            __import__('re').sub(r'-?\d+$', '', k) for k in payload_ids)),
    }
    json.dump({'summary': summary, 'writer_rows': writer_rows, 'payload_rows': payload_rows,
               'conflicts': conflicts},
              open(args.out + '.json', 'w', encoding='utf-8'), indent=1)

    L = []
    add = L.append
    add('# Step 1 sync audit')
    add('')
    add('Run %s. Read-only: no build, no deploy, nothing written outside this file.' % summary['generated_at'])
    add('')
    add('## Payload')
    add('')
    add('| item | value |')
    add('|---|---|')
    add('| file | %s |' % args.payload)
    add('| bytes | %s |' % format(summary['payload']['byte_size'], ','))
    add('| sha256 | %s |' % summary['payload']['sha256'])
    add('| items | %d |' % len(payload))
    add('| items carrying the key field `%s` | %d |' % (KEY_FIELD, len(payload_by_wid)))
    add('| highest n | %s |' % max_n)
    add('| next free n | %s |' % (max_n + 1))
    add('')
    add('## Frozen files packed from')
    add('')
    add('| chapter | version | Drive id | bytes | sha256 | items |')
    add('|---|---|---|---|---|---|')
    for entry in manifest['chapters']:
        add('| %s | %s | %s | %s | %s | %d |' % (
            entry['chapter'], entry['version'], entry.get('drive_id', ''),
            format(entry['byte_size'], ','), entry['sha256'], entry['items']))
    add('')
    add('Writer items read: %d.' % len(writer))
    add('')
    add('## Classes')
    add('')
    add('| class | writer items | payload items |')
    add('|---|---|---|')
    for name in ('identical', 'changed-in-writer', 'changed-in-payload', 'conflict',
                 'only-in-writer', 'only-in-payload', 'joined'):
        add('| %s | %d | %d |' % (name, summary['writer_classes'].get(name, 0),
                                  summary['payload_classes'].get(name, 0)))
    add('')
    add('Conflicts: %d. Every conflict is listed below with both versions; none was resolved.' % len(conflicts))
    add('')
    add('## What a merge could take')
    add('')
    add('Writer items with a review verdict: %d of %d. Items still `unreviewed` are refused by the merge, '
        'not carried.' % (len(mergeable), len(writer)))
    add('')
    if missing_chapter:
        add('Writer items with no chapter field: %d (%s).' % (
            len(missing_chapter), ', '.join('%s:%s' % (c, i) for c, i in missing_chapter[:12])))
    if dup:
        add('Duplicate writer ids: %s.' % json.dumps(dup))
    add('Options field shape, writer: %s. Payload: %s.' % (
        json.dumps(summary['options_type_writer']), json.dumps(summary['options_type_payload'])))
    add('')
    if conflicts:
        add('## Conflicts, both versions shown')
        add('')
        for c in conflicts[:200]:
            add('### %s (%s, %s)' % (c['wid'], c['chapter'], c['kind']))
            add('')
            add('- fields differing: %s' % ', '.join(c['fields']))
            add('- writer stem: %s' % norm(c['writer'].get('stem'))[:300])
            add('- payload stem: %s' % norm(c['payload'].get('stem'))[:300])
            add('- writer options: %s' % json.dumps(as_list(c['writer'].get('options')))[:300])
            add('- payload options: %s' % json.dumps(as_list(c['payload'].get('options')))[:300])
            add('- writer answer: %s, payload answer: %s' % (c['writer'].get('answer'), c['payload'].get('answer')))
            add('')
    add('## Every writer item, by chapter')
    add('')
    by_chapter = collections.defaultdict(list)
    for row in writer_rows:
        by_chapter[row['chapter']].append(row)
    for chapter in sorted(by_chapter):
        rows = by_chapter[chapter]
        add('### %s (%d items, %s)' % (chapter, len(rows), rows[0]['version']))
        add('')
        add('| id | class | key | verdict | topic | stem |')
        add('|---|---|---|---|---|---|')
        for row in rows:
            add('| %s | %s | %s | %s | %s | %s |' % (
                row['wid'], row['class'], row['answer'], row['verdict'],
                (row['topic'] or '')[:48].replace('|', '/'),
                norm(row['stem'])[:args.stem_preview].replace('|', '/')))
        add('')
    add('## Every payload item')
    add('')
    add('| n | id | key field | class | topic | stem |')
    add('|---|---|---|---|---|---|')
    for row in payload_rows:
        add('| %s | %s | %s | %s | %s | %s |' % (
            row['n'], row['id'], row['wid'], row['class'],
            (row['topic'] or '')[:40].replace('|', '/'), norm(row['stem'])[:80].replace('|', '/')))
    add('')
    open(args.out + '.md', 'w', encoding='utf-8').write('\n'.join(L))

    print(json.dumps({k: summary[k] for k in ('writer_items', 'classes', 'mergeable',
                                              'refused_unreviewed', 'conflicts',
                                              'writer_classes', 'payload_classes',
                                              'options_type_writer', 'options_type_payload',
                                              'duplicate_writer_ids',
                                              'writer_items_without_chapter')}, indent=1))
    print('wrote %s.md and %s.json' % (args.out, args.out))


if __name__ == '__main__':
    main()

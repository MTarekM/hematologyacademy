# Rule: file names in a commit message come from meta.json after the write

Written after a real miss on 2026-12-15, as a rule rather than an incident report.

A fold script that rebuilds a pack prints its part names twice: once in a dry run, and once in the
run that writes. The two are different, because each part is encrypted with a fresh random IV, so the
ciphertext - and therefore `sha256(ciphertext)[:16].bin` - changes on every run. A dry-run name is a
prediction; only the written name is a record.

What went wrong: commit dbfad5a named `799ac1e329384fc5.bin` and `78eee16c4adbf4dc.bin` in its message
- the dry run's names - while carrying `7b11bbb30e64b516.bin` and `dcf2a33a401d2ec2.bin`. The commit
named two files it did not contain and failed to name the two it did. Nothing on the site was wrong;
the record of what shipped was.

The rule:

1. After `--write`, read the part names out of `meta.json`, not out of the run's stdout and never out
   of a dry run.
2. Put those names in the commit message, and stage the files by the same list.
3. Before committing, check both ways: `git show --name-only` against the message, and the message
   against `git show --name-only`. A name in one and not the other is the failure this rule prevents.
4. A message that is already pushed is corrected by a follow-up commit of record, never by a
   force-push.

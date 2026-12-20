# Correction: the l part names in dbfad5a's message are the dry run's, not the commit's

The commit message for dbfad5a (ten Worden edition prints, z636) names the rebuilt l pack as
`799ac1e329384fc5.bin` 4,194,336 B and `78eee16c4adbf4dc.bin` 1,266,222 B. Those are the part names
printed by the dry run of `wordenprints10_fold-2026-12-15.py`, which encrypts with fresh random IVs
and therefore produces different ciphertext, and different names, on every run.

The parts actually written, committed and served by z636 are:

  l part 1  `7b11bbb30e64b516.bin`  4,194,336 B
  l part 2  `dcf2a33a401d2ec2.bin`  1,266,222 B

Both hash to the `h` recorded for them in meta.json, and both were fetched from the origin and
decrypted on the z636 read-back, which returned 419 catalogue records.

Nothing else in the message is wrong: 20 dl: parts, the ten md-<key> entries and their group and
subgroup are as written, and every file the commit carries is named in it except these two, which it
named under their dry-run names instead. This note is the correction of record; history is not
rewritten.

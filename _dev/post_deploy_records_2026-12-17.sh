#!/bin/sh
# Regenerate the records that must be read from the origin, after a deploy has landed.
# served-counts.json counts bytes fetched from the origin, so it can only be written once the build
# that carries the parts is serving; running it before the push stamps the previous build's numbers.
set -e
cd /downloads/z299
python3 _dev/served_counts.py
python3 _dev/stamp_bank_records.py --write
python3 _dev/assert_palette_2026-12-17.py
echo "post-deploy records written; review the diff before the next push"

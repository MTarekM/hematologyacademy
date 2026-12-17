#!/bin/sh
# Regenerate the records that must be read from the origin, after a deploy has landed.
# One tool measures the origin once and writes all four records - meta.json, banks.json, served-bank.json,
# served-counts.json - with one stamp, then one assertion checks them against the served page. Three writers
# on three schedules is how they disagreed three ways on 2026-12-17.
set -e
cd /downloads/z299
python3 _dev/served_records_2026-12-17.py --write
python3 _dev/assert_records_agree_2026-12-17.py
python3 _dev/assert_palette_2026-12-17.py
echo "post-deploy records written; review the diff before the next push"

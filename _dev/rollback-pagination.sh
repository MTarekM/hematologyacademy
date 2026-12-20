#!/bin/sh
# Roll the pagination build (8b796e3) back to the ASH-fold build, forward-only.
# Target: entry-8a9968b889e28ecf.js -> app-db9c4608f36ed6e4.js (ASH 663 items + hoist + install-prompt gate).
# Both target files are already served (200, sha matches). No asset upload needed.
# Run from /downloads/z299. Does not push; commit and push are separate and explicit.
set -e
cd /downloads/z299
git checkout HEAD -- index.html build.json version.json
sed -i 's#entry-1427f788fedf86a7\.js#entry-8a9968b889e28ecf.js#g' index.html
jq -c '.entry="assets/entry-8a9968b889e28ecf.js"
      | .entryImportMap |= map_values("./assets/entry-8a9968b889e28ecf.js")
      | .at=(now|strftime("%Y-%m-%dT%H:%M:%SZ"))' build.json > /tmp/bj && mv /tmp/bj build.json
jq -c '.entry="assets/entry-8a9968b889e28ecf.js"
      | .at=(now|strftime("%Y-%m-%dT%H:%M:%SZ"))' version.json > /tmp/vj && mv /tmp/vj version.json
echo "index refs:"; grep -o 'assets/entry-[a-f0-9]*\.js' index.html | sort | uniq -c
echo "build entry: $(jq -r .entry build.json) importmap: $(jq -r '.entryImportMap|to_entries[0].value' build.json)"
echo "version entry: $(jq -r .entry version.json)"

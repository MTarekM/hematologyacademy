#!/bin/sh
# Full part pass over the served store: every part meta.json names, fetched once, four at a time.
# Prints "<n> of <m> checked, all 200" or the failures, and exits non-zero if any part is not 200.
# It exists so the audit's full coverage is one command rather than a remembered xargs line.
set -u
O="https://mtarekm.github.io/hematologyacademy"
T=$(mktemp -d)
curl -s "$O/meta.json?cb=$$" -o "$T/meta.json" || { echo "meta.json fetch failed"; exit 1; }
jq -r 'paths(scalars) as $p | getpath($p) | strings' "$T/meta.json" | grep -o '[0-9a-f]\{16\}\.bin' | sort -u > "$T/parts.txt"
m=$(wc -l < "$T/parts.txt")
cat > "$T/one.sh" <<'EOS'
#!/bin/sh
c=$(curl -s -o /dev/null -w '%{http_code}' --max-time 25 "https://mtarekm.github.io/hematologyacademy/$1")
echo "$c $1"
EOS
chmod +x "$T/one.sh"
xargs -a "$T/parts.txt" -P 4 -n 1 "$T/one.sh" > "$T/out.txt" 2>/dev/null
n=$(wc -l < "$T/out.txt")
bad=$(awk '$1!="200"' "$T/out.txt")
if [ -z "$bad" ]; then echo "$n of $m checked, all 200"; rm -rf "$T"; exit 0; fi
# ONE RETRY PASS, spaced: the origin answers a lone 503 under a burst and then serves the same part
# fine, so a single non-200 is retried before it is called a failure. Persistent failures still exit 1.
echo "retrying $(echo "$bad" | wc -l) non-200 part(s) once:"
echo "$bad" | awk '{print $2}' > "$T/retry.txt"
sleep 2
xargs -a "$T/retry.txt" -P 1 -n 1 "$T/one.sh" > "$T/retry-out.txt" 2>/dev/null
still=$(awk '$1!="200"' "$T/retry-out.txt")
if [ -z "$still" ]; then echo "$n of $m checked, all 200 after one retry of $(wc -l < "$T/retry.txt")"; rm -rf "$T"; exit 0; fi
echo "$n of $m checked, still failing after a retry:"; echo "$still"; rm -rf "$T"; exit 1

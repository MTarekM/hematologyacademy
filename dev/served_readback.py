#!/usr/bin/env python3
"""Read back what the site actually serves, from the site.

Fetches index.html, resolves the scripts it references, and reports for each:
byte size, md5, whether the name equals its own md5 prefix, and, for the Step 1
chunk and the registry, the item count parsed out of the served bytes.

Optionally compares a served file against a local build file byte for byte.

usage: served_readback.py [--base URL] [--compare NAME=LOCALPATH ...] [--dump DIR]
"""
import argparse, hashlib, json, os, re, sys, urllib.request

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()

def parse_ugdata(raw):
    s = raw.decode("utf-8", "replace")
    m = re.search(r"__UGDATA\s*=\s*", s)
    if not m: return None
    try: return json.JSONDecoder().raw_decode(s[m.end():])[0]
    except Exception: return None

def parse_registry(raw):
    s = raw.decode("utf-8", "replace")
    m = re.search(r"__REGISTRY\s*=\s*", s)
    if not m: return None
    try: return json.JSONDecoder().raw_decode(s[m.end():])[0]
    except Exception: return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://mtarekm.github.io/hematologyacademy/")
    ap.add_argument("--compare", action="append", default=[], help="NAME=LOCALPATH")
    ap.add_argument("--dump", default="")
    a = ap.parse_args()
    base = a.base if a.base.endswith("/") else a.base + "/"
    html = get(base).decode("utf-8", "replace")
    print(f"index.html: {len(html.encode())} bytes, http 200")
    srcs = re.findall(r'src="\./([^"]+)"', html)
    print("scripts referenced:", ", ".join(srcs))
    compares = {}
    for c in a.compare:
        k, _, p = c.partition("="); compares[k] = p
    for name in srcs:
        try: raw = get(base + name)
        except Exception as e:
            print(f"  {name}: FETCH FAILED {e}"); continue
        md5 = hashlib.md5(raw).hexdigest()
        stem = name.rsplit(".", 1)[0]
        named_ok = stem.endswith(md5[:8])
        line = f"  {name}: {len(raw)} bytes md5 {md5} name_matches_md5={named_ok}"
        ug = parse_ugdata(raw)
        if isinstance(ug, list):
            ids = [i.get("id") for i in ug if isinstance(i, dict)]
            line += f" items={len(ug)} unique_ids={len(set(ids))} first={ids[0] if ids else '-'} last={ids[-1] if ids else '-'}"
        reg = parse_registry(raw)
        if isinstance(reg, dict):
            line += f" registry_items={reg.get('items')} generated_by={reg.get('generated_by')}"
        if name in compares and os.path.exists(compares[name]):
            local = open(compares[name], "rb").read()
            line += f" local_match={raw == local} (local {len(local)} bytes md5 {hashlib.md5(local).hexdigest()})"
        print(line)
        if a.dump:
            out = os.path.join(a.dump, name)
            os.makedirs(os.path.dirname(out) or a.dump, exist_ok=True)
            open(out, "wb").write(raw)
    return 0

if __name__ == "__main__":
    sys.exit(main())

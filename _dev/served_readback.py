#!/usr/bin/env python3
"""Read back what the site actually serves, from the site.

Fetches index.html, resolves the scripts it references, and reports for each:
byte size, md5, whether the name equals its own md5 prefix, and, for the Step 1
chunk and the registry, the item count parsed out of the served bytes.

Optionally compares a served file against a local build file byte for byte.

usage: served_readback.py [--base URL] [--compare NAME=LOCALPATH ...] [--dump DIR]

Also resolves the App chunk the entry imports and checks the two numbers a student
reads there, because both are build-time values that no amount of local testing
proves are on the site: the footer build label must name the build version.json
names, and the usmle1 station's pool sentence must equal the number of items the
served data chunk actually holds, with mock.count and mock.minutes following the
station's own stated rule. Exits 1 if either disagrees.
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

POOL_RE = re.compile(rb"Pool: the undergraduate items already in the bank, (\d+) of them\.")
MOCK_RE = re.compile(rb"pick:e=>e\.sec===" + b"`ug`" + rb",mock:\{count:(\d+),minutes:(\d+)\}")
RULE_RE = re.compile(rb"a third of the pool capped at (\d+), at (\d+) seconds a question")
FOOT_RE = re.compile(rb"Build (z[0-9]+) \xc2\xb7")


def check_app(base, entry_raw, served_items, version, expect_items):
    """Two groups, because two different pushes move them.

    content: the footer label names the build version.json names, and the served data
             chunk holds the items it says it holds. A content push moves these.
    rule:    the station's pool sentence equals the served item count, and its mock
             numbers follow the rule the bundle states. Only an app-chunk change moves
             these, because the sentence lives in the app chunk and the data push does
             not rewrite it.
    """
    content_ok, rule_ok = True, True
    refs = sorted(set(re.findall(rb"App-[0-9a-f]{8}", entry_raw)))
    print("  app chunks the entry imports:", ", ".join(r.decode() for r in refs))
    for ref in refs:
        url = base + "assets/" + ref.decode() + ".js"
        try:
            raw = get(url)
        except Exception as e:
            print("    %s: FETCH FAILED %s" % (ref.decode(), e))
            content_ok = rule_ok = False; continue
        md5 = hashlib.md5(raw).hexdigest()
        print("    %s.js: %d bytes md5 %s name_matches_md5=%s"
              % (ref.decode(), len(raw), md5, md5.startswith(ref.decode().split("-")[1])))
        foot = FOOT_RE.findall(raw)
        want = version.get("build")
        print("    footer label %s (version.json build %s)"
              % ([f.decode() for f in foot] or "none", want))
        if not foot or (want and foot[0].decode() != want):
            print("    FAIL content: footer label does not name the build version.json names")
            content_ok = False
        pool = POOL_RE.findall(raw)
        mock = MOCK_RE.findall(raw)
        rules = sorted(set(RULE_RE.findall(raw)))
        if len(pool) != 1 or len(mock) != 1 or len(rules) != 1:
            print("    FAIL rule: station needle: %d pool sentences, %d pick+mock, %d rules"
                  % (len(pool), len(mock), len(rules)))
            rule_ok = False
            continue
        stated, count, minutes = int(pool[0]), int(mock[0][0]), int(mock[0][1])
        cap, secs = int(rules[0][0]), int(rules[0][1])
        if served_items is None:
            print("    station pool sentence says %d, served item count unknown" % stated)
            continue
        want_count = min(-(-served_items // 3), cap)
        want_minutes = -(-want_count * secs // 60)
        print("    station sentence: %d of them, mock %d questions in %d minutes" % (stated, count, minutes))
        print("    served chunk holds %d items, rule %d capped at %d at %ds gives %d questions in %d minutes"
              % (served_items, -(-served_items // 3), cap, secs, want_count, want_minutes))
        if stated != served_items:
            print("    FAIL rule: pool sentence says %d, served chunk holds %d" % (stated, served_items))
            rule_ok = False
        if count != want_count or minutes != want_minutes:
            print("    FAIL rule: mock numbers do not follow the station's own rule")
            rule_ok = False
    return content_ok, rule_ok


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
    ap.add_argument("--expect-items", type=int, help="item count the pushed bank should serve")
    ap.add_argument("--require", choices=["content", "rule", "both"], default="both",
                    help="which gate this push has to pass")
    a = ap.parse_args()
    base = a.base if a.base.endswith("/") else a.base + "/"
    html = get(base).decode("utf-8", "replace")
    print(f"index.html: {len(html.encode())} bytes, http 200")
    srcs = re.findall(r'src="\./([^"]+)"', html)
    print("scripts referenced:", ", ".join(srcs))
    version = {}
    try:
        version = json.loads(get(base + "version.json").decode("utf-8", "replace"))
        print("version.json: build %s" % version.get("build"))
    except Exception as e:
        print("version.json: FETCH FAILED %s" % e)
    entry_raw, served_items = None, None
    data_ok = True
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
        if isinstance(ug, list):
            served_items = len(ug)
            if a.expect_items is not None and len(ug) != a.expect_items:
                print("  FAIL content: served chunk holds %d items, expected %d" % (len(ug), a.expect_items))
                data_ok = False
        if name.startswith("assets/index-"):
            entry_raw = raw
        if a.dump:
            out = os.path.join(a.dump, name)
            os.makedirs(os.path.dirname(out) or a.dump, exist_ok=True)
            open(out, "wb").write(raw)
    content_ok, rule_ok = True, True
    if entry_raw is not None:
        print("app-side checks:")
        content_ok, rule_ok = check_app(base, entry_raw, served_items, version, a.expect_items)
    else:
        print("app-side checks: no entry found, skipped")
    content_ok = content_ok and data_ok
    print("CONTENT: %s" % ("PASS" if content_ok else "FAIL"))
    print("RULE:    %s" % ("PASS" if rule_ok else "FAIL"))
    need = {"content": content_ok, "rule": rule_ok, "both": content_ok and rule_ok}[a.require]
    print("RESULT: %s (required: %s)" % ("PASS" if need else "FAIL", a.require))
    return 0 if need else 1

if __name__ == "__main__":
    sys.exit(main())

"""Append a row to the publication register, derived from the SERVED bytes.

The register is history: one row per publish, written from what the site actually
served, never from what the tree intended to serve. A row is appended, never edited;
a wrong row gets a correcting row that names the one it corrects.

Usage, from the repo root:
    python3 _dev/register_row.py --build z299 --commit 62f2bc9 --source deploy
    python3 _dev/register_row.py --build z296 --commit 5e904d0 --source reconstructed \
        --entry assets/index-7f027c14.js --at 2026-12-11T12:18:08Z

Everything the row carries except build, commit and source is fetched and hashed from
the served site at the moment it runs, so a row cannot describe a state that was never
served.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import urllib.request

SITE = "https://mtarekm.github.io/hematologyacademy/"
REGISTER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "publication-register.json")


def get(url, cache_bust=True):
    if cache_bust:
        url += ("&" if "?" in url else "?") + "_=%d" % int(__import__("time").time() * 1000)
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "Pragma": "no-cache"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def sha256_of(url):
    b = get(url)
    return hashlib.sha256(b).hexdigest(), len(b)


def derive(build, entry_override=None):
    """Read the served site and return the row's measured half."""
    html = get(SITE).decode("utf8", "replace")
    served_build = re.search(r'name="ha-build"\s+content="([^"]+)"', html)
    served_entry = re.search(r'name="ha-entry"\s+content="\.?/?([^"]+)"', html)
    version = json.loads(get(SITE + "version.json"))
    row = {
        "build": served_build.group(1) if served_build else None,
        "entry": (served_entry.group(1) if served_entry else None),
        "version_json": version,
        "chunks": [],
        "assets": [],
    }
    for m in re.finditer(r'src="\.?/?([A-Za-z0-9._-]+\.js)"', html):
        name = m.group(1)
        digest, size = sha256_of(SITE + name)
        row["chunks"].append({"file": name, "sha256": digest, "bytes": size})
    # the module graph: entry -> app chunk -> pointer
    if row["entry"]:
        ent_name = row["entry"].split("/")[-1]
        digest, size = sha256_of(SITE + "assets/" + ent_name)
        row["assets"].append({"file": "assets/" + ent_name, "sha256": digest, "bytes": size})
        ent = get(SITE + "assets/" + ent_name).decode("utf8", "replace")
        app = re.search(r'"(\./App-[A-Za-z0-9]+\.js)"', ent)
        if app:
            a = app.group(1)[2:]
            digest, size = sha256_of(SITE + "assets/" + a)
            row["assets"].append({"file": "assets/" + a, "sha256": digest, "bytes": size})
    ptr = None
    try:
        ptr = get(SITE + "assets/entry.js").decode("utf8", "replace")
        digest, size = sha256_of(SITE + "assets/entry.js")
        row["assets"].append({"file": "assets/entry.js", "sha256": digest, "bytes": size, "body": ptr})
    except Exception as exc:  # absent before z298, and that is a fact about the row
        row["assets"].append({"file": "assets/entry.js", "absent": str(exc)[:80]})
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True, help="build id this row records")
    ap.add_argument("--commit", required=True, help="commit sha that published it")
    ap.add_argument("--source", required=True, choices=["deploy", "manual", "reconstructed"],
                    help="how the row was obtained: deploy job success, a manual publish, or "
                         "reconstructed after the fact from bytes still being served")
    ap.add_argument("--at", default=None, help="UTC publish time; omit to use now")
    ap.add_argument("--note", default=None)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    measured = derive(args.build)
    if measured["build"] != args.build:
        print("REFUSED: the site serves build %s, not %s - a row must describe what is served"
              % (measured["build"], args.build))
        return 1

    path = os.path.normpath(REGISTER)
    reg = {"register": "publication-register", "append_only": True,
           "rule": "one row per publish, derived from the served bytes; a wrong row gets a "
                   "correcting row that names it, never an edit",
           "rows": []}
    if os.path.exists(path):
        reg = json.load(io.open(path, encoding="utf8"))
    row = {
        "build": args.build,
        "commit": args.commit,
        "at": args.at or __import__("datetime").datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": args.source,
        "entry": measured["entry"],
        "version_json": measured["version_json"],
        "chunks": measured["chunks"],
        "assets": measured["assets"],
        "items": {"note": "item counts are per chunk and are not derivable from a hash; "
                          "a row records them only where a gate measured them in the same run"},
    }
    if args.note:
        row["note"] = args.note
    reg["rows"].append(row)
    if args.dry:
        print(json.dumps(row, indent=1))
        return 0
    io.open(path, "w", encoding="utf8").write(json.dumps(reg, indent=1) + "\n")
    print("appended row %d: %s %s (%s)" % (len(reg["rows"]), args.build, args.commit, args.source))
    for c in row["chunks"]:
        print("  chunk %-24s %s %10d" % (c["file"], c["sha256"][:16], c["bytes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

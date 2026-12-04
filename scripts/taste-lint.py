#!/usr/bin/env python3
"""Taste lint: the product lead's design rules that code can catch.

The rules and their reasons live in .claude/skills/design/references/taste.md.
This script only checks the mechanical ones:

  T1  no thick left-border accent stripes (2px or more) on cards, chips or rows
  T2  blur comes from a token, never a raw backdrop-filter blur:
      var(--glass-blur) for glass panes, var(--scrim-blur) for full-screen backdrops
  T3  no "You're here" chips on a trail or map (src/riffs/): where you are shows by the object itself

Usage:
  scripts/taste-lint.py               lint frontend/ (tracked .css/.tsx/.jsx)
  scripts/taste-lint.py FILE...       lint these files
  scripts/taste-lint.py --self-test   prove each rule still fires
Exit 1 on any finding.
"""
import re
import subprocess
import sys

RULES = [
    ("T1", "thick left stripe: use a quieter cue (taste.md > Layout)",
     re.compile(r"border-left(?:-width)?\s*:\s*[2-9]\d*(?:\.\d+)?px"
                r"|borderLeft(?:Width)?\s*:\s*['\"]?[2-9]\d*px"
                r"|\bborder-l-[2-8]\b")),
    ("T2", "raw glass blur: use var(--glass-blur) (taste.md > Surfaces)",
     re.compile(r"backdrop-?filter\s*:\s*['\"]?blur\(\s*\d", re.I)),
    ("T3", "you're-here chip: make the object itself the loud one (taste.md > Layout)",
     re.compile(r">\s*You[’']re here\s*<", re.I)),
]

# The tokens' own definitions are allowed, and so is a line marked
# "taste-lint: ok" with a reason (e.g. a connector line that is not a stripe).
ALLOW = re.compile(r"--(?:glass|scrim)-blur\s*:|taste-lint:\s*ok")


def lint_text(path, text):
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        if ALLOW.search(line):
            continue
        for rid, msg, rx in RULES:
            if rid == "T3" and "src/riffs/" not in path and path != "t":
                continue
            if rx.search(line):
                found.append(f"{path}:{n}: {rid} {msg}")
    return found


def tracked_files():
    out = subprocess.run(["git", "ls-files", "frontend"], capture_output=True,
                         text=True, check=True).stdout.split()
    return [f for f in out if f.endswith((".css", ".tsx", ".jsx", ".scss"))]


def self_test():
    cases = {
        ".a { border-left: 3px solid var(--accent); }": "T1",
        "style={{ borderLeft: '4px solid red' }}": "T1",
        '<div className="border-l-4">': "T1",
        ".b { backdrop-filter: blur(8px); }": "T2",
        "-webkit-backdrop-filter: blur(16px);": "T2",
        '<span className="pl-here">You’re here</span>': "T3",
    }
    clean = [
        ".a { border-left: 1px solid var(--glass-line); }",
        ".b { backdrop-filter: var(--glass-blur); }",
        "--glass-blur: blur(20px) saturate(1.6);",
        "--scrim-blur: blur(8px);",
        ".c::before { /* taste-lint: ok, connector */ border-left: 2px solid; }",
    ]
    ok = True
    for text, rid in cases.items():
        got = lint_text("t", text)
        if not any(f" {rid} " in g for g in got):
            print(f"FAIL: {rid} did not fire on: {text}")
            ok = False
    for text in clean:
        if lint_text("t", text):
            print(f"FAIL: false positive on: {text}")
            ok = False
    print("self-test ok" if ok else "self-test failed")
    return 0 if ok else 1


def main(argv):
    if argv[:1] == ["--self-test"]:
        return self_test()
    files = argv or tracked_files()
    found = []
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            found += lint_text(f, fh.read())
    for line in found:
        print(line)
    print(f"{len(found)} finding(s) in {len(files)} file(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

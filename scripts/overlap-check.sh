#!/usr/bin/env bash
# Keeps streams from repeating each other's work (D007). Run at every standup and before opening a branch.
# For every open remote branch it lists the files changed since it left origin/main and maps them to
# streams with ops/streams.yaml.
#   FAIL  the same file is changed on two open branches (two people doing one thing)
#   WARN  a wbs/<n>.* branch edits paths another stream owns (file a task to that owner instead)
#   WARN  an open branch that does not follow wbs/<stream>.<package>-<slug>
#   WARN  a path no stream owns (add it to ops/streams.yaml)
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
git fetch -q --prune origin 2>/dev/null || echo "warn: fetch failed, using local refs"
python3 - <<'EOF'
import fnmatch, re, subprocess, sys
from collections import defaultdict
import yaml

cfg = yaml.safe_load(open("ops/streams.yaml"))
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True).stdout
def owner(path):
    if any(fnmatch.fnmatch(path, g) for g in cfg["shared"]):
        return "shared"
    for p in cfg["paths"]:
        if fnmatch.fnmatch(path, p["glob"]):
            return p["stream"]
    return None

branches = [b.strip() for b in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin").split()
            if b not in ("origin/main", "origin/HEAD", "origin")]
fail = 0
touched = defaultdict(list)
for b in branches:
    name = b.removeprefix("origin/")
    base = git("merge-base", "origin/main", b).strip()
    files = [f for f in git("diff", "--name-only", base, b).split("\n") if f]
    m = re.match(r"wbs/(\d+)\.\d+-[a-z0-9-]+$", name)
    if not m:
        print(f"WARN {name}: not a wbs/<stream>.<package>-<slug> branch")
    streams = defaultdict(int)
    for f in files:
        s = owner(f)
        if s == "shared":
            continue
        if s is None:
            print(f"WARN {name}: {f} has no owning stream in ops/streams.yaml")
            continue
        streams[s] += 1
        touched[f].append(name)
    if m:
        foreign = {s: n for s, n in streams.items() if s != int(m.group(1))}
        for s, n in sorted(foreign.items()):
            print(f"WARN {name}: edits {n} file(s) owned by stream {s} ({cfg['streams'][s]['name']})")
for f, bs in sorted(touched.items()):
    if len(bs) > 1:
        print(f"FAIL {f} is changed on {', '.join(sorted(bs))}")
        fail = 1
# duplicate task or decision numbers: FAIL on main, WARN between branches
def ids(ref):
    out = {}
    for f in git("ls-tree", "--name-only", ref, "ops/tasks/", "ops/decisions/").split():
        m = re.match(r"ops/(tasks|decisions)/([TD]\d+)-", f)
        if m: out.setdefault(m.group(2), set()).add(f)
    return out
main_ids = ids("origin/main")
for i, fs in sorted(main_ids.items()):
    if len(fs) > 1:
        print(f"FAIL {i} is used twice on main: {', '.join(sorted(fs))}"); fail = 1
for b in branches:
    for i, fs in ids(b).items():
        new = fs - main_ids.get(i, set())
        if new and i in main_ids:
            print(f"WARN {b.removeprefix('origin/')}: {i} also names {', '.join(sorted(new))}; renumber before merging")
print("overlap check: FAIL" if fail else "overlap check ok")
sys.exit(fail)
EOF

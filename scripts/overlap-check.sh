#!/usr/bin/env bash
# Keeps streams from repeating each other's work (D007). Run at every standup and before opening a branch.
# For every open remote branch it lists the files changed since it left origin/main and maps them to
# streams with ops/streams.yaml.
#   FAIL  the same file is changed differently on two open branches (two people doing one thing)
#   NOTE  the same file is identical on two branches, or one branch is stacked on the other: merge one first
#   WARN  a branch changes ops/ files: ops/ lives on main, so the standup never sees them there
#   WARN  a branch carries commits already on main under another ID (cut from a stale base)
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
touched = defaultdict(dict)   # file -> {branch: blob at branch tip}
def blob(ref, f): return git("rev-parse", "-q", "--verify", f"{ref}:{f}").strip() or "deleted"
for b in branches:
    name = b.removeprefix("origin/")
    base = git("merge-base", "origin/main", b).strip()
    files = [f for f in git("diff", "--name-only", base, b).split("\n") if f]
    m = re.match(r"wbs/(\d+)\.\d+-[a-z0-9-]+$", name)
    if not m:
        print(f"WARN {name}: not a wbs/<stream>.<package>-<slug> branch")
    ops = [f for f in files if f.startswith("ops/") and blob(b, f) != blob("origin/main", f)]
    if ops:
        print(f"WARN {name}: changes {len(ops)} ops/ file(s) that are not on main ({', '.join(ops[:3])}"
              f"{', ...' if len(ops) > 3 else ''}); commit them on main so standups see them")
    stale = [l for l in git("cherry", "origin/main", b).splitlines() if l.startswith("-")]
    if stale:
        print(f"WARN {name}: carries {len(stale)} commit(s) already on main under another ID (stale base); "
              f"rebase onto origin/main")
    streams = defaultdict(int)
    unowned = defaultdict(int)
    for f in files:
        s = owner(f)
        if s == "shared":
            continue
        if s is None:
            unowned[f.split("/")[0] + ("/" if "/" in f else "")] += 1
            continue
        streams[s] += 1
        touched[f][name] = blob(b, f)
    for d, n in sorted(unowned.items()):
        print(f"WARN {name}: {n} file(s) under {d} have no owning stream in ops/streams.yaml")
    if m:
        foreign = {s: n for s, n in streams.items() if s != int(m.group(1))}
        for s, n in sorted(foreign.items()):
            print(f"WARN {name}: edits {n} file(s) owned by stream {s} ({cfg['streams'][s]['name']})")
def inside(a, b):  # branch a is fully contained in branch b (b was cut from a)
    return subprocess.run(["git", "merge-base", "--is-ancestor", f"origin/{a}", f"origin/{b}"]).returncode == 0
def stacked(bs):
    bs = sorted(bs, key=lambda x: int(git("rev-list", "--count", f"origin/{x}")))
    return all(inside(x, y) for x, y in zip(bs, bs[1:]))
same, stack, clash = defaultdict(int), defaultdict(int), defaultdict(list)
for f, bs in sorted(touched.items()):
    if len(bs) < 2:
        continue
    key = ", ".join(sorted(bs))
    if len(set(bs.values())) == 1:
        same[key] += 1
    elif stacked(bs):
        stack[key] += 1
    else:
        clash[key].append(f)
for key, fs in sorted(clash.items()):
    print(f"FAIL {len(fs)} file(s) are changed differently on {key}: {', '.join(fs[:3])}{', ...' if len(fs) > 3 else ''}")
    fail = 1
for key, n in sorted(stack.items()):
    print(f"NOTE {n} file(s) differ on {key}, but one branch is stacked on the other; merge the lower one first")
for key, n in sorted(same.items()):
    print(f"NOTE {n} file(s) are identical on {key} (stacked or copied); merge one, then rebase the other")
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

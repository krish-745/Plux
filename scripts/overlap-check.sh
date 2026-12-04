#!/usr/bin/env bash
# Keeps streams from repeating each other's work (D007). Run at every standup and before opening a branch.
# For every open remote branch it lists the files changed since it left origin/main and maps them to
# streams with ops/streams.yaml.
#   FAIL  the same file is changed differently on two open branches (two people doing one thing)
#   FAIL  a wbs/ branch merged unmerged commits from another stream's wbs/ branch (merging it would ship their work)
#   NOTE  the same file is identical on two branches, or one branch is stacked on the other: merge one first
#   WARN  a branch has ops/ files main has never had: standups read main, so they go unseen
#   WARN  a branch carries commits already on main under another ID (cut from a stale base)
#   WARN  a wbs/<n>.* branch edits paths another stream owns (file a task to that owner instead)
#   WARN  an open branch that does not follow wbs/<stream>.<package>-<slug>
#   WARN  a path no stream owns (add it to ops/streams.yaml)
set -uo pipefail
# Windows: python3 may be the Microsoft Store stub, which hangs; use python there
PY=python3; case "$(command -v python3 2>/dev/null)" in *WindowsApps*) PY=python;; esac
cd "$(git rev-parse --show-toplevel)"
git fetch -q --prune origin 2>/dev/null || echo "warn: fetch failed, using local refs"
"$PY" - <<'EOF'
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
trees = {}
def blob(ref, f):  # one ls-tree per ref, cached
    if ref not in trees:
        trees[ref] = dict(l.split(" ", 2)[2].split("\t", 1)[::-1] for l in git("ls-tree", "-r", ref).splitlines())
    return trees[ref].get(f, "deleted")
# ops/ paths main has ever had: a file main dropped on purpose (D001, D002) is not "missing from main"
ever_on_main = set(git("log", "origin/main", "--format=", "--name-only", "--", "ops/").split())
for b in branches:
    name = b.removeprefix("origin/")
    base = git("merge-base", "origin/main", b).strip()
    files = [f for f in git("diff", "--name-only", base, b).split("\n") if f]
    m = re.match(r"wbs/(\d+)\.\d+-[a-z0-9-]+$", name)
    if not m:
        print(f"WARN {name}: not a wbs/<stream>.<package>-<slug> branch")
    ops = [f for f in files if f.startswith("ops/") and f not in ever_on_main and blob(b, f) != "deleted"]
    if ops:
        print(f"WARN {name}: has {len(ops)} ops/ file(s) main has never had ({', '.join(ops[:3])}"
              f"{', ...' if len(ops) > 3 else ''}); standups read main, so move them there, "
              f"or delete them from the branch if main dropped them on purpose")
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
        # another stream's unmerged branch merged in: merging this one would ship their work too (2026-11-13)
        anc = lambda x, y: subprocess.run(["git", "merge-base", "--is-ancestor", x, y]).returncode == 0
        merged_in = [p for l in git("rev-list", "--merges", "--parents", f"origin/main..{b}").splitlines()
                     for p in l.split()[2:] if not anc(p, "origin/main")]
        for o in branches:
            om = re.match(r"wbs/(\d+)\.", o.removeprefix("origin/"))
            if not om or om.group(1) == m.group(1):
                continue
            if any(anc(p, o) for p in merged_in):
                print(f"FAIL {name}: merged unmerged commits from {o.removeprefix('origin/')} (another stream); "
                      f"rebuild the branch without that merge, never revert it")
                fail = 1
from functools import lru_cache
@lru_cache(None)
def inside(a, b):  # branch a is fully contained in branch b (b was cut from a)
    return subprocess.run(["git", "merge-base", "--is-ancestor", f"origin/{a}", f"origin/{b}"]).returncode == 0
@lru_cache(None)
def depth(x): return int(git("rev-list", "--count", f"origin/{x}"))
def stacked(bs):
    bs = sorted(bs, key=depth)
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

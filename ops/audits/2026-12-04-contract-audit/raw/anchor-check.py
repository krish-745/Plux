#!/usr/bin/env python
"""Check every `path:line` anchor in the audit pack. No network. Run from anywhere:
    PYTHONUTF8=1 python ops/audits/2026-12-04-contract-audit/raw/anchor-check.py
Sources: raw/verified-*.json, tickets/*.md, raw/contracts-*.md.
Resolution: `frontend/...` and bare frontend file names -> `git show 58ff392e:<path>` (the 1.11 frontend is not in this branch);
`<ref>:<path>:<line>` -> `git show <ref>:<path>`; every other path -> this worktree.
A bare or partial name matches every frontend/worktree file whose path ends with it; it passes when the line exists in at least one. Writes raw/anchor-check-report.md and prints the counts.
"""
import json, pathlib, re, subprocess, sys
from collections import Counter, defaultdict

RAW = pathlib.Path(__file__).resolve().parent
AUD = RAW.parent
REPO = AUD.parent.parent.parent
FRONT = "58ff392e"
NEWFRONT = ["origin/wbs/3.14-integration", "1ea453eb"]  # 3.14 report, tickets 12-14, the 3.14 sections of tickets 01-10, int314-*.json, int111-new-elements.json: in range at either ref passes
NEWDOCS = {"WIRED-314.md", "12-mount-unmounted-routers.md", "13-frontend-wiring-defects-314.md", "14-you-v1-and-board-routes.md", "int314-sample-vs-wired.json", "int314-unsaved-writes.json", "int111-new-elements.json"}
HEAD314 = "\n## On 3.14 + base 07968aa5"
EXT = r"(?:tsx|ts|jsx|js|css|py|json|md|yaml|yml|sh|html|tsv|txt|jsonl)"
REF = r"(?:origin/[A-Za-z0-9._/-]+|(?:wbs|int)/[A-Za-z0-9._-]+|[0-9a-f]{7,40}|HEAD)"
ANCHOR = re.compile(
    r"(?<![\w/.-])(?:(?P<ref>" + REF + r"):)?(?P<path>[A-Za-z0-9_@./\[\]-]*[A-Za-z0-9_\]]\." + EXT + r"):(?P<lines>\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)"
)


FIXES = [  # anchors that were wrong in the first run and are now corrected in the source files (found by the checker, fixed by hand)
    ("calendar_routes.py:133", "branch-only file, no ref", "origin/wbs/1.22-t207-calendar:prototype/api/calendar_routes.py:133 (line is right there)"),
    ("ladder_router.py:345", "branch-only file, no path or ref", "wbs/5.6-evidence-levels:prototype/api/engine2/ladder_router.py:345 (local branch only; line is the sprint route)"),
    ("ops/tasks/T176-phase-l-voice.md:15 and T222-...md:19, 19-20", "ops/tasks is not in this branch", "origin/main:ops/tasks/... (file and lines exist there)"),
    ("transcript_routes.py:52,84", "branch-only file, no ref", "origin/wbs/5.48-t205-transcript-upload:prototype/api/transcript_routes.py:52,84 (lines are right there)"),
    ("origin/wbs/5.26-t166-rewards:...rewards.py:397", "line past the end (316 lines); 397 is the base file's line", "prototype/api/rewards.py:397 on the base; the branch has the route at line 295"),
    ("origin/wbs/5.28-t166-challenges:...rewards.py:389", "line past the end (382 lines); 389 is the base file's line", "prototype/api/rewards.py:389 on the base; the branch has it at line 353"),
    ("origin/wbs/5.29-t171-to-dos:...todos.py:270-395", "line past the end (333 lines); 270-395 is the base file's range", "prototype/api/todos.py:270-395 on the base (routes at 270, 282, 385, 390, 395)"),
]


def git(*a, raw=False):
    r = subprocess.run(["git", "-C", str(REPO), *a], capture_output=True)
    return (r.returncode, r.stdout if raw else r.stdout.decode("utf-8", "replace"))


def nlines(b):
    return b.count(b"\n") + (0 if b.endswith(b"\n") or not b else 1)


_front = {}
_work = None
_cache = {}


def front_files(ref=None):
    ref = ref or FRONT
    if ref not in _front:
        _front[ref] = set(git("ls-tree", "-r", "--name-only", ref, "frontend")[1].split())
    return _front[ref]


def work_files():
    global _work
    if _work is None:
        _work = set(git("ls-files")[1].split())
    return _work


def length(ref, path):
    key = (ref, path)
    if key in _cache:
        return _cache[key]
    if ref:
        rc, out = git("show", f"{ref}:{path}", raw=True)
        n = nlines(out) if rc == 0 else None
    else:
        p = REPO / path
        n = nlines(p.read_bytes()) if p.is_file() else None
    _cache[key] = n
    return n


def resolve(ref, path, new=False):
    """-> list of (ref, path) candidates. A given ref or a frontend/ path is exact. Any other path (bare name or
    partial like `notebook/v1/data.ts`) matches every file in the frontend tree or the worktree whose path ends with it."""
    if ref:
        return [(ref, path)]
    fronts = NEWFRONT if new else [FRONT]
    if path.startswith("frontend/"):
        return [(r, path) for r in fronts]
    if path in work_files():
        return [(None, path)]
    suf = "/" + path
    c = [(r, f) for r in fronts for f in sorted(front_files(r)) if f.endswith(suf)] + [(None, f) for f in sorted(work_files()) if f.endswith(suf)]
    return c


def sources():
    out = sorted(RAW.glob("verified-*.json")) + sorted((AUD / "tickets").glob("*.md")) + sorted(RAW.glob("contracts-*.md"))
    out += [AUD / "WIRED-314.md"] + sorted(RAW.glob("int314-sample-vs-wired.json")) + sorted(RAW.glob("int314-unsaved-writes.json")) + [RAW / "int111-new-elements.json"]
    return out


def main():
    occ = []  # (file, anchor_text, ref, path, lines)
    for f in sources():
        txt = f.read_text(encoding="utf-8", errors="replace")
        if f.suffix == ".json":
            # decode JSON string escapes so \" and \\ do not hide an anchor
            txt = json.dumps(json.loads(txt), ensure_ascii=False)
        cut = txt.find(HEAD314) if f.parent.name == "tickets" else -1
        for m in ANCHOR.finditer(txt):
            new = f.name in NEWDOCS or (cut >= 0 and m.start() >= cut)
            occ.append((f.name, m.group(0), m.group("ref"), m.group("path"), m.group("lines"), new))
    uniq = {}
    for fn, a, ref, path, lines, new in occ:
        uniq.setdefault((a, new), (ref, path, lines, set(), new))[3].add(fn)
    bad, amb, good = [], [], 0
    for (a, _n), (ref, path, lines, files, new) in sorted(uniq.items()):
        cands = resolve(ref, path, new)
        nums = [int(x) for x in re.findall(r"\d+", lines)]
        top = max(nums)
        lens = [(r2, p2, length(r2, p2)) for r2, p2 in cands]
        lens = [x for x in lens if x[2] is not None]
        if not lens:
            bad.append((a, "file missing" + (f" at {ref}" if ref else (" (frontend@%s or worktree)" % ("/".join(NEWFRONT) if new else FRONT))), sorted(files)))
        elif any(top <= n and min(nums) >= 1 for _, _, n in lens):
            good += 1
            if len(lens) > 1:
                amb.append((a, sorted(files), "in range in %d of %d same-named files" % (sum(1 for _, _, n in lens if top <= n), len(lens))))
        else:
            bad.append((a, "line %d > file length %s" % (top, ", ".join("%s" % n for _, _, n in lens)), sorted(files)))
    rep = ["# Anchor check", "",
           "Generated by `raw/anchor-check.py`. `frontend/...` anchors (and bare frontend file names) resolve at `%s`; in WIRED-314.md, tickets 12 to 14, the 'On 3.14' sections of tickets 01-10 and `int314-*`/`int111-new-elements` they resolve at `%s` or `%s` (in range at either passes); other paths in this worktree; `<ref>:<path>:<line>` at that ref." % ((FRONT,) + tuple(NEWFRONT)), "",
           "| Count | Value |", "|---|---|",
           "| Anchor occurrences | %d |" % len(occ),
           "| Unique anchors (anchor text x old/new frontend context) | %d |" % len(uniq),
           "| Resolved and in range | %d |" % good,
           "| Bad (file missing or line past end) | %d |" % len(bad),
           "| Same name in several files (judged in range in at least one; counted in Resolved) | %d |" % len(amb), ""]
    rep += ["## Fixed since the first run", "", "| Anchor | Problem | Fixed to |", "|---|---|---|"] + ["| `%s` | %s | %s |" % f for f in FIXES] + [""]
    rep += ["The first run also flagged 68 anchors that were checker limits, not errors (parenthesis glued to the path, partial paths such as `notebook/v1/data.ts`, `plan/page.tsx`, `studio/routes.py`); the resolver now matches a partial path by suffix.", ""]
    if bad:
        rep += ["## Bad anchors", "", "| Anchor | Problem | Found in |", "|---|---|---|"]
        rep += ["| `%s` | %s | %s |" % (a, why, ", ".join(fs)) for a, why, fs in bad]
        rep.append("")
    if amb:
        rep += ["## Same-name anchors (several files share the name; only the line range was checked)", ""] + ["- `%s` (%s): %s" % (a, ", ".join(fs), n) for a, fs, n in amb] + [""]
    (RAW / "anchor-check-report.md").write_text("\n".join(rep), encoding="utf-8", newline="\n")
    print("occurrences=%d unique=%d ok=%d bad=%d ambiguous=%d" % (len(occ), len(uniq), good, len(bad), len(amb)))
    for a, why, fs in bad:
        print("BAD", a, "|", why, "|", ",".join(fs))


if __name__ == "__main__":
    main()

#!/usr/bin/env bash
# Vocabulary lint (T011 idea 6). Flags words that blur a glossary word from
# docs/product.md section 3, in the PRD (docs/product.md, docs/product/) and,
# once it is on main, the frontend's copy (frontend/src).
# Usage: scripts/vocab-check.sh            check; exit 1 on any hit
#        scripts/vocab-check.sh --map      print glossary word -> code name
#        scripts/vocab-check.sh --self-test   prove the lint still catches a hit
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python3 - "${1:-}" <<'PY'
import glob, os, re, sys

# Banned word (regex, case-insensitive, whole word) -> the glossary word to use.
BANNED = {
    r"quiz(zes)?": "check",
    r"roadmaps?|learning paths?|pathways?": "journey",
    r"flash ?cards?": "skill card",
    r"dashboards?|home screen": "the desk (Home)",
    r"(ai )?assistant|mentor|ai tutor|bot": "the Professor",
    r"xp|coins?": "points",            # not a section 3 word; the PRD's own (8.2)
    r"mastery levels?": "proof state",
    r"skill trees?": "branch or journey",
    r"study plans?": "plan",           # not a section 3 word; the PRD's own (7.2)
}
# Lines where the word is deliberate: describing other tools, not Funda.
ALLOW = [
    r"AI quizzes|failed quiz|proven by quizzes|give quizzes",  # loop.md 4.4, why.md: what AI tools get wrong
]
# Glossary word -> code name on main. "pending" until the code is on main.
CODE = {
    "Goal": "pending", "Journey": "pending", "Branch": "pending", "Trunk": "pending",
    "Sprint": "pending", "Skill card": "pending (wbs/1.1-ui-prototype: SkillCard)",
    "The bar": "pending", "Deeper card": "pending", "Course token": "pending",
    "Step": "pending (wbs/1.1-ui-prototype: StepPlayer)", "Check": "pending",
    "Evidence": "pending (D010 proposes Evidence rows)", "Proof state": "pending",
    "Readiness": "pending", "Change": "pending", "Checkpoint": "pending", "The Fork": "pending",
    "The Professor": "pending", "The Board": "pending (wbs/1.1-ui-prototype: LearnBoard)",
    "The desk": "pending (wbs/1.1-ui-prototype: HomeScreen)", "Wing": "pending (superseded by D007 streams)",
}

def scan(lines, name):
    hits = []
    for n, line in enumerate(lines, 1):
        if any(re.search(a, line, re.I) for a in ALLOW):
            continue
        for pat, use in BANNED.items():
            m = re.search(rf"\b({pat})\b", line, re.I)
            if m:
                hits.append(f"{name}:{n}: \"{m.group(1)}\" -> use \"{use}\"")
    return hits

arg = sys.argv[1]
if arg == "--map":
    for k, v in CODE.items(): print(f"{k}: {v}")
    sys.exit(0)
if arg == "--self-test":
    bad = scan(["The student opens the dashboard and takes a quiz."], "fixture")
    assert len(bad) == 2, bad
    assert not scan(["AI quizzes are too easy."], "fixture")
    print("vocab self-test ok"); sys.exit(0)

files = ["docs/product.md", *sorted(glob.glob("docs/product/*.md"))]
if os.path.isdir("frontend/src"):
    files += sorted(f for e in ("ts", "tsx", "json", "md") for f in glob.glob(f"frontend/src/**/*.{e}", recursive=True))
def copy_only(lines):
    """Frontend code: keep only what a student could read (quoted strings, JSX text), not identifiers or imports."""
    out = []
    for line in lines:
        if re.match(r"\s*(import\b|export .* from\b|//|/?\*)", line):
            out.append(""); continue
        line = re.sub(r"\b(className|class|d|id|key)=(\"[^\"]*\"|'[^']*')", "", line)
        segs = re.findall(r"\"[^\"]*\"|'[^']*'|`[^`]*`|>[^<>{}]+<", line)
        out.append(" ".join(s for s in segs if "/" not in s))
    return out

def read(f):
    lines = open(f, encoding="utf-8").read().splitlines()
    return copy_only(lines) if f.startswith("frontend/") and not f.endswith(".md") else lines

files = [f for f in files if ".test." not in f]
hits = [h for f in files for h in scan(read(f), f)]
for h in hits: print("FAIL vocab:", h)
if hits: sys.exit(1)
print(f"vocab ok ({len(files)} files{'' if os.path.isdir('frontend/src') else '; frontend/src not on this branch, skipped'})")
PY

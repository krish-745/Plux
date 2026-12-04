"""Prepare batches for rating how much each leaf skill matters to each goal.

Usage: uv run pipeline/prep_goals.py
Writes work/09_goals/in/goals_<k>.md: batches of about 200 skills, grouped by the course that defines them (a skill
brought in by a ref is listed once, under its own course), each under its module heading, as `id | name`.
The model follows pipeline/GOALS.md and writes work/09_goals/out/goals_<k>.jsonl.
Then: uv run pipeline/check_goal_links.py <batch> <output> for each batch, and uv run pipeline/apply_goals.py.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from build import build  # noqa: E402
from paths import KG  # noqa: E402  kg/<graph>/, see paths.py
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

BATCH = 200
OUT = WORK / "09_goals"


def sections():
    """[(course id, course name, [(module name, [(skill id, skill name)])])], every leaf skill exactly once."""
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(KG.glob("*/courses/*.json"))]
    graph, _, modules, errors = build(courses)
    if errors:
        sys.exit("\n".join(errors))
    node = {n["id"]: n for n in graph["nodes"]}
    out, seen = [], set()
    for c in courses:
        mods = []
        for m in (m for m in modules if m["course_id"] == c["course_id"]):
            own = [(s, node[s]["name"]) for s in m["teaches_micro"] if node[s]["course_id"] == c["course_id"] and s not in seen]
            seen.update(s for s, _ in own)
            if own:
                mods.append((m["module_name"], own))
        if mods:
            out.append((c["course_id"], c["course_name"], mods))
    missing = {n["id"] for n in graph["nodes"] if n["is_leaf"]} - seen
    if missing:
        sys.exit(f"{len(missing)} leaf skills are in no module: {sorted(missing)[:5]}")
    return out


def main():
    (OUT / "in").mkdir(parents=True, exist_ok=True)
    (OUT / "out").mkdir(exist_ok=True)
    for old in (OUT / "in").glob("goals_*.md"):
        old.unlink()
    batches, cur, n = [], [], 0
    for sec in sections():
        size = sum(len(s) for _, s in sec[2])
        if cur and n + size > BATCH:
            batches.append(cur)
            cur, n = [], 0
        cur.append(sec)
        n += size
    batches.append(cur)
    for k, b in enumerate(batches, 1):
        lines = [f"# Skills to rate, batch {k} of {len(batches)}", ""]
        for cid, cname, mods in b:
            lines.append(f"## Course {cid}: {cname}")
            for mname, skills in mods:
                lines.append(f"### Module: {mname}")
                lines += [f"{s} | {nm}" for s, nm in skills]
            lines.append("")
        (OUT / "in" / f"goals_{k}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(batches)} batches -> {OUT / 'in'}")


if __name__ == "__main__":
    main()

"""Write kg/goals.json from the checked goal ratings in work/09_goals/out/.

Usage: uv run pipeline/apply_goals.py
Refuses to write if any batch fails pipeline/check_goal_links.py or has no output. Links with relevance 0 are dropped;
every goal is review.status proposed until a person checks it.
"""
import json
import sys
from pathlib import Path

from check_goal_links import GOALS, check
from paths import KG, WORK as _W  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
WORK = _W / "09_goals"
NAMES = {"software_engineer": "Software engineer", "ai_engineer": "AI engineer", "founder": "Product or founder", "designer": "Designer"}


def main():
    links = {g: [] for g in GOALS}
    batches = sorted((WORK / "in").glob("goals_*.md"))
    if not batches:
        sys.exit("no batches: run pipeline/prep_goals.py first")
    for b in batches:
        out = WORK / "out" / (b.stem + ".jsonl")
        if not out.exists():
            sys.exit(f"{out.name}: missing")
        errors = check(b.read_text(encoding="utf-8"), out.read_text(encoding="utf-8"))
        if errors:
            sys.exit(f"{out.name}: " + "; ".join(errors[:3]))
        for line in filter(str.strip, out.read_text(encoding="utf-8").splitlines()):
            r = json.loads(line)
            for g in GOALS:
                if r[g] > 0:
                    links[g].append({"skill": r["id"], "w": r[g]})
    goals = [{"id": f"goal_{g}", "name": NAMES[g], "skills": sorted(links[g], key=lambda l: (-l["w"], l["skill"])),
              "review": {"status": "proposed", "tagged_by": "claude-haiku"}} for g in GOALS]
    (KG / "goals.json").write_text(json.dumps(goals, indent=1) + "\n", encoding="utf-8")
    print(", ".join(f"{g['name']}: {len(g['skills'])} skills" for g in goals), "-> kg/goals.json")


if __name__ == "__main__":
    main()

"""Write kg/skill_aliases.json ({skill id: [alias, ...]}) from the checked batches in work/11_aliases/out/.

Usage: uv run pipeline/apply_aliases.py
Refuses to write if any batch fails pipeline/check_aliases.py or has no output. Skills with no alias are left out.
Every alias is proposed until a person checks it (the file says so in "_review").
"""
import json
import sys
from pathlib import Path

from check_aliases import check
from paths import WORK as _W  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
WORK = _W / "11_aliases"


def main():
    batches = sorted((WORK / "in").glob("aliases_*.md"))
    if not batches:
        sys.exit("no batches: run pipeline/prep_aliases.py first")
    aliases = {}
    for b in batches:
        out = WORK / "out" / (b.stem + ".jsonl")
        if not out.exists():
            sys.exit(f"{out.name}: missing")
        errors = check(b.read_text(encoding="utf-8"), out.read_text(encoding="utf-8"))
        if errors:
            sys.exit(f"{out.name}: " + "; ".join(errors[:3]))
        for line in filter(str.strip, out.read_text(encoding="utf-8").splitlines()):
            r = json.loads(line)
            if r["aliases"]:
                aliases[r["id"]] = [a.strip() for a in r["aliases"]]
    data = {"_review": {"status": "proposed", "tagged_by": "claude-haiku"}, **dict(sorted(aliases.items()))}
    (REPO / "kg" / "skill_aliases.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(aliases)} skills with aliases, {sum(map(len, aliases.values()))} aliases -> kg/skill_aliases.json")


if __name__ == "__main__":
    main()

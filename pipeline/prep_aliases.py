"""Prepare batches for proposing other names (aliases) for every leaf skill.

Usage: uv run pipeline/prep_aliases.py
Writes work/11_aliases/in/aliases_<k>.md: the same course and module grouping as pipeline/prep_goals.py, one skill per
line as `id | name`. The model follows pipeline/ALIASES.md and writes work/11_aliases/out/aliases_<k>.jsonl.
Then: uv run pipeline/check_aliases.py <batch> <output> for each batch, and uv run pipeline/apply_aliases.py.
"""
from pathlib import Path

from prep_goals import sections

OUT = Path(__file__).resolve().parent.parent / "work" / "11_aliases"
BATCH = 200


def main():
    (OUT / "in").mkdir(parents=True, exist_ok=True)
    (OUT / "out").mkdir(exist_ok=True)
    for old in (OUT / "in").glob("aliases_*.md"):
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
        lines = [f"# Skills to name, batch {k} of {len(batches)}", ""]
        for cid, cname, mods in b:
            lines.append(f"## Course {cid}: {cname}")
            for mname, skills in mods:
                lines.append(f"### Module: {mname}")
                lines += [f"{s} | {nm}" for s, nm in skills]
            lines.append("")
        (OUT / "in" / f"aliases_{k}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(batches)} batches -> {OUT / 'in'}")


if __name__ == "__main__":
    main()

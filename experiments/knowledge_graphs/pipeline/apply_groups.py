"""Apply grouping-and-tagging output: merge the chunks of each group and write the tag lines link.py reads.

Usage: uv run pipeline/apply_groups.py     (honours FUNDA_SFX like link.py)
Reads <TAG>/out/groups_<COURSE>_r<k>.jsonl. For each group of several chunks, the first chunk's file gets one piece with the
joined text, the union of pages, the group's title and `merged_pids` for the others. Writes <TAG>/out/notes_<COURSE>_zgroups<k>.jsonl
with one tag line per group (pid = the first chunk's) and moves each applied groups file to <TAG>/out/applied/.
Back up the chunk folder and <TAG>/out first. Run check_groups.py on every batch before this.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import CHUNK_DIR, TAG_OUT  # noqa: E402


WRITER = "claude-haiku"


def merge_pieces(pieces, groups):
    """pieces: one file's chunk dicts. groups: that file's group dicts. Returns the new piece list."""
    by_pid = {p["pid"]: p for p in pieces}
    first_of = {g["pids"][0]: g for g in groups}
    absorbed = {p for g in groups for p in g["pids"][1:]}
    out = []
    for p in pieces:
        if p["pid"] in absorbed:
            continue
        g = first_of.get(p["pid"])
        if not g:
            out.append(p)
            continue
        parts = [by_pid[x] for x in g["pids"]]
        out.append({**p, "title": g["title"][:120], "pages": sorted({n for q in parts for n in q["pages"]}),
                    "text": "\n\n".join(q["text"] for q in parts),
                    **({"merged_pids": g["pids"][1:]} if len(parts) > 1 else {})})
    return out


def main():
    files = sorted(TAG_OUT.glob("groups_*.jsonl"))
    by_sha = {}
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                g = json.loads(line)
                by_sha.setdefault(g["sha"], []).append(g)
    for f in CHUNK_DIR.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["sha"] in by_sha:
            d["pieces"] = merge_pieces(d["pieces"], by_sha[d["sha"]])
            f.write_text(json.dumps(d, indent=1), encoding="utf-8")
    (TAG_OUT / "applied").mkdir(exist_ok=True)
    for f in files:
        m = re.match(r"groups_(.+)_r(\d+)$", f.stem)
        lines = []
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                g = json.loads(line)
                lines.append(json.dumps({"sha": g["sha"], "pid": g["pids"][0], "covers": g.get("covers") or [],
                                         "junk": bool(g.get("junk")), "missing": g.get("missing"), "tagged_by": WRITER}, ensure_ascii=False))
        # "zgroups" sorts after notes_X_1 / notes_X_r1, so these tags win over any older tag file for the same chunk
        (TAG_OUT / f"notes_{m[1]}_zgroups{m[2]}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        f.rename(TAG_OUT / "applied" / f.name)
    print(f"applied {len(files)} groups files, {sum(len(v) for v in by_sha.values())} groups")


if __name__ == "__main__":
    main()

"""T245: turn the checked UPSC tagging outputs into kg/upsc/ext/resources/*.json and extend kg/upsc/ext/sources.json.

Usage: uv run --project kb python kg/upsc/apply_tags.py <lane_dir>
<lane_dir> holds all_sources.json (one row per held file: source_id, title, kind, sub_area, group, url, licence,
attribution, optional sha256) and out/chunkNN.jsonl (one tag row per source: role, covers, skip), each of which passed
check.py. Writes one resources file per source group (an OCW course, a Wikibooks book, a Wikipedia glossary), the same
shape as kg/design/ext/resources (kg/ext.py). Rows marked skip, or tagged "reference" (reading lists, syllabus pages),
stay held in sources.json but get no resource. Every resource is review.status "proposed"; tagged_by names the model.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXT = HERE / "ext"
TAGGER = "codex gpt-5.6-terra"


def slug(s):
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", s.lower())).strip("_")[:60]


def group_url(rows):
    """The group's home page: the shared prefix of an OCW course, else the site root."""
    u = rows[0]["url"] or ""
    m = re.match(r"(https://ocw\.mit\.edu/courses/[^/]+/)", u)
    if m:
        return m.group(1)
    m = re.match(r"(https://[^/]+/)", u)
    return m.group(1) if m else None


def main(lane_dir):
    lane = Path(lane_dir).expanduser()
    src = {r["source_id"]: r for r in json.loads((lane / "all_sources.json").read_text())}
    tags = {}
    for f in sorted((lane / "out").glob("chunk*.jsonl")):
        for line in f.read_text().splitlines():
            if line.strip():
                t = json.loads(line)
                tags[t["source_id"]] = t
    missing = sorted(set(src) - set(tags))
    if missing:
        sys.exit(f"{len(missing)} sources have no tag row yet, e.g. {missing[:3]}")

    # Held files: keep the staged rows, add any new ones (the G6 Wikipedia pages) in the same shape.
    sources = json.loads((EXT / "sources.json").read_text())
    have = {s["id"] for s in sources}
    for sid, r in src.items():
        if sid not in have:
            sources.append({"id": sid, "sha256": r["sha256"], "kind": r["kind"], "course_id": None, "label": r["title"],
                            "pages": None, "archive": "More Data V2 (manual)", "archive_path": None,
                            "doc_type": r["kind"], "licence_id": r["licence"], "status": r["status"],
                            "nc": "NC" in r["licence"], "attribution": r["attribution"], "sub_area": r["sub_area"]})
    sources.sort(key=lambda s: s["id"])
    (EXT / "sources.json").write_text(json.dumps(sources, indent=1) + "\n", encoding="utf-8")

    groups = defaultdict(list)
    for sid, r in src.items():
        t = tags[sid]
        if t.get("skip") or t.get("role") not in ("teach", "practice"):
            continue
        groups[r["group"]].append((r, t))
    rdir = EXT / "resources"
    for old in rdir.glob("*.json") if rdir.exists() else []:
        old.unlink()
    rdir.mkdir(parents=True, exist_ok=True)
    n = 0
    for gname, items in sorted(groups.items()):
        items.sort(key=lambda x: x[0]["title"].lower())
        rows = [r for r, _ in items]
        lic = sorted({r["licence"] for r in rows})
        cid = "ups_x_" + slug(gname)
        res = [{"id": "ups_r_" + r["source_id"].removeprefix("xsrc_"), "title": r["title"], "role": t["role"],
                "ord": i, "url": r["url"], "licence": r["licence"], "from_source": r["source_id"],
                "covers": [{"skill": c["skill"], "w": round(float(c["w"]), 2)} for c in t["covers"]],
                "review": {"status": "proposed", "tagged_by": TAGGER}}
               for i, (r, t) in enumerate(items, 1)]
        n += len(res)
        (rdir / f"{cid}.json").write_text(json.dumps(
            {"course": {"id": cid, "name": gname, "url": group_url(rows), "licence": lic[0] if len(lic) == 1 else None,
                        "item": None}, "resources": res}, indent=1) + "\n", encoding="utf-8")
    print(f"{len(groups)} resource files, {n} resources, {len(src) - n} held sources without a resource")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "~/.claude/plans/upsc-lanes")

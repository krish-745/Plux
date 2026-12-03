"""T019: turn checked tagging outputs into kg/<graph>/ext/ (resources files, sources.json) and the work-side text.

Usage: FUNDA_GRAPH=cs|founder|design uv run pipeline/ext_apply.py
Reads work/ext/ledger.jsonl and every work/<graph>/ext/out/*.jsonl with its in/*.keys.json (only outputs that pass
pipeline/ext_check.py are used). Rewrites, from scratch:
- kg/<graph>/ext/resources/<course>.json: one external course and its tagged files (kg/ext.py)
- kg/<graph>/ext/sources.json: the files we hold, by sha256
- work/<graph>/ext/06_text/resources.json: video summaries (from the tagger, else our own catalogue summary)
- work/<graph>/ext/missing.jsonl: files that teach something no skill covers yet (input for new skills)
Use --refresh-registry to apply the checked archive index to an existing sources.json without retagging.
Titles that look like an institute course code (CS229) are written with a space (CS 229), so kg/ never holds one.
"""
import argparse
import csv
import hashlib, json, re, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "pipeline"))
from paths import GRAPH, KG, WORK  # noqa: E402
from ext_check import check  # noqa: E402
from ext_prep import course_id, resource_id  # noqa: E402

_dp = Path(__file__).resolve().parent.parent / "work" / "ext" / "video_durations.json"
DURATIONS = json.loads(_dp.read_text()) if _dp.exists() else {}

LEDGER = REPO / "work" / "ext" / "ledger.jsonl"
ARCHIVE_INDEX = REPO / "pipeline" / "ext_archive_index.csv"
DIR = WORK / "ext"
CODE = re.compile(r"(?<![0-9A-Za-z])(CE|CH|CS|EE|HS|IK|MA|ME|PH)(\d{3,4})(?![0-9A-Za-z])")
TEACHING_TYPES = {"article", "book", "chapter", "guide", "lecture_notes", "notes", "slides", "transcript",
                  "tutorial", "wiki_page"}


def scrub(s):
    return CODE.sub(r"\1 \2", s) if s else s


def scrub_url(u):
    return CODE.sub(lambda m: m.group(1) + "%3" + m.group(2)[0] + m.group(2)[1:], u) if u else u


def load_archive_index(path=ARCHIVE_INDEX):
    """Load one checked member per held digest, including its manifest metadata."""
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["sha256"]: row for row in csv.DictReader(stream)}


def source_with_provenance(source, member, ledger=None):
    member = member or {}
    ledger = ledger or {}
    licence = member.get("licence_id") or ledger.get("licence")
    status = "verify"
    if member and licence:
        status = member.get("status") or ledger.get("status") or status
    return {
        **source,
        "archive": member.get("archive"),
        "archive_path": member.get("archive_path"),
        "doc_type": member.get("doc_type") or source["kind"],
        "licence_id": licence,
        "status": status,
        "nc": status == "ship_nc" or member.get("nc") == "true",
        "attribution": member.get("attribution") or None,
        "sub_area": member.get("sub_area") or None,
    }


def write_sources(path, sources):
    path.write_text(json.dumps(sorted(sources, key=lambda s: s["id"]), indent=1) + "\n", encoding="utf-8")


def apply_selected(root, graph, jobs, tags, archive_index, leaf_ids, handles):
    """Append files with verified per-file coverage to an authoring graph."""
    from ext import MAX_COVERS, check_resources, load_resources

    registry = root / "ext" / "sources.json"
    sources = {row["id"]: row for row in json.loads(registry.read_text(encoding="utf-8"))} if registry.exists() else {}
    existing = load_resources(root)
    resource_ids = {resource["id"] for entry in existing.values() for resource in entry["resources"]}
    changed = {}
    for row in jobs:
        if row["graph"] != graph:
            continue
        digest = row["sha256"]
        sid, rid = f"xsrc_{digest[:12]}", resource_id(graph, digest[:12])
        skill_ids = sorted(set(tags.get(sid, ())).intersection(row["skill_ids"], leaf_ids))[:MAX_COVERS]
        if not skill_ids or rid in resource_ids:
            continue
        member = archive_index[digest]
        if member["status"] not in {"ship", "ship_nc"} or member["archive_path"] != row["archive_path"]:
            raise ValueError(f"archive member is not eligible or does not match: {sid}")
        if member["doc_type"] not in TEACHING_TYPES:
            continue
        if sid in sources and sources[sid]["sha256"] != digest:
            raise ValueError(f"source ID collision: {sid}")
        sources[sid] = source_with_provenance(
            {"id": sid, "sha256": digest, "kind": member["doc_type"], "course_id": None,
             "label": scrub(row["source_title"])[:200], "pages": None}, member
        )
        cid = course_id(graph, row["item_id"])
        relative = f"ext/resources/{cid}.json"
        if relative not in changed:
            changed[relative] = existing.get(relative, {
                "course": {"id": cid, "name": scrub(row["course_title"]), "item": row["item_id"]},
                "resources": [],
            })
        entry = changed[relative]
        entry["resources"].append({
            "id": rid, "title": scrub(row["source_title"])[:300], "role": "teach",
            "ord": 1 + max((r.get("ord", 0) for r in entry["resources"]), default=0),
            "url": scrub_url(row.get("url")), "licence": member["licence_id"],
            "nc": member["nc"] == "true", "attribution": member["attribution"],
            "from_source": sid, "covers": [{"skill": skill, "w": 1 / len(skill_ids)} for skill in skill_ids],
            "review": {"status": "proposed"},
        })
        resource_ids.add(rid)
    if not changed:
        return 0
    errors = check_resources(changed, leaf_ids, set(sources), handles)
    if errors:
        raise ValueError("\n".join(errors))
    for relative, entry in sorted(changed.items()):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entry, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    write_sources(registry, sources.values())
    return len(changed)


def json_lines(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def answers():
    """{ledger key: answer} from outputs that pass the checker; prints the ones that do not."""
    res, bad = {}, []
    for keys in sorted((DIR / "in").glob("*.keys.json"), key=lambda p: int(p.name.split("_")[1].split(".")[0])):  # match_9 before match_10
        name = keys.name[:-len(".keys.json")]
        out = DIR / "out" / f"{name}.jsonl"
        if not out.exists():
            continue
        errs = check((DIR / "in" / f"{name}.md").read_text(encoding="utf-8"), out.read_text(encoding="utf-8"))
        if errs:
            bad.append(name)
            continue
        kmap = json.loads(keys.read_text(encoding="utf-8"))
        for line in out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                res[kmap[str(o["k"])]] = o
    if bad:
        print("skipped, checker fails:", bad)
    return res


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh-registry", action="store_true",
                        help="join existing held sources to the checked archive index")
    parser.add_argument("--selected-jobs", type=Path, help="append a source shortlist using checked tag receipts")
    parser.add_argument("--matched-skills", type=Path, help="JSONL with graph, source_id and skill_ids")
    args = parser.parse_args(argv)
    index = load_archive_index()
    registry = KG / "ext" / "sources.json"
    if args.selected_jobs or args.matched_skills:
        if not args.selected_jobs or not args.matched_skills or args.refresh_registry:
            parser.error("give both --selected-jobs and --matched-skills for selected intake")
        sys.path.insert(0, str(REPO / "kg"))
        seed = REPO / "seed_data" / "kg" / GRAPH / "kg_skills.json"
        leaves = {row["id"] for row in json.loads(seed.read_text(encoding="utf-8"))}
        tags = defaultdict(set)
        for row in json_lines(args.matched_skills):
            if row["graph"] == GRAPH:
                tags[row["source_id"]].update(row["skill_ids"])
        count = apply_selected(KG, GRAPH, json_lines(args.selected_jobs), tags, index, leaves, set())
        print(f"{GRAPH}: applied {count} external courses")
        return
    if args.refresh_registry:
        sources = json.loads(registry.read_text(encoding="utf-8"))
        write_sources(registry, (source_with_provenance(row, index.get(row["sha256"])) for row in sources))
        return
    ans = answers()
    ledger = [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines()]
    courses, sources, summaries, missing = defaultdict(list), {}, {}, []
    names = {}
    for r in ledger:
        if not r["keep"] or GRAPH not in r["graphs"] or r["key"] not in ans:
            continue
        a = ans[r["key"]]
        if "missing" in a:
            missing.append({"key": r["key"], "areas": r["areas"], "course": r["course_name"], "title": r["title"],
                            "missing": a["missing"]})
            continue
        if "covers" not in a:
            continue
        cid = course_id(GRAPH, r["item"])
        names[cid] = (r["course_name"], r["item"])
        if r["sha256"]:
            rid = resource_id(GRAPH, r["sha256"][:12])
            src = f"xsrc_{r['sha256'][:12]}"
            source = {"id": src, "sha256": r["sha256"], "kind": r["doc_type"], "course_id": None,
                      "label": scrub(r["title"])[:200], "pages": None}
            sources[src] = source_with_provenance(source, index.get(r["sha256"]), r)
        else:
            rid = resource_id(GRAPH, hashlib.sha1(r["url"].encode()).hexdigest()[:12])
            src = None
        res = {"id": rid, "title": scrub(r["title"])[:300], "role": r["role"], "ord": r["ord"],
               "url": scrub_url(r.get("url")), "licence": r.get("licence"), "from_source": src,
               "covers": a["covers"], "review": {"status": "proposed", "tagged_by": "claude-haiku"}}
        if r.get("solution_sha256"):
            res["solution_sha256"] = r["solution_sha256"]
        m = re.search(r"youtube\.com/watch\?v=([\w-]{11})", res["url"] or "")
        if m and DURATIONS.get(m.group(1)):  # pipeline/video_durations.py fills the cache
            res["duration_s"] = DURATIONS[m.group(1)]
        courses[cid].append(res)
        summary = a.get("summary") or r.get("summary_ours")
        if summary and r["role"] in ("video", "platform", "teach") and not r["sha256"]:
            summaries[rid] = scrub(summary)
    out = KG / "ext" / "resources"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.json"):
        if "stackexchange" not in old.name:  # those are pipeline/ext_se.py's
            old.unlink()
    for cid, rs in sorted(courses.items()):
        rs.sort(key=lambda x: (x["ord"], x["id"]))
        name, item = names[cid]
        f = {"course": {"id": cid, "name": scrub(name), "url": None, "licence": None, "item": item}, "resources": rs}
        (out / f"{cid}.json").write_text(json.dumps(f, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    write_sources(registry, sources.values())
    (DIR / "06_text").mkdir(parents=True, exist_ok=True)
    (DIR / "06_text" / "resources.json").write_text(json.dumps(summaries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with open(DIR / "missing.jsonl", "w", encoding="utf-8") as f:
        for m in missing:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    print(f"{GRAPH}: {sum(map(len, courses.values()))} resources in {len(courses)} courses, {len(sources)} sources, "
          f"{len(summaries)} summaries, {len(missing)} missing a skill")


if __name__ == "__main__":
    sys.exit(main())

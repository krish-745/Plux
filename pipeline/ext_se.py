"""T019 (D016): StackExchange posts as `discussion` resources, through a tag-to-skill map (one model pass over tags,
never over posts). Keeps only answered posts, at most TOP per skill by score.

Usage (FUNDA_GRAPH=cs|founder):
  uv run --project kb python pipeline/ext_se.py --prep    tag batches -> work/<graph>/ext/se/in/se_<n>.md
  uv run --project kb python pipeline/ext_se.py --check <in.md> <out.jsonl>
  uv run --project kb python pipeline/ext_se.py --apply   -> kg/<graph>/ext/resources/<prefix>stackexchange_<site>.json
Model instructions: pipeline/EXT_SE.md. Post bodies never go into kg/: only title, url, licence and the tag-derived skills.
"""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from build import build  # noqa: E402
from paths import GRAPH, KG, WORK, kg_glob  # noqa: E402
from ext_prep import EXT, SE_SITE_GRAPH, long, course_id, resource_id  # noqa: E402
from ext_apply import scrub, scrub_url  # noqa: E402

DIR = WORK / "ext" / "se"
CACHE = REPO / "work" / "ext" / "se_posts.jsonl"
MIN_POSTS, TAGS_PER_BATCH, TOP = 5, 150, 10
SITE_AREAS = {"stats": ["statistics", "probability", "machine_learning", "data_analysis"],
              "datascience": ["data_analysis", "machine_learning", "deep_learning", "python"],
              "ai": ["machine_learning", "deep_learning"],
              "softwareengineering": ["software_engineering", "system_design", "programming", "databases", "web_development"],
              "pm": None}  # None: every skill in the graph (founder is small)
SITES = [s for s, g in SE_SITE_GRAPH.items() if g == GRAPH]


def posts():
    """Every post's id, site, title, tags, score and whether it has an answer (cached; reading 59k files is slow)."""
    if not CACHE.exists():
        with open(CACHE, "w", encoding="utf-8") as f:
            for site in SE_SITE_GRAPH:
                for p in sorted((EXT / "raw" / "stackexchange" / site / "posts").glob("*.json")):
                    try:
                        d = json.loads(open(long(p), encoding="utf-8").read())
                    except (OSError, json.JSONDecodeError):
                        continue
                    a = d.get("answer") or {}
                    f.write(json.dumps({"id": d["id"], "site": site, "title": d["title"], "tags": d.get("tags") or [],
                                        "score": int(d.get("score") or 0), "answered": bool(a.get("body_md")),
                                        "url": d["url"], "licence": d.get("licence_id")}, ensure_ascii=False) + "\n")
    return [json.loads(l) for l in CACHE.read_text(encoding="utf-8").splitlines()]


def skill_lines():
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in kg_glob("*/courses/*.json")]
    graph, _, modules, errors = build(courses)
    if errors:
        sys.exit("\n".join(errors[:20]))
    names = {n["id"]: n["name"] for n in graph["nodes"]}
    by = defaultdict(set)
    for m in modules:
        by[m["course_id"]] |= set(m["teaches_micro"])
    return names, by, {c["course_id"]: c for c in courses}


def shown_for(site, by, meta):
    areas = SITE_AREAS[site]
    if areas is None:
        return sorted(s for v in by.values() for s in v)
    amap = json.loads((REPO / "pipeline" / "ext_areas.json").read_text(encoding="utf-8"))
    cs = {c for a in areas for c in amap.get(a, [])}
    cs |= {cid for cid, c in meta.items() if c.get("origin") == "external" and set(c.get("areas") or []) & set(areas)}
    return sorted(s for c in cs for s in by.get(c, ()))


def prep():
    names, by, meta = skill_lines()
    ps = posts()
    (DIR / "in").mkdir(parents=True, exist_ok=True)
    (DIR / "out").mkdir(parents=True, exist_ok=True)
    made = []
    for site in SITES:
        cnt = Counter(t for p in ps if p["site"] == site and p["answered"] for t in p["tags"])
        tags = sorted(t for t, n in cnt.items() if n >= MIN_POSTS)
        shown = shown_for(site, by, meta)
        for i in range(0, len(tags), TAGS_PER_BATCH):
            name = f"se_{site}_{i // TAGS_PER_BATCH + 1}"
            (DIR / "in" / f"{name}.md").write_text(
                f"# {name} ({GRAPH}): {site}.stackexchange.com tags\n\n## Skills\n"
                + "\n".join(f"{s} | {names[s]}" for s in shown) + "\n\n## Tags\n"
                + "\n".join(f"- {t} ({cnt[t]} answered posts)" for t in tags[i:i + TAGS_PER_BATCH]) + "\n", encoding="utf-8")
            made.append((name, len(tags[i:i + TAGS_PER_BATCH]), len(shown)))
    print(f"{GRAPH}: {len(made)} tag batches")
    for m in made:
        print("  ", *m)


def check(batch, out):
    skills = set(re.findall(r"^([a-z0-9_]+) \| ", batch, re.M))
    tags = re.findall(r"^- (\S+) \(", batch, re.M)
    errors, got = [], []
    for line in out.splitlines():
        if not line.strip():
            continue
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"not JSON: {line[:60]}")
            continue
        got.append(o.get("tag"))
        if o.get("none") is True:
            continue
        sk = o.get("skills")
        if not isinstance(sk, list) or not 1 <= len(sk) <= 2:
            errors.append(f"{o.get('tag')}: skills must list 1 or 2 ids, or set none")
            continue
        errors += [f"{o.get('tag')}: '{s}' is not in this batch's skill list" for s in sk if s not in skills]
    if got != tags:
        errors.append(f"tags out of order or incomplete: {len(got)} lines for {len(tags)} tags")
    return errors


def apply():
    tagmap = {}
    for p in sorted((DIR / "in").glob("se_*.md")):
        out = DIR / "out" / f"{p.stem}.jsonl"
        if not out.exists() or check(p.read_text(encoding="utf-8"), out.read_text(encoding="utf-8")):
            print(f"{p.stem}: no passing output, skipped")
            continue
        site = p.stem.rsplit("_", 1)[0][3:]
        for line in out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                if not o.get("none"):
                    tagmap[(site, o["tag"])] = o["skills"]
    by_skill = defaultdict(list)
    for p in posts():
        if p["site"] in SITES and p["answered"]:
            sk = sorted({s for t in p["tags"] for s in tagmap.get((p["site"], t), [])})[:4]
            if sk:
                p["skills"] = sk
                for s in sk:
                    by_skill[s].append(p)
    keep = {}
    for s, ps in by_skill.items():
        for p in sorted(ps, key=lambda p: -p["score"])[:TOP]:
            keep[p["id"]] = p
    dest = KG / "ext" / "resources"
    dest.mkdir(parents=True, exist_ok=True)
    for site in SITES:
        rs = []
        for p in sorted((p for p in keep.values() if p["site"] == site), key=lambda p: -p["score"]):
            w = round(1 / len(p["skills"]), 2)
            rs.append({"id": resource_id(GRAPH, "se_" + re.sub(r"[^a-z0-9]+", "_", p["id"].lower())),
                       "title": scrub(p["title"])[:300], "role": "discussion", "ord": 0, "url": scrub_url(p["url"]),
                       "licence": p["licence"], "from_source": None, "score": p["score"],
                       "covers": [{"skill": s, "w": w} for s in p["skills"]],
                       "review": {"status": "proposed", "tagged_by": "tag-map"}})
        cid = course_id(GRAPH, f"stackexchange:{site}")
        f = {"course": {"id": cid, "name": f"{site}.stackexchange.com", "url": f"https://{site}.stackexchange.com",
                        "licence": "CC-BY-SA", "item": f"stackexchange:{site}"}, "resources": rs}
        (dest / f"{cid}.json").write_text(json.dumps(f, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{site}: {len(rs)} posts kept, {len({s for p in rs for s in (c['skill'] for c in p['covers'])})} skills")


def main(argv):
    if "--prep" in argv:
        return prep()
    if "--check" in argv:
        i = argv.index("--check")
        e = check(Path(argv[i + 1]).read_text(encoding="utf-8"), Path(argv[i + 2]).read_text(encoding="utf-8"))
        print("\n".join(e) if e else "ok")
        return 1 if e else 0
    if "--apply" in argv:
        return apply()
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""T019: write tagging batches of external files (pipeline/EXT_TAG.md) for one graph.

Usage: FUNDA_GRAPH=cs|founder|design uv run pipeline/ext_batches.py [--rematch] [--goal sde] [--only <keys.jsonl>]
--goal keeps only rows with an area in that goal's list (pipeline/ext_areas.json "_goals").
Reads work/ext/ledger.jsonl (pipeline/ext_prep.py) and the graph's skills. Writes work/<graph>/ext/in/match_<n>.md and
a keys sidecar (k -> ledger key). Rows already tagged (covers or junk in out/) are skipped, so rerunning lists what is left.
--rematch also re-batches rows whose answer was `missing`, now that new area skills exist (D016: CSE skills first).
In cs a row sees the skills of the CSE courses its areas map to (pipeline/ext_areas.json) plus every new area; in
founder and design it sees every area.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from build import build  # noqa: E402
from paths import GRAPH, WORK, kg_glob  # noqa: E402

LEDGER = REPO / "work" / "ext" / "ledger.jsonl"
DIR = WORK / "ext"
MAX_ROWS, MAX_WORDS, MAX_SKILL_LINES = 80, 11000, 320  # one Read of the batch: ~20k tokens
EXCERPT_WORDS, VIDEO_WORDS = 120, 250  # 120 words name a file's topic; a video's summary needs more of its transcript


def results():
    """{ledger key: last answer} from every checked output."""
    res = {}
    for keys in sorted((DIR / "in").glob("*.keys.json"), key=lambda p: int(p.name.split("_")[1].split(".")[0])):  # match_9 before match_10
        out = DIR / "out" / (keys.name[:-len(".keys.json")] + ".jsonl")
        if not out.exists():
            continue
        kmap = json.loads(keys.read_text(encoding="utf-8"))
        for line in out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                if str(o.get("k")) in kmap:
                    res[kmap[str(o["k"])]] = o
    return res


def skill_lists():
    """{course or area id: (heading, [lines])} for every course with skills in this graph."""
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in kg_glob("*/courses/*.json")]
    graph, _, modules, errors = build(courses)
    if errors:
        sys.exit("\n".join(errors[:20]))
    names = {n["id"]: n["name"] for n in graph["nodes"]}
    by = defaultdict(list)
    for m in modules:
        by[m["course_id"]] += [f"{s} | {names[s]}" for s in m["teaches_micro"]]
    meta = {c["course_id"]: c for c in courses}
    return {cid: (meta[cid]["course_name"], sorted(set(lines))) for cid, lines in by.items()}, meta


def main(argv):
    rematch = "--rematch" in argv
    max_rows = 300 if rematch else MAX_ROWS  # a rematch row is one short "needs:" phrase
    lists, meta = skill_lists()
    areas_map = json.loads((REPO / "pipeline" / "ext_areas.json").read_text(encoding="utf-8")) if GRAPH == "cs" else {}
    goal = set(areas_map["_goals"][argv[argv.index("--goal") + 1]]) if "--goal" in argv else None
    only = None  # --only <jsonl>: limit to the ledger keys listed there (e.g. work/cs/ext/missing_v5.jsonl)
    if "--only" in argv:
        only = {json.loads(l)["key"] for l in Path(argv[argv.index("--only") + 1]).read_text(encoding="utf-8").splitlines() if l.strip()}
    ext_areas = [cid for cid, c in meta.items() if c.get("origin") == "external" and cid in lists]
    done = results()
    rows = []
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if not r["keep"] or GRAPH not in r["graphs"] or r["role"] == "discussion":
            continue
        if goal is not None and not set(r["areas"]) & goal:
            continue
        if only is not None and r["key"] not in only:
            continue
        prev = done.get(r["key"])
        if prev and ("covers" in prev or "junk" in prev or ("missing" in prev and not rematch)):
            continue
        if rematch and not (prev and "missing" in prev):
            continue  # a rematch batch only re-asks the files that needed a new skill
        r["need"] = prev.get("missing") if prev else None
        rows.append(r)

    def courses_for(r):
        # a rematch shows only the new areas: the CSE skills already failed these files
        cs = set() if rematch else {c for a in r["areas"] for c in areas_map.get(a, []) if c in lists}
        # an area file lists the manifest areas it serves; with none listed it is shown to every row
        cs |= {a for a in ext_areas if not meta[a].get("areas") or set(meta[a]["areas"]) & set(r["areas"])}
        return frozenset(cs)

    raw = defaultdict(list)
    for r in rows:
        raw[courses_for(r)].append(r)
    # Merge small groups whose skill lists fit together, so few batches run part-empty.
    size = lambda cs: sum(len(lists[c][1]) for c in cs)
    groups = {}
    for cs, rs in sorted(raw.items(), key=lambda g: -len(g[1])):
        home = None
        if len(rs) % max_rows and len(rs) % max_rows < max_rows * 0.8:
            home = next((k for k in groups if len(groups[k]) % max_rows and len(groups[k]) % max_rows + len(rs) <= max_rows
                         and size(k | cs) <= MAX_SKILL_LINES), None)
        if home is None:
            groups[cs] = groups.get(cs, []) + list(rs)
        else:
            merged = groups.pop(home) + rs
            groups[home | cs] = groups.get(home | cs, []) + merged
    (DIR / "in").mkdir(parents=True, exist_ok=True)
    (DIR / "out").mkdir(parents=True, exist_ok=True)
    for old in (DIR / "in").glob("match_*.md"):  # batches never run are rebuilt from scratch
        if not (DIR / "out" / f"{old.stem}.jsonl").exists():
            old.unlink()
            (DIR / "in" / f"{old.stem}.keys.json").unlink(missing_ok=True)
    start = 1 + max([int(p.stem.split("_")[1]) for p in (DIR / "in").glob("match_*.md")] or [0])
    n, made = start, []
    for cs, rs in sorted(groups.items(), key=lambda g: -len(g[1])):
        if not cs:
            continue  # nothing to match against yet (founder and design before their areas exist)
        head, skill_lines = [], 0
        for cid in sorted(cs):
            name, lines = lists[cid]
            head += [f"## {cid}: {name}"] + lines
            skill_lines += len(lines)
        rs.sort(key=lambda r: (r["item"], r["ord"], r["key"]))
        batch, words = [], 0
        for r in rs + [None]:
            text = ""
            if r is not None:
                if r.get("need"):
                    text = f"needs: {r['need']}"
                else:
                    ex = r.get("excerpt")
                    text = (REPO / "work" / "ext" / ex).read_text(encoding="utf-8") if ex else r.get("summary_ours", "")
                    text = re.sub(r"https?://\S+", "", text)
                    lim = VIDEO_WORDS if r["role"] == "video" else EXCERPT_WORDS
                    text = " ".join(w[:40] for w in text.split()[:lim])[:lim * 8]  # long tokens (code, data) cut short
            if batch and (r is None or len(batch) >= max_rows or words + len(text.split()) > MAX_WORDS):
                keys, body = {}, []
                for k, (row, t) in enumerate(batch, 1):
                    keys[str(k)] = row["key"]
                    body.append(f"=== {k} | {row['role']} | {row['course_name']} | {row['title']}\n{t}\n")
                name = f"match_{n}"
                (DIR / "in" / f"{name}.md").write_text(
                    f"# Batch {name} ({GRAPH}): {len(batch)} rows, {skill_lines} skills\n\n" + "\n".join(head)
                    + "\n\n# Rows\n\n" + "\n".join(body), encoding="utf-8")
                (DIR / "in" / f"{name}.keys.json").write_text(json.dumps(keys), encoding="utf-8")
                made.append((name, len(batch), skill_lines))
                n, batch, words = n + 1, [], 0
            if r is not None:
                batch.append((r, text))
                words += len(text.split())
    print(f"{GRAPH}: {len(rows)} rows to tag, {len(made)} batches written")
    for m in made:
        print("  ", *m)
    if any(m[2] > MAX_SKILL_LINES for m in made):
        print(f"warning: some batches list more than {MAX_SKILL_LINES} skills")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

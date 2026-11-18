"""Stage 5b: turn tagger output into the knowledge graph's question and note files.

Usage: uv run pipeline/link.py
Reads work/05_tag/out/{papers_*.json, unmatched*.json, notes_*.jsonl}, work/05_tag/out_v1/notes_*.jsonl,
work/03_clean/ and work/04_chunks/. Note tags come in two tiers: out/ holds tags made from a chunk's full
text and wins over out_v1/, which holds the first pass made from titles only.
Writes kg/sources.json, kg/<branch>/questions/<COURSE>.json, kg/<branch>/notes/<COURSE>.json
(ids, links, weights, metadata; status 'proposed') and work/06_text/{questions,notes}.json
(with FUNDA_SFX set it writes work/kg<sfx> and work/06_text<sfx> instead, so a trial run cannot overwrite kg/)
(the text itself, kept out of git until the team decides on copyright). Prints what it dropped.
"""
import csv, hashlib, json, os, re, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from dedupe_notes import find_duplicates  # noqa: E402
from codes import to_alias  # noqa: E402  kg/ holds course-code aliases; work/ holds real codes
from paths import COMMON, GRAPH, KG, KG_CODE, WORK, kg_glob  # noqa: E402  kg/<graph>/, kg/common/, work/<graph>/; see paths.py

SFX = os.environ.get("FUNDA_SFX", "")  # "_haiku" reads and writes the Haiku run's folders, leaving the first run alone
TAG_ROOT, CHUNK_DIR = WORK / f"05_tag{SFX}", WORK / f"04_chunks{SFX}"
TAG_OUT = TAG_ROOT / "out"
TIERS = [(TAG_ROOT / "out_v1", "title"), (TAG_OUT, "full_text")]  # later wins
EXAM_KIND = {"Tutorial": "tutorial", "Assignment": "assignment", "Lab": "assignment"}
FORMATS = {"mcq", "msq", "short", "long", "numeric", "code", "proof"}
SHARED = {"common", "ide"}  # branches that live in kg/common; only the cs run writes them


def branch_of():
    return {p.stem: p.parent.parent.name for p in kg_glob("*/courses/*.json")}


def leaf_ids():
    """Every leaf skill in kg/, including courses no programme lists yet (e.g. CS2207, CS3106)."""
    import sys
    sys.path.insert(0, str(KG_CODE))
    from build import build
    graph, _, _, errors = build([json.loads(p.read_text(encoding="utf-8")) for p in kg_glob("*/courses/*.json")])
    if errors:
        raise SystemExit("\n".join(errors))
    return {n["id"] for n in graph["nodes"] if n["is_leaf"]}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_") or "x"


def find(text, marker, start=0):
    """Position of marker in text; falls back to whitespace-insensitive matching."""
    i = text.find(marker, start)
    if i >= 0 or not marker:
        return i
    pat = r"\s*".join(re.escape(ch) for ch in re.sub(r"\s+", "", marker))
    m = re.compile(pat).search(text, start)
    return m.start() if m else -1


def links(raw, leaves, dropped, where, total_is_one):
    keep = [l for l in raw or [] if l.get("skill") in leaves and isinstance(l.get("w"), (int, float)) and l["w"] > 0]
    dropped["unknown_skill"] += len(raw or []) - len(keep)
    seen, out = set(), []
    for l in keep:
        if l["skill"] not in seen:
            seen.add(l["skill"])
            out.append({"skill": l["skill"], "w": float(l["w"])})
    s = sum(l["w"] for l in out)
    if out and (total_is_one or s > 1):  # normalise so build.py's weight rules hold
        dropped["weights_rescaled"] += abs(s - 1) > 0.01
        out = [{"skill": l["skill"], "w": round(l["w"] / s, 3)} for l in out]
        out[-1]["w"] = round(1 - sum(l["w"] for l in out[:-1]), 3) if total_is_one else out[-1]["w"]
    return out


def note_tags(tiers):
    """{(sha, pid): (tag row, course id, tier name)}; a later tier, or a later file in a tier, wins."""
    tags = {}
    for folder, tier in tiers:
        for f in sorted(folder.glob("notes_*.jsonl")):
            cid = to_alias(re.match(r"notes_([A-Z]{2}(?:\d{4}|X\d{2})(?:_AIDS)?)", f.stem).group(1))
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    tags[(r.get("sha"), r.get("pid"))] = (r, cid, tier)
    return tags


def main():
    branches, leaves = branch_of(), leaf_ids()
    # Re-tags of questions that fitted no skill the first time: [{sha, number, tests, missing}]
    retag = {(r["sha"], str(r["number"])): r for f in sorted(TAG_OUT.glob("unmatched*.json"))
             for r in json.loads(f.read_text(encoding="utf-8"))}
    manifest = {m["sha"]: m for m in json.loads((WORK / "03_clean" / "manifest.json").read_text(encoding="utf-8"))}
    sources, qfiles, nfiles = {}, defaultdict(lambda: {"stems": [], "questions": [], "unmatched": []}), defaultdict(list)
    qtext, ntext, dropped = {}, {}, defaultdict(int)

    def source(sha, kind, course, label):
        sid = f"src_{sha[:12]}"
        sources.setdefault(sid, {"id": sid, "sha256": sha, "kind": kind, "course_id": course, "label": label,
                                 "pages": manifest[sha]["pages"]})
        return sid

    # papers
    for f in sorted(TAG_OUT.glob("papers_*.json")):
        for paper in json.loads(f.read_text(encoding="utf-8")):
            sha, cid = paper.get("sha"), to_alias(paper.get("course_id") or "none")
            if sha not in manifest or cid not in branches:
                dropped["paper_without_known_course"] += 1
                continue
            text = (WORK / "03_clean" / f"{sha}.md").read_text(encoding="utf-8")
            exam, year = paper.get("exam") or "Other", paper.get("year")
            kind = EXAM_KIND.get(exam, "pyq")
            sid = source(sha, "exam_paper" if kind == "pyq" else kind, cid, f"{cid} {exam} {year or ''}".strip())
            base = f"q_{slug(cid)}_{slug(exam)}{year or ''}_{sha[:6]}"
            flat = []  # (pos, item, parent) in document order, used to cut text between markers
            for it in paper.get("items", []):
                for x in [it] + (it.get("children") or []):
                    if r := retag.get((sha, str(x.get("number")))):
                        x.update(tests=r.get("tests"), missing=r.get("missing"))
                        dropped["questions_retagged"] += 1
                p = find(text, it.get("marker", ""))
                flat.append((p, it, None))
                for ch in it.get("children") or []:
                    flat.append((find(text, ch.get("marker", ""), max(p, 0)), ch, it))
            found = sorted((x for x in flat if x[0] >= 0), key=lambda x: x[0])
            dropped["marker_not_found"] += len(flat) - len(found)
            ends = {id(it): (found[k + 1][0] if k + 1 < len(found) else len(text)) for k, (_, it, _) in enumerate(found)}
            pos = {id(it): p for p, it, _ in found}
            stem_of = {}
            for p, it, parent in found:
                if it.get("children"):  # a parent: its text up to the first child is shared setup
                    stem_id = f"{base}_s{slug(it.get('number'))}"
                    qfiles[(branches[cid], cid)]["stems"].append({"id": stem_id, "from_source": sid,
                                                                   "review": {"status": "proposed"}})
                    qtext[stem_id] = text[p:ends[id(it)]].strip()
                    stem_of[id(it)] = stem_id
                    continue
                qid = f"{base}_{slug(it.get('number'))}"
                q = {"id": qid, "course_id": cid, "source_kind": kind, "from_source": sid, "exam": exam, "year": year,
                     "number": str(it.get("number")), "marks": it.get("marks"), "paper_marks": paper.get("paper_marks"),
                     "format": it.get("format") if it.get("format") in FORMATS else "short",
                     "review": {"status": "proposed", "tagged_by": "claude-sonnet"}}
                if parent is not None and id(parent) in stem_of:
                    q["stem"] = stem_of[id(parent)]
                if not (isinstance(q["marks"], (int, float)) and isinstance(q["paper_marks"], (int, float))
                        and q["marks"] <= q["paper_marks"]):
                    q["marks"] = q["marks"] if isinstance(q["marks"], (int, float)) else None
                    if q["marks"] is not None and isinstance(q["paper_marks"], (int, float)) and q["marks"] > q["paper_marks"]:
                        q["marks"] = None
                        dropped["marks_blanked"] += 1
                tests = links(it.get("tests"), leaves, dropped, qid, True)
                qtext[qid] = text[p:ends[id(it)]].strip()
                bucket = qfiles[(branches[cid], cid)]
                if any(x["id"] == qid for x in bucket["questions"] + bucket["unmatched"]):
                    dropped["duplicate_question_id"] += 1
                    continue
                if tests:
                    bucket["questions"].append({**q, "tests": tests})
                else:
                    bucket["unmatched"].append({**q, "missing": it.get("missing")})

    # notes
    chunks = {}
    for f in CHUNK_DIR.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["kind"] == "notes":
            chunks.update({(d["sha"], p["pid"]): p for p in d["pieces"]})
    missing_notes = defaultdict(int)
    inv = WORK / "inventory_final.csv"
    labs = {r["sha256"] for r in csv.DictReader(inv.open(encoding="utf-8")) if r["kind"] == "lab"} if inv.exists() else set()
    for (sha, pid), (r, cid, tier) in note_tags(TIERS).items():
        piece = chunks.get((sha, pid))
        if piece is None or cid not in branches:
            dropped["note_without_chunk"] += 1
            continue
        if r.get("junk"):
            dropped["junk_note"] += 1
            continue
        # id from the text, not the chunk's position, so re-chunking keeps ids (and approvals) stable
        nid = f"n_{slug(cid)}_{sha[:6]}_{hashlib.sha256(piece['text'].encode('utf-8')).hexdigest()[:8]}"
        covers = links(r.get("covers"), leaves, dropped, nid, False)
        if not covers:
            missing_notes[(cid, (r.get("missing") or "unspecified").lower()[:60])] += 1
            continue
        if nid in ntext:
            dropped["duplicate_note_text"] += 1
            continue
        kind = "lab" if sha in labs else "notes"  # ME lab manuals and reports are notes; their document says lab
        sid = source(sha, kind, cid, f"{cid} {kind}")
        nfiles[(branches[cid], cid)].append({"id": nid, "course_id": cid, "from_source": sid, "title": piece["title"],
                                             "pages": piece["pages"], "covers": covers,
                                             "review": {"status": "proposed", "tagged_by": r.get("tagged_by", "claude-sonnet"),
                                                        "tagged_from": tier}})
        ntext[nid] = piece["text"]
        dropped[f"notes_from_{tier}"] += 1

    # drop the weaker copy of notes that repeat the same slides in another deck
    all_notes = [n for notes in nfiles.values() for n in notes]
    _, drop_of = find_duplicates(ntext, [n["id"] for n in all_notes])
    for k in nfiles:
        nfiles[k] = [n for n in nfiles[k] if n["id"] not in drop_of]
    for i in drop_of:
        ntext.pop(i, None)
    dropped["notes_dropped_duplicate"] = len(drop_of)

    # generated (pipeline/GENERATE.md): solutions for questions, and one objective question derived from each note.
    # A derived question tests what its note covers, scaled to sum to 1. PYQs are never converted.
    answers, unsolvable = {}, set()
    parents = {n["id"]: (k, n, n["covers"]) for k, ns in nfiles.items() for n in ns}
    parents.update({q["id"]: (k, q, q["tests"]) for k, f in qfiles.items() for q in f["questions"]})  # for solutions
    for p in sorted((WORK / f"08_gen{SFX}" / "out").glob("*.jsonl")):
        for line in filter(str.strip, p.read_text(encoding="utf-8").splitlines()):
            r = json.loads(line)
            pid = to_alias(r.get("from") or r.get("qid"))
            if pid not in parents:
                dropped["generated_for_unknown_item"] += 1
                continue
            if "skip" in r or "unsolvable" in r:
                if "qid" in r:
                    unsolvable.add(pid)  # a later file may solve it (images added), so decide after the last line
                else:
                    dropped["notes_skipped"] += 1
                continue
            unsolvable.discard(pid)
            key, parent, plinks = parents[pid]
            writer = r.get("written_by", "claude-haiku")
            if "qid" in r:
                answers[pid] = {"answer": r["answer"], "solution": r["solution"], "written_by": writer}
                continue
            o = r
            did, total = f"{pid}_d1", sum(l["w"] for l in plinks)
            qfiles[key]["questions"].append({
                "id": did, "course_id": parent["course_id"], "source_kind": "derived", "from_source": parent["from_source"],
                "derived_from": pid, "format": o["format"],
                "tests": [{"skill": l["skill"], "w": round(l["w"] / total, 3)} for l in plinks],
                "review": {"status": "proposed", "written_by": writer}})
            qtext[did] = o["text"]
            answers[did] = {"options": o.get("options"), "answer": o["answer"], "solution": o["solution"], "written_by": writer}
            dropped["generated_questions"] += 1

    # a question that cannot be solved from its text is dropped, not kept without an answer
    from scrub_text import MANUAL_SOLVED
    unsolvable -= MANUAL_SOLVED
    for pid in unsolvable:
        key, parent, _ = parents[pid]
        qfiles[key]["questions"].remove(parent)
        qtext.pop(pid, None)
    dropped["unsolvable_questions_removed"] = len(unsolvable)

    # write: a run with FUNDA_SFX set writes to work/kg<sfx> and work/06_text<sfx>, never over kg/ or work/06_text
    out_kg = KG if not SFX else WORK / f"kg{SFX}"
    out_text = WORK / f"06_text{SFX}"
    shared = COMMON if GRAPH == "cs" and not SFX else None  # a trial run keeps common/ and ide/ inside work/kg<sfx>
    if GRAPH != "cs":  # kg/common has one writer: first-year material of any department goes through the cs run
        for files in (qfiles, nfiles):
            for k in [k for k in files if k[0] in SHARED]:
                dropped["shared_items_left_to_cs_run"] += 1
                del files[k]
        sources = {k: v for k, v in sources.items() if branches.get(v["course_id"]) not in SHARED}
    check_drop(out_kg, qfiles, nfiles, "--allow-drop" in sys.argv, shared=shared)
    out_kg.mkdir(parents=True, exist_ok=True)
    for root, keep in ((out_kg, lambda b: shared is None or b not in SHARED), (shared, lambda b: b in SHARED)):
        if root:
            rows = sorted((v for v in sources.values() if keep(branches.get(v["course_id"]))), key=lambda s: s["id"])
            (root / "sources.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    write_items(out_kg, qfiles, nfiles, shared=shared)
    out_text.mkdir(exist_ok=True)
    from scrub_text import manual_fixes, walk as scrub  # course codes to aliases, emails, rolls, private terms (pipeline/scrub_text.py)
    qtext, ntext, answers = manual_fixes(scrub(qtext), scrub(ntext), scrub(answers))
    (out_text / "questions.json").write_text(json.dumps(scrub(qtext), indent=1, ensure_ascii=False), encoding="utf-8")
    (out_text / "notes.json").write_text(json.dumps(scrub(ntext), indent=1, ensure_ascii=False), encoding="utf-8")
    (out_text / "answers.json").write_text(json.dumps(scrub(answers), indent=1, ensure_ascii=False), encoding="utf-8")
    (TAG_ROOT / "missing_concepts.json").write_text(json.dumps(
        [{"course_id": c, "concept": m, "note_chunks": n} for (c, m), n in sorted(missing_notes.items(), key=lambda x: -x[1])],
        indent=1), encoding="utf-8")
    nq = sum(len(f["questions"]) for f in qfiles.values())
    nu = sum(len(f["unmatched"]) for f in qfiles.values())
    print(f"sources {len(sources)}, questions {nq} (+{nu} unmatched), stems {sum(len(f['stems']) for f in qfiles.values())}, "
          f"notes {sum(len(v) for v in nfiles.values())}, untagged note chunks {sum(missing_notes.values())}")
    print("changed, dropped and counted:", dict(dropped))


def place(br, out_kg, shared):
    """The root a branch's files go to: kg/common for the shared branches when the run writes them, else out_kg."""
    return shared if shared and br in SHARED else out_kg


def counts(out_kg, qfiles=None, nfiles=None, shared=None):
    """Questions and notes per branch: on disk under out_kg (and shared), or in the qfiles/nfiles about to be written."""
    c = defaultdict(lambda: [0, 0])
    if qfiles is None:
        for root in filter(None, (out_kg, shared)):
            for p in root.glob("*/questions/*.json"):
                c[p.parent.parent.name][0] += len(json.loads(p.read_text(encoding="utf-8"))["questions"])
            for p in root.glob("*/notes/*.json"):
                c[p.parent.parent.name][1] += len(json.loads(p.read_text(encoding="utf-8")))
    else:
        for (br, _), f in qfiles.items():
            c[br][0] += len(f["questions"])
        for (br, _), notes in nfiles.items():
            c[br][1] += len(notes)
    return c


def check_drop(out_kg, qfiles, nfiles, allow, limit=0.05, shared=None):
    """Stop before writing anything if a branch would lose more than 5% of its questions or notes (--allow-drop to accept)."""
    old, new = counts(out_kg, shared=shared), counts(out_kg, qfiles, nfiles)
    drops = [f"{br} {kind}: {o[i]} -> {new[br][i]}" for br, o in old.items()
             for i, kind in enumerate(("questions", "notes")) if o[i] and new[br][i] < o[i] * (1 - limit)]
    if drops and not allow:
        raise SystemExit("link.py: nothing written; these would drop by more than 5% (re-run with --allow-drop if meant):\n  "
                         + "\n  ".join(drops))


def write_items(out_kg, qfiles, nfiles, shared=None):
    """Write every course file first, then delete only stale ones (a course left with no items) under out_kg.

    Writing before deleting means a crash leaves the old files in place, and nothing outside out_kg is touched.
    """
    written = set()
    for kind, files in (("questions", qfiles), ("notes", nfiles)):
        for (br, cid), data in files.items():
            p = place(br, out_kg, shared) / br / kind / f"{cid}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
            written.add(p)
    stale = [p for root in filter(None, (out_kg, shared)) for kind in ("questions", "notes")
             for p in root.glob(f"*/{kind}/*.json") if p not in written]
    for p in stale:
        p.unlink()
    if stale:
        print("removed stale course files:", ", ".join(p.as_posix() for p in stale))
    return stale


if __name__ == "__main__":
    main()

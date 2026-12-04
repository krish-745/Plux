"""Prepare a local, unshipped T215 teaching batch from the internal More Data ZIP."""

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kg.course_notes import additions, read_json
from pipeline.ext_extract import ASSESSMENT, matched_skills, pages
from pipeline.scrub_text import LEFT_CODE, SPACED_CODE

# scrub_text imports the in-repo ingest helpers through clean.py.
from kb.ingest.text import EMAIL, INSTITUTE, ROLL_LINE, clean

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "More Data/Structured Raw Data(Internal)/"
GRAPHS = ("cs", "me", "econ", "common")
TEACHING = {"Notes": "lecture_notes", "Lecture_Slides": "slides"}
ASSESSMENTS = {"PYQ", "Tutorials", "Assignments"}
ASSESSMENT_NAME = re.compile(r"\b(?:pyqs?|quiz(?:zes)?|tutorials?|midsem|endsem|mse|ese)\b", re.I)
SEED_KEYS = {
    "documents": ("sha256",),
    "kg_nodes": ("id",),
    "kg_notes": ("id",),
    "kg_edges": ("src", "dst", "type"),
}


def relative_path(path):
    member = PurePosixPath(path)
    if member.is_absolute() or ".." in member.parts:
        raise ValueError("unsafe manifest path")
    return member


def classify(row):
    kind = row["resource_type"]
    licence = "internal_only" if kind == "Books" else ""
    if row["review"] != "no":
        return "review", licence
    if kind == "Books":
        return "internal_only", licence
    if kind in ASSESSMENTS:
        return "assessment", licence
    if kind not in TEACHING:
        return "non_teaching", licence
    path = relative_path(row["dest_path"])
    for segment in (*path.parts[3:-1], path.stem):
        label = re.sub(r"[_-]|(?<=[A-Za-z])(?=[0-9])", " ", segment)
        if ASSESSMENT.search(label) or ASSESSMENT_NAME.search(label):
            return "assessment", licence
    if row["dup_check"] not in {"", "clean"}:
        return "duplicate_signal", licence
    return "candidate", licence


def tier1_inputs(rows, output_root):
    """Discover completed local results for the bank lane without opening their content."""
    ready = []
    for row in rows:
        if row["resource_type"] not in ASSESSMENTS or classify(row)[0] != "assessment":
            continue
        source = relative_path(row["dest_path"])
        if source.suffix.lower() != ".pdf":
            continue
        path = source.parent / source.stem / source.with_suffix(".md").name
        if (output_root / path).is_file():
            ready.append((row["sha256"], path))
    return sorted(ready)


@dataclass
class Candidate:
    sha256: str
    graph: str
    course: str
    kind: str
    skill_pages: dict
    text_pages: dict


def select(candidates, held_sources):
    # Cover a skill with the highest-ranked source in this batch. A source may cover several gaps.
    selected = []
    ranked = sorted(candidates, key=lambda c: (
        c.kind != "Notes", -len({s for skills in c.skill_pages.values() for s in skills}), c.sha256,
    ))
    supported = set()
    for candidate in ranked:
        skill_pages = {}
        missing = {s for skills in candidate.skill_pages.values() for s in skills
                   if held_sources[s] < 2 and s not in supported}
        for number, skills in sorted(candidate.skill_pages.items(), key=lambda pair: (-len(pair[1]), pair[0])):
            new = missing.intersection(skills)
            if new:
                skill_pages[number] = tuple(sorted(new))
                missing -= new
        if skill_pages:
            selected.append(Candidate(candidate.sha256, candidate.graph, candidate.course, candidate.kind,
                                      skill_pages, {n: candidate.text_pages[n] for n in skill_pages}))
            supported.update(s for skills in skill_pages.values() for s in skills)
    return selected


def title_key(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def baseline(root):
    """Use unique seeded course titles and checked graph edges, keeping raw course codes private."""
    courses, profiles, counts = defaultdict(set), defaultdict(dict), Counter()
    held_sources, held_digests = defaultdict(set), set()
    for graph in GRAPHS:
        seed = root / "seed_data/kg" / graph
        docs = {r["sha256"]: r for r in read_json(seed / "documents.json")}
        held_digests.update(docs)
        notes = {r["id"]: r for r in read_json(seed / "kg_notes.json")}
        counts.update((graph, docs[r["sha256"]]["course_code"]) for r in notes.values() if r["sha256"] in docs)
        for row in read_json(seed / "kg_courses.json"):
            courses[title_key(row["name"])].add((graph, row["course_code"]))
        skills = {r["id"]: r for r in read_json(seed / "kg_skills.json")}
        nodes = {r["id"]: r["kind"] for r in read_json(seed / "kg_nodes.json")}
        for edge in read_json(seed / "kg_edges.json"):
            src, skill, kind = edge["src"], edge["dst"], edge["type"]
            if kind == "covers":
                if src in notes:
                    held_sources[skill].add(notes[src]["sha256"])
                elif nodes.get(src) == "resource":
                    held_sources[skill].add(src)
            if kind in {"tests", "needs"} and skill in skills:
                p = skills[skill]
                profiles[(graph, p["course_id"])][skill] = {**p, "aliases": p.get("aliases") or []}
    return courses, profiles, counts, Counter({s: len(docs) for s, docs in held_sources.items()}), held_digests


def office_pages(data, suffix):
    with ZipFile(io.BytesIO(data)) as package:
        if suffix == ".pptx":
            names = [p for p in package.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", p)]
            names.sort(key=lambda p: int(re.search(r"(\d+)\.xml$", p)[1]))
        else:
            names = ["word/document.xml"]
        for number, name in enumerate(names, 1):
            xml = ElementTree.fromstring(package.read(name))
            yield number, "\n".join(node.text or "" for node in xml.iter() if node.tag.endswith("}t"))


def raw_pages(data, suffix, pdftotext):
    if suffix in {".pptx", ".docx"}:
        yield from office_pages(data, suffix)
    elif suffix == ".pdf":
        yield from pages(data, suffix, pdftotext)


def scrub(text, terms):
    text = clean(text)
    text = LEFT_CODE.sub("[course]", SPACED_CODE.sub(lambda m: m[1] + m[2], text))
    for term in terms:
        text = re.sub(re.escape(term), "[private]", text, flags=re.I)
    return text.strip()


def private_terms(path):
    terms = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    team = ROOT / "team.yaml"
    if team.exists():
        terms += re.findall(r"^\s+- name:\s*(.+)$", team.read_text(encoding="utf-8"), re.M)
    return sorted(set(terms) | {"/Users/", "noreply.github.com"}, key=lambda term: (-len(term), term.casefold()))


def anonymous(text, terms):
    low = text.casefold()
    return not (INSTITUTE.search(text) or EMAIL.search(text) or ROLL_LINE.search(text) or LEFT_CODE.search(text)
                or any(term.casefold() in low for term in terms))


def collect(rows, archive, courses, profiles, held, held_digests, terms, pdftotext):
    candidates, audit = [], {}
    with ZipFile(archive) as bundle:
        for row in rows:
            sha = row["sha256"]
            if not re.fullmatch(r"[0-9a-f]{64}", sha) or sha in audit:
                raise ValueError("manifest contains an invalid or repeated SHA-256")
            reason, licence = classify(row)
            mapped = courses.get(title_key(row["course_title"]), set())
            graph, course = next(iter(mapped)) if len(mapped) == 1 else ("", "")
            result = {"sha256": sha, "graph": graph, "course": course, "kind": row["resource_type"],
                      "licence": licence, "reason": reason, "text_state": ""}
            audit[sha] = result
            if reason not in {"candidate", "internal_only"}:
                continue
            profile = {s: p for s, p in profiles[graph, course].items() if held[s] < 2}
            if reason == "candidate":
                if not graph or not profile or sha in held_digests:
                    result["reason"] = ("exact_duplicate" if sha in held_digests
                                        else "no_target_course" if not graph else "no_target_skill_gap")
                    continue
            suffix = relative_path(row["dest_path"]).suffix.lower()
            if suffix not in {".pdf", ".docx", ".pptx"}:
                result["text_state"] = "image_no_ocr" if suffix in {".png", ".jpeg", ".jpg"} else "unsupported"
                if reason == "candidate":
                    result["reason"] = result["text_state"]
                continue
            try:
                with bundle.open(PREFIX + relative_path(row["dest_path"]).as_posix()) as stream:
                    data = stream.read()
                if hashlib.sha256(data).hexdigest() != sha:
                    raise ValueError("member hash differs from manifest")
                found_text, usable, skill_pages, text_pages = False, False, {}, {}
                for number, text in raw_pages(data, suffix, pdftotext):
                    if not any(ch.isalnum() for ch in text):
                        continue
                    found_text = True
                    if reason == "internal_only":
                        break
                    cleaned = scrub(text, terms)
                    if not cleaned or not anonymous(cleaned, terms):
                        continue
                    usable = True
                    if skills := matched_skills(cleaned, profile):
                        skill_pages[number] = tuple(skills)
                        text_pages[number] = cleaned
            except (BadZipFile, ElementTree.ParseError, KeyError, OSError, subprocess.SubprocessError):
                result["text_state"] = "extraction_error"
                if reason == "candidate":
                    result["reason"] = "extraction_error"
                continue
            result["text_state"] = "text" if found_text else "scan_no_ocr"
            if reason == "internal_only":
                continue
            if skill_pages:
                candidates.append(Candidate(sha, graph, course, row["resource_type"], skill_pages, text_pages))
            else:
                result["reason"] = ("no_matching_skill" if usable else
                                    "no_anonymous_text" if found_text else "scan_no_ocr")
    return candidates, audit


def append_json(path, rows, key):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[]\n", encoding="utf-8")
    extra = additions(path, rows, key)
    if extra:
        prefix = path.read_text(encoding="utf-8").rstrip().removesuffix("]").rstrip()
        sep = "\n" if prefix == "[" else ",\n"
        payload = ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in extra)
        path.write_text(f"{prefix}{sep}{payload}\n]\n", encoding="utf-8")


def stage(root, selected, terms):
    """Add rows to the existing intake/notes path and to its packaged seed representation."""
    tables = defaultdict(lambda: defaultdict(list))
    graph_notes, graph_sources = defaultdict(list), defaultdict(list)
    for c in selected:
        sha, course, graph = c.sha256, c.course, c.graph
        note_id, source_id = f"n_more_{sha[:20]}", f"src_more_{sha[:20]}"
        pages = sorted(c.skill_pages)
        skills = sorted({s for related in c.skill_pages.values() for s in related})
        title = f"{course} · {TEACHING[c.kind].replace('_', ' ')} · {sha[:8]}"
        text = "\n\n".join(c.text_pages[p] for p in pages)
        if not anonymous(title + "\n" + text, terms):
            raise ValueError("selected note failed anonymity")
        links = [{"skill": s, "w": round(0.99 / len(skills), 5)} for s in skills]
        graph_sources[graph].append({"id": source_id, "sha256": sha, "kind": TEACHING[c.kind],
                                     "course_id": course, "label": title, "pages": None})
        graph_notes[graph, course].append({"id": note_id, "course_id": course, "from_source": source_id,
                                          "title": title, "pages": pages, "covers": links,
                                          "review": {"status": "proposed", "tagged_by": "data_intake"}})
        table = tables[graph]
        table["documents"].append({"sha256": sha, "title": title, "doc_type": TEACHING[c.kind], "bucket": "kg_seed",
                                   "department": None, "course_code": course, "exam_year": None, "semester": None,
                                   "exam_kind": None, "page_count": None})
        table["kg_nodes"].append({"id": note_id, "kind": "note", "origin": "internal", "graph": graph})
        table["kg_notes"].append({"id": note_id, "name": title, "sha256": sha, "pages": pages, "note_text": text})
        table["kg_edges"].extend({"src": note_id, "dst": link["skill"], "type": "covers", "w": link["w"]}
                                 for link in links)
    for graph, table in tables.items():
        for name, rows in table.items():
            append_json(root / "seed_data/kg" / graph / f"{name}.json", rows, SEED_KEYS[name])
        append_json(root / "kg" / graph / "intake/note_sources.json", graph_sources[graph], ("id",))
    for (graph, course), rows in graph_notes.items():
        append_json(root / "kg" / graph / "intake/notes" / f"more_internal_{course}.json", rows, ("id",))


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--anonymity-terms", required=True, type=Path)
    parser.add_argument("--pdftotext", default="pdftotext")
    parser.add_argument("--tier1-root", type=Path)
    parser.add_argument("--stage", action="store_true", help="stage candidate teaching rows for local eval")
    args = parser.parse_args()
    with args.manifest.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    args.out.mkdir(parents=True, exist_ok=True)
    terms = private_terms(args.anonymity_terms)
    courses, profiles, before, held, held_digests = baseline(ROOT)
    candidates, audit = collect(rows, args.archive, courses, profiles, held, held_digests, terms, args.pdftotext)
    chosen = select(candidates, held)
    selected = {c.sha256 for c in chosen}
    for row in audit.values():
        if row["reason"] == "candidate":
            row["reason"] = "best_for_unfilled_skill" if row["sha256"] in selected else "lower_rank"
    fields = ("sha256", "graph", "course", "kind", "licence", "reason", "text_state")
    write_csv(args.out / "selected.csv", [audit[sha] for sha in sorted(selected)], fields)
    write_csv(args.out / "dropped.csv", [row for sha, row in audit.items() if sha not in selected], fields)
    write_csv(args.out / "review.csv", [row for row in audit.values() if row["reason"] == "review"], fields)
    write_csv(args.out / "scans.csv", [row for row in audit.values()
              if row["text_state"] in {"scan_no_ocr", "image_no_ocr"}], fields)
    added = Counter((c.graph, c.course) for c in chosen)
    mapped = {(r["graph"], r["course"]) for r in audit.values() if r["graph"] and r["kind"] in TEACHING}
    write_csv(args.out / "course-counts.csv", [
        {"graph": g, "course": c, "before": before[g, c], "candidate_after": before[g, c] + added[g, c]}
        for g, c in sorted(mapped)
    ], ("graph", "course", "before", "candidate_after"))
    if args.tier1_root:
        # TODO(T215): send ready hashes through Tier 1 bank intake, G1 and served-completeness before release.
        ready = tier1_inputs(rows, args.tier1_root)
        (args.out / "tier1-ready-hashes.json").write_text(json.dumps([sha for sha, _ in ready], indent=2) + "\n")
        print("Tier 1 assessment results present:", len(ready))
    if args.stage:
        stage(ROOT, chosen, terms)
    print("Manifest:", len(rows), "courses with selected notes:", len(added))
    print("Disposition:", dict(sorted(Counter(r["reason"] for r in audit.values()).items())))


if __name__ == "__main__":
    main()

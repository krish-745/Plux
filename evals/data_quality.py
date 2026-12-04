"""Audit the packaged seed and report the remaining PRD v2 release evidence."""

import argparse
import csv
import json
from collections import Counter, defaultdict, deque
from pathlib import Path

from kg import release

ROOT = Path(__file__).resolve().parents[1]
GRAPHS = ("common", "cs", "design", "econ", "founder", "me")
PROGRAMMES = {
    "CSE": "cs/cse", "AI & DS": "cs/aids", "Mechanical": "me/me", "Economics": "econ/econ",
}
OWNERS = {
    "DQ-01": "tech-pm / tech-3", "DQ-02": "tech-1 / tech-3", "DQ-03": "tech-1 / tech-3",
    "DQ-04": "tech-3", "DQ-05": "tech-3", "DQ-06": "product lead", "DQ-07": "product lead / tech-pm",
    "DQ-08": "product lead / tech-pm", "DQ-09": "tech-1", "DQ-10": "tech-1 / tech-3",
    "DQ-11": "tech-1", "DQ-12": "tech-3", "DQ-13": "tech-3", "DQ-14": "tech-3",
    "DQ-15": "tech-1", "DQ-16": "tech-pm / product lead",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def text_present(value):
    return isinstance(value, str) and bool(value.strip())


def cyclic_nodes(edges):
    """The number of nodes left after removing every node in acyclic order."""
    next_nodes = defaultdict(set)
    incoming = Counter()
    for source, target in set(edges):
        next_nodes[source].add(target)
        incoming[target] += 1
        incoming.setdefault(source, 0)
    ready = deque(node for node, count in incoming.items() if count == 0)
    while ready:
        for target in next_nodes[ready.popleft()]:
            incoming[target] -= 1
            if incoming[target] == 0:
                ready.append(target)
    return sum(count > 0 for count in incoming.values())


def load_seed():
    folders = ROOT / "seed_data" / "kg"
    return {
        graph: {path.stem: read_json(path) for path in sorted((folders / graph).glob("*.json"))}
        for graph in GRAPHS
    }


def course_materials(seed, graphs, bank_items):
    counts = defaultdict(Counter)
    for name in graphs:
        graph = seed[name]
        source_courses = {row["sha256"]: row["course_code"] for row in graph["documents"]}
        questions = {row["id"]: row["source"] for row in graph["kg_questions"] if row["kind"] == "question"}
        for note in graph["kg_notes"]:
            course = source_courses.get(note["sha256"])
            if course and text_present(note["note_text"]):
                counts[course]["notes"] += 1
        for source in graph["kg_question_sources"]:
            course = source_courses.get(source["sha256"])
            kind = questions.get(source["question_id"])
            if course and kind in ("pyq", "tutorial", "assignment"):
                counts[course][kind] += 1
                if kind == "pyq":
                    trust, failures, _ = bank_items[source["question_id"]]
                    counts[course]["pyq_checked"] += trust == "machine-checked"
                    counts[course]["pyq_needs_figure"] += "needs_figure" in failures
                    counts[course]["pyq_missing_year"] += not source.get("year")
    return counts


def skill_and_course_coverage(seed, bank_items):
    course_files = {
        path.stem: read_json(path)
        for path in sorted((ROOT / "kg").glob("*/*/courses/*.json"))
    }
    coverage = {}
    for name, path in PROGRAMMES.items():
        view = read_json(ROOT / "kg" / path / "out" / "graph.json")
        groups = defaultdict(Counter)
        graph_name = path.split("/")[0]
        graphs = ("common", graph_name)
        materials = course_materials(seed, graphs, bank_items)
        packaged = {course["id"]: course for graph in graphs for course in seed[graph]["kg_courses"]}
        course_rows = []
        for programme_course in view["courses"]:
            code = programme_course["course_id"]
            raw = course_files.get(code, {})
            course = packaged.get(code, {})
            counts = materials[code]
            group = groups[programme_course["course_type"]]
            group["courses"] += 1
            group["packaged"] += bool(course)
            group["topic_tree"] += bool(raw.get("topics"))
            group["all_fields"] += all((
                raw.get("topics"),
                raw.get("learning_objectives"),
                course.get("credits") is not None,
                isinstance(raw.get("prerequisites"), list),
                course.get("course_type") == programme_course["course_type"],
            ))
            course_rows.append({
                "code": code,
                "name": programme_course["course_name"],
                "type": programme_course["course_type"],
                "semester": programme_course["semester"],
                "packaged": bool(course),
                "notes": counts["notes"],
                "pyqs": counts["pyq"],
                "pyqs_machine_checked": counts["pyq_checked"],
                "pyqs_needs_figure": counts["pyq_needs_figure"],
                "pyqs_missing_year": counts["pyq_missing_year"],
                "tutorials": counts["tutorial"],
                "assignments": counts["assignment"],
            })
        remaining = cyclic_nodes(
            (edge["from"], edge["to"]) for edge in view["edges"] if edge["type"] == "requires"
        )
        coverage[name] = {
            "by_type": dict(groups),
            "skill_prerequisite_nodes_unresolved": remaining,
            "courses": course_rows,
        }
    return coverage


def release_manifest_path(release_ref=None):
    if release_ref is None:
        _, path = release.latest()
    else:
        requested = Path(release_ref)
        if requested.suffix.lower() == ".json":
            if requested.is_absolute() or len(requested.parts) > 1:
                path = requested if requested.is_absolute() else ROOT / requested
            else:
                path = release.OUT / requested.name
        else:
            path = release.OUT / f"{requested.name}.json"
    if path is None:
        raise ValueError("No bank release manifest found")
    if not path.is_file():
        raise FileNotFoundError(f"Bank release manifest not found: {path}")
    return path


def question_evidence(seed, bank_items, release_ref=None):
    shared = {"cs": ("cs", "common")}
    bank_question_sources = Counter()
    machine_counts = Counter()
    machine_ids = set()
    figure_items = set()
    for graph in GRAPHS:
        for question in seed[graph]["kg_questions"]:
            if question["kind"] != "question":
                continue
            question_id = question["id"]
            trust, failures, _ = bank_items[question_id]
            bank_question_sources[question["source"]] += 1
            if "needs_figure" in failures:
                figure_items.add(question_id)
            if trust == "machine-checked":
                machine_ids.add(question_id)
                machine_counts[question["source"]] += 1
    by_goal = {}
    for graph in GRAPHS:
        tests = defaultdict(set)
        for visible in shared.get(graph, (graph,)):
            for edge in seed[visible]["kg_edges"]:
                if edge["type"] == "tests" and edge["src"] in machine_ids:
                    tests[edge["dst"]].add(edge["src"])
        needs = defaultdict(dict)
        for edge in seed[graph]["kg_edges"]:
            if edge["type"] == "needs":
                needs[edge["src"]][edge["dst"]] = edge["w"]
        for goal in seed[graph]["kg_goals"]:
            units = needs[goal["id"]]
            priority = {unit: len(tests[unit]) for unit, weight in sorted(units.items()) if (weight or 0) >= 0.7}
            by_goal[goal["id"]] = {
                "units": len(units),
                "at_least_two": sum(len(tests[unit]) >= 2 for unit in units),
                "at_least_three": sum(len(tests[unit]) >= 3 for unit in units),
                "priority_units": priority,
                "priority_with_three": sum(count >= 3 for count in priority.values()),
            }
    manifest_path = release_manifest_path(release_ref)
    pinned = read_json(manifest_path)
    package_sha = release.bank_sha(GRAPHS)
    return {
        "release": pinned["version"],
        "sha": package_sha,
        "release_sha_matches": package_sha == pinned["bank_sha"],
        "questions_by_source": dict(bank_question_sources),
        "machine_checked_by_source": dict(machine_counts),
        "figure_items": len(figure_items),
        "figure_items_machine_checked": len(figure_items & machine_ids),
        "by_goal": by_goal,
        "release_goal_units": {entry["goal"]: entry["units"] for entry in pinned["go_no_go"]["goals"]},
        "g3": pinned["gates"].get("G3", {}),
        "g3_receipts": pinned.get("g3_receipts", {}),
    }




def generated_key_evidence(seed, bank_items):
    archived = {}
    for path in sorted((ROOT / "bank" / "out").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                archived[item["id"]] = item
    packaged = {row["question_id"]: row for graph in seed.values() for row in graph["kg_answers"]}
    checked = [item_id for item_id, (_, _, code_key) in bank_items.items() if code_key]
    mismatches = []
    for item_id in checked:
        expected, actual = archived.get(item_id), packaged.get(item_id)
        if expected is None or actual is None or (
            str(expected.get("answer")) != str(actual.get("answer")) or expected.get("options") != actual.get("options")
        ):
            mismatches.append(item_id)
    return {"recorded_code_keys": len(checked), "mismatch_ids": sorted(mismatches)}


def note_evidence(seed):
    documents = {row["sha256"]: row for graph in seed.values() for row in graph["documents"]}
    buckets = Counter()
    anomalies = []
    note_parts = Counter()
    for graph in seed.values():
        notes = {note["id"]: note for note in graph["kg_notes"]}
        for note in notes.values():
            doc = documents.get(note["sha256"], {})
            pages = note.get("pages") or []
            total = doc.get("page_count") or 0
            if not pages and doc.get("doc_type") == "project_note":
                kind = "project_source_without_pdf_pages"
            elif not pages or any(type(page) is not int or page < 1 for page in pages):
                kind = "missing_or_nonpositive"
            elif total <= 0:
                kind = "source_page_count_unknown"
            elif max(pages) > total:
                kind = "outside_source_page_count"
            else:
                kind = "within_source_page_count"
            buckets[kind] += 1
            if kind in ("missing_or_nonpositive", "outside_source_page_count"):
                anomalies.append(note["id"])
        for part in graph["kg_note_parts"]:
            parent = notes.get(part["note_id"], {})
            pages = part.get("pages") or []
            note_parts["total"] += 1
            note_parts["with_parent_locators"] += bool(pages and set(pages) <= set(parent.get("pages") or []))
    return {"locations": dict(buckets), "anomalous_note_ids": sorted(anomalies), "note_parts": dict(note_parts)}


def pyq_evidence(seed, bank_items):
    next_review = defaultdict(list)
    locations = {}
    courses = {row["course_code"]: row for graph in seed.values() for row in graph["kg_courses"]}
    dedup = defaultdict(list)
    evidence = Counter()
    for graph_name, graph in seed.items():
        questions = {row["id"]: row for row in graph["kg_questions"]}
        answers = {row["question_id"]: row for row in graph["kg_answers"]}
        documents = {row["sha256"]: row for row in graph["documents"]}
        for source in graph["kg_question_sources"]:
            question_id = source["question_id"]
            code = documents.get(source["sha256"], {}).get("course_code")
            course = courses.get(code, {})
            locations[question_id] = {
                "id": question_id, "graph": graph_name, "course_code": code,
                "course_type": course.get("course_type"), "programmes": course.get("programmes") or [],
                "year": source.get("year"), "exam": source.get("exam"),
                "number": source.get("number"), "source_sha": source["sha256"],
            }
            evidence["sourced_items"] += 1
            evidence["with_exam_and_number"] += bool(source.get("exam") and source.get("number"))
            evidence["pyqs_without_year"] += questions[source["question_id"]]["source"] == "pyq" and not source.get("year")
        for question_id, question in questions.items():
            if question["kind"] != "question":
                continue
            tier, failures, _ = bank_items[question_id]
            stem = questions.get(question["stem_id"], {}).get("question_text") or ""
            key = answers.get(question_id, {})
            option_texts = tuple(key.get("options") or [])
            signature = (question["format"], stem, question["question_text"], option_texts)
            dedup[signature].append((question_id, tier == "machine-checked"))
            if question["source"] != "pyq" or tier == "machine-checked":
                continue
            if "needs_figure" in failures:
                next_review["missing_context"].append(question_id)
            elif failures and set(failures) <= {"mcq_key", "msq_key", "numeric_answer"}:
                next_review["key_only"].append(question_id)
            elif not failures and question["format"] in release.OBJECTIVE:
                next_review["objective_with_stored_key"].append(question_id)
    def review_order(row):
        core = (row.get("course_type") or "").casefold() == "core"
        year = row.get("year")
        return (not core, -(int(year) if year else 0), row["graph"], row.get("course_code") or "", row["id"])

    records = {
        reason: sorted((locations.get(item, {"id": item, "graph": "unknown"}) for item in ids), key=review_order)
        for reason, ids in next_review.items()
    }
    return {
        "question_locators": dict(evidence),
        "pyq_review_records": records,
        "pyq_review_ids": {reason: sorted(ids) for reason, ids in next_review.items()},
        "identical_prompt_groups": [
            {"items": [item for item, _ in rows],
             "machine_checked": [item for item, checked in rows if checked]}
            for rows in dedup.values() if len(rows) > 1
        ],
    }


def collect(release_ref=None):
    seed = load_seed()
    bank_items = {
        question["id"]: (trust, failures, code_key)
        for graph in GRAPHS
        for question, failures, code_key, _, trust in release.judge(graph)
    }
    courses = [course for graph in seed.values() for course in graph["kg_courses"]]
    slots = [slot for graph in seed.values() for slot in graph["kg_programme_slots"]]
    nodes = {node["id"] for graph in seed.values() for node in graph["kg_nodes"]}
    edges = [edge for graph in seed.values() for edge in graph["kg_edges"]]
    documents = [doc for graph in seed.values() for doc in graph["documents"]]
    doc_hashes = {doc["sha256"] for doc in documents}
    note_rows = [note for graph in seed.values() for note in graph["kg_notes"]]
    source_rows = [source for graph in seed.values() for source in graph["kg_question_sources"]]
    course_ids = {course["id"] for course in courses}
    slot_keys = {(slot["programme"], slot["slot"], slot["course_id"]) for slot in slots}
    with (ROOT / "kg" / "audit" / "sheet.csv").open(encoding="utf-8-sig", newline="") as stream:
        audit = list(csv.DictReader(stream))
    audit_sample = [row for row in audit if row["kind"] in ("course_skill", "goal_skill", "frozen_skill")]
    return {
        "programme_coverage": skill_and_course_coverage(seed, bank_items),
        "bank": question_evidence(seed, bank_items, release_ref),
        "generated_keys": generated_key_evidence(seed, bank_items),
        "note_citations": note_evidence(seed),
        "question_followup": pyq_evidence(seed, bank_items),
        "integrity": {
            "courses": len(courses),
            "duplicate_course_codes": len(courses) - len({course["course_code"] for course in courses}),
            "slot_rows": len(slots),
            "duplicate_slots": len(slots) - len(slot_keys),
            "unresolved_slots": sum(slot["course_id"] not in course_ids for slot in slots),
            "unresolved_edge_endpoints": sum(edge["src"] not in nodes or edge["dst"] not in nodes for edge in edges),
        },
        "provenance": {
            "documents": len(documents),
            "documents_with_as_of": sum(text_present(doc.get("as_of")) for doc in documents),
            "note_rows": len(note_rows),
            "notes_with_text": sum(text_present(note.get("note_text")) for note in note_rows),
            "notes_with_document": sum(note["sha256"] in doc_hashes for note in note_rows),
            "question_source_rows": len(source_rows),
            "question_sources_with_document": sum(source["sha256"] in doc_hashes for source in source_rows),
        },
        "human_audit": {
            "samples": len(audit_sample),
            "frozen_skills": sum(row["kind"] == "frozen_skill" for row in audit_sample),
            "journey_skill_candidates": sum(row["kind"] == "journey_skill_candidate" for row in audit),
            "first_labels": sum(text_present(row["label"]) for row in audit_sample),
            "paired_labels": sum(text_present(row["label"]) and text_present(row["label_b"]) for row in audit_sample),
        },
    }


def result(status, detail):
    return {"status": status, "detail": detail}


def checks(measured):
    integrity = measured["integrity"]
    content = measured["programme_coverage"].values()
    provenance = measured["provenance"]
    bank = measured["bank"]
    duplicate_or_dangling = any(integrity[k] for k in (
        "duplicate_course_codes", "duplicate_slots", "unresolved_slots", "unresolved_edge_endpoints",
    ))
    skill_cycles = any(row["skill_prerequisite_nodes_unresolved"] for row in content)
    full_catalogue = all(
        row["by_type"]["Core"]["all_fields"] >= 0.95 * row["by_type"]["Core"]["courses"]
        for row in content
    )
    dated = provenance["documents"] > 0 and provenance["documents_with_as_of"] == provenance["documents"]
    references_resolve = (
        provenance["notes_with_document"] == provenance["note_rows"]
        and provenance["question_sources_with_document"] == provenance["question_source_rows"]
        and not measured["note_citations"]["anomalous_note_ids"]
    )
    goal_units = {goal: row["units"] for goal, row in bank["by_goal"].items()}
    required_goals = {"goal_ai_engineer", "goal_software_engineer"}
    question_coverage_measured = (
        bank["release_sha_matches"]
        and required_goals <= goal_units.keys()
        and all(goal_units.values())
        and goal_units == bank["release_goal_units"]
    )
    return {
        "DQ-01": result("BLOCKED", "Formal course/rule/minor schema and typed policy input required."),
        "DQ-02": result("FAIL" if duplicate_or_dangling else "PARTIAL", "Packaged key, slot and edge checks ran. Sourced academic prerequisites required."),
        "DQ-03": result("FAIL" if skill_cycles else "PARTIAL", "Skill prerequisite graphs checked for cycles. Academic prerequisite rows required."),
        "DQ-04": result("BLOCKED", "Reconciled curriculum PDF, course-page and graph evidence required."),
        "DQ-05": result("BLOCKED", "Verified academic prerequisites and term offerings required."),
        "DQ-06": result("BLOCKED", "Human rule census against quoted clauses required."),
        "DQ-07": result("BLOCKED", "Human stratified accuracy, frozen-skill validation and Wilson interval required."),
        "DQ-08": result("BLOCKED", "Human and tagger labels with agreement, abstentions and confusion matrix required."),
        "DQ-09": result("FAIL" if measured["generated_keys"]["mismatch_ids"] else "PARTIAL",
                        "G3 receipts and packaged G4 keys checked. The blind-solver release bar still needs a complete receipt."),
        "DQ-10": result("PASS" if full_catalogue else "FAIL", "Core catalogue field coverage measured against the 95% bar. Types reported separately."),
        "DQ-11": result("PASS" if question_coverage_measured else "FAIL", (
            "Two-item coverage measured on goal and shared graphs, with denominators validated against the bank manifest."
            if question_coverage_measured else "Bank SHA, required goals or goal-unit denominators differ from the release evidence."
        )),
        "DQ-12": result("BLOCKED", "Typed policy rows or documented not-published statuses required for all four rule kinds."),
        "DQ-13": result("PARTIAL" if dated else "FAIL", "Document effective dates checked. Current-term cross-source evidence required."),
        "DQ-14": result("PARTIAL" if references_resolve else "FAIL", "Document joins, note page locators and question numbers checked. Source snapshots and sources.csv required."),
        "DQ-15": result("FAIL" if bank["figure_items_machine_checked"] else "PARTIAL", "Figure flags and exact prompt matches audited. Question vectors are needed for the release duplicate rate at the PRD threshold."),
        "DQ-16": result("BLOCKED", "Full profile release receipt required for runtime plannability, PS cases, privacy and survey marginals."),
    }


def render(data):
    overall = "PASS" if data["release_ready"] else "INCOMPLETE"
    lines = [
        "# PRD v2 data quality gate", "", f"Release status: **{overall}**", "",
        "| Check | Status | What the check establishes or needs | Owner |", "| --- | --- | --- | --- |",
    ]
    lines.extend(f"| {key} | {r['status']} | {r['detail']} | {r['owner']} |" for key, r in data["checks"].items())
    lines.extend([
        "", "## DQ-11 practice coverage", "",
        "| Goal | ≥2 items | ≥3 items | Units | Priority units with ≥3 items |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    lines.extend(
        f"| {goal} | {r['at_least_two']} | {r['at_least_three']} | {r['units']} | "
        f"{r['priority_with_three']} / {len(r['priority_units'])} |"
        for goal, r in sorted(data["evidence"]["bank"]["by_goal"].items())
    )
    followup = data["evidence"]["question_followup"]
    lines.extend(["", "## PYQ review queues", ""])
    names = {
        "objective_with_stored_key": "Objective item with an unverified stored key",
        "key_only": "Key is the only structural failure",
        "missing_context": "Missing figure or other required context",
    }
    lines.extend(f"- {names[reason]} — {len(ids):,}" for reason, ids in sorted(followup["pyq_review_ids"].items()))
    audit = data["evidence"]["human_audit"]
    lines.extend([
        "", "## Human audit", "",
        f"- {audit['samples']} sampled items, including {audit['frozen_skills']} ratified journey cards.",
        f"- {audit['journey_skill_candidates']} journey card candidates.",
        f"- {audit['first_labels']} primary labels and {audit['paired_labels']} paired reviewer labels.",
    ])
    lines.extend(["", "See `data_quality.json` for exact IDs, the per-course inventory, source verification and bank SHA.", ""])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m evals.data_quality", description=__doc__)
    parser.add_argument("--release", help="bank release name or manifest path; defaults to the latest release")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "evals" / "out")
    args = parser.parse_args(argv)
    evidence = collect(args.release)
    outcomes = {key: {**row, "owner": OWNERS[key]} for key, row in checks(evidence).items()}
    release_ready = all(row["status"] == "PASS" for row in outcomes.values())
    data = {"release_ready": release_ready, "checks": outcomes, "evidence": evidence}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "data_quality.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = render(data)
    (args.out_dir / "data_quality.md").write_text(report, encoding="utf-8")
    print(report, end="")
    return 0 if release_ready else 1


if __name__ == "__main__":
    raise SystemExit(main())

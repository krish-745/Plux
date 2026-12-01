"""Aggregate past-paper evidence from the kg seed export."""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed_data" / "kg"
GRAPHS = ("common", "cs", "me", "econ")


@dataclass(frozen=True)
class Item:
    question_id: str
    marks: float | None
    paper_marks: float | None
    tests: tuple


@dataclass(frozen=True)
class Paper:
    paper_id: str
    course_code: str
    exam_kind: str
    year: int
    items: tuple


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    data: object


def _read(seed: Path, graph: str, name: str) -> list[dict]:
    path = seed / graph / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def _load(seed: Path) -> tuple[list[Paper], dict[str, int]]:
    docs: dict[str, set[str]] = defaultdict(set)
    questions: dict[str, str] = {}
    sources: dict[str, list[dict]] = defaultdict(list)
    tests: dict[str, set[tuple[str, float | None]]] = defaultdict(set)
    for graph in GRAPHS:
        for row in _read(seed, graph, "documents"):
            docs[row["sha256"]].add(row["course_code"])
        for row in _read(seed, graph, "kg_questions"):
            questions[row["id"]] = row["source"]
        for row in _read(seed, graph, "kg_question_sources"):
            sources[row["sha256"]].append(row)
        for row in _read(seed, graph, "kg_edges"):
            if row["type"] == "tests":
                tests[row["src"]].add((row["dst"], row.get("w")))

    conflicts = {key: 0 for key in ("year", "exam", "course", "paper_marks")}
    papers: list[Paper] = []
    for paper_id, rows in sources.items():
        course_values = docs.get(paper_id, set())
        fields = {
            "year": {r.get("year") for r in rows},
            "exam": {r.get("exam") for r in rows},
            "course": course_values,
            "paper_marks": {r.get("paper_marks") for r in rows},
        }
        for field, values in fields.items():
            conflicts[field] += len(values) > 1
        course_code = next(iter(course_values), None)
        if len(course_values) != 1:
            continue
        # Repeated graph exports can repeat a source row; question_id remains the identity.
        by_question = {}
        for row in rows:
            qid = row["question_id"]
            if (qid in questions and questions[qid] == "pyq" and
                    row.get("exam") in ("MSE", "ESE") and row.get("year") is not None):
                by_question.setdefault(qid, row)
        eligible = list(by_question.values())
        if not eligible:
            continue
        first = eligible[0]
        items = tuple(Item(qid, row.get("marks"), row.get("paper_marks"), tuple(sorted(tests.get(qid, ()))))
                      for qid, row in sorted(by_question.items()))
        papers.append(Paper(paper_id, course_code, first["exam"], first["year"], items))
    return papers, conflicts


def load_papers(seed: Path = SEED) -> list[Paper]:
    return _load(Path(seed))[0]


def load_course_topics(course_code: str, seed: Path = SEED) -> dict[str, tuple[str, ...]]:
    courses: set[str] = set()
    topic_ids: set[str] = set()
    edges: list[tuple[str, str]] = []
    skills: set[str] = set()
    for graph in GRAPHS:
        courses.update(r["id"] for r in _read(Path(seed), graph, "kg_courses") if r.get("course_code") == course_code)
        topic_ids.update(r["id"] for r in _read(Path(seed), graph, "kg_topics") if r.get("kind") == "topic")
        skills.update(r["id"] for r in _read(Path(seed), graph, "kg_skills"))
        edges.extend((r["src"], r["dst"]) for r in _read(Path(seed), graph, "kg_edges") if r["type"] == "part_of")
    children: dict[str, list[str]] = defaultdict(list)
    for child, parent in edges:
        children[parent].append(child)
    result: dict[str, tuple[str, ...]] = {}
    for course in courses:
        todo, seen = list(children[course]), set()
        while todo:
            node = todo.pop()
            if node in seen:
                continue
            seen.add(node)
            todo.extend(children[node])
        for topic in topic_ids & seen:
            leaf_ids = set()
            pending = list(children[topic])
            while pending:
                node = pending.pop()
                if node in skills:
                    leaf_ids.add(node)
                else:
                    pending.extend(children[node])
            if leaf_ids:
                result[topic] = tuple(sorted(leaf_ids))
    return result


def paper_badge(papers: list[Paper], course_code: str, skill_id: str) -> Result:
    course_papers = {p.paper_id: p for p in papers if p.course_code == course_code}.values()
    matching = [p for p in course_papers if any(skill_id == skill for item in p.items for skill, _ in item.tests)]
    data = {"n": len(matching), "m": len(course_papers), "years": sorted(p.year for p in matching)}
    if data["m"] >= 3 and data["n"] >= 2:
        return Result("ok", "", data)
    return Result("empty", f"requires at least 3 papers and 2 papers testing the skill (m={data['m']}, n={data['n']})", data)


def exam_topics(papers: list[Paper], course_code: str, topics: dict[str, tuple[str, ...]]) -> Result:
    course_papers = list({p.paper_id: p for p in papers if p.course_code == course_code}.values())
    rows = [
        {"topic_id": topic_id, "n": sum(any(skill in topic_skills for item in paper.items
                                                   for skill, _ in item.tests)
                                             for paper in course_papers), "m": len(course_papers)}
        for topic_id, topic_skills in topics.items()
    ]
    rows.sort(key=lambda row: (-row["n"], row["topic_id"]))
    if len(course_papers) < 3:
        return Result("unavailable", f"requires at least 3 papers (m={len(course_papers)})", None)
    if not topics:
        return Result("unavailable", "no topics provided", None)
    return Result("ok", "", rows)


def exam_skill_marks(papers: list[Paper], course_code: str, exam_kind: str,
                     topics: dict[str, tuple[str, ...]]) -> Result:
    course_papers = {p.paper_id: p for p in papers
                     if p.course_code == course_code and p.exam_kind == exam_kind}
    if not course_papers:
        return Result("unavailable", "no papers for this course and exam kind", None)

    memberships = {(topic_id, skill_id) for topic_id, skill_ids in topics.items() for skill_id in skill_ids}
    totals: dict[tuple[str, str], float] = defaultdict(float)
    used: dict[tuple[str, str], set[str]] = defaultdict(set)
    for paper_id, paper in course_papers.items():
        per_skill: dict[str, float] = defaultdict(float)
        for item in paper.items:
            if item.marks is None:
                continue
            for skill_id, weight in item.tests:
                if weight is not None:
                    per_skill[skill_id] += item.marks * weight
        for topic_id, skill_id in memberships:
            contribution = per_skill.get(skill_id, 0)
            if contribution:
                totals[(topic_id, skill_id)] += contribution
                used[(topic_id, skill_id)].add(paper_id)

    rows = [{"topic_id": topic_id, "skill_id": skill_id, "marks": marks,
             "papers_used": len(used[(topic_id, skill_id)])}
            for (topic_id, skill_id), marks in totals.items() if marks > 0]
    rows.sort(key=lambda row: (row["topic_id"], -row["marks"], row["skill_id"]))
    if not rows:
        return Result("empty", "no skills have positive weighted marks", None)
    return Result("ok", "", rows)

"""Read the T212/T216 release shapes and adapt the graph's existing material."""

from collections import defaultdict
from functools import lru_cache
import json
import re
from math import ceil
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
import yaml

from prototype.api import config

ROOT = Path(__file__).resolve().parents[2] / "kg"
GRAPHS = ("cs", "founder", "design", "me", "econ", "common")
Graph = Literal["cs", "founder", "design", "me", "econ", "common"]
Kind = Literal["note", "note_part", "ext_chunk", "resource"]
Status = Literal["internal", "ship", "ship_nc", "link"]
router = APIRouter(prefix="/api", tags=["learning sources"])


class Passage(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    text: str
    note_id: str | None = None
    graph: Graph
    pages: list[int]
    rank: float
    sources: list[dict]
    kind: Kind
    provenance: Literal["internal", "external"]
    source_id: str
    source_title: str
    skill_ids: list[str]
    citation: str
    licence: str
    status: Status
    section: str | None = None
    url: str | None = None
    doc_type: str | None = None
    nc: bool | None = None
    archive_path: str | None = None


class TeachingSource(BaseModel):
    model_config = ConfigDict(extra="allow")
    item_id: str
    graph: Graph
    source_id: str
    source_kind: Kind
    provenance: Literal["internal", "external_by_skill", "external_by_search"]
    role: Literal["teach", "worked_solution", "origin_candidate"]
    confidence: float
    skill_ids: list[str]
    title: str
    citation: str
    licence: str
    status: Status
    review_state: Literal["auto", "candidate", "approved", "rejected"]
    passage_id: str | None = None
    page: int | None = None
    url: str | None = None
    item_source: str | None = None
    method: str | None = None
    span: dict[str, int] | None = None


def public_url(value):
    try:
        parts = urlsplit(value or "")
        if parts.scheme == "https" and parts.hostname and not parts.username and not parts.password:
            return value
    except ValueError:
        pass
    return None


def _json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


@lru_cache(maxsize=1)
def goal_sets():
    return yaml.safe_load(Path(__file__).with_name("goal_sources.yaml").read_text(encoding="utf-8"))


def profile_graphs(profile):
    from prototype.api import retrieve

    graphs = retrieve.graphs_for(profile)
    configured = goal_sets().get(profile.goal_id, {}).get("graph")
    if configured and configured not in graphs:
        graphs.append(configured)
    return tuple(dict.fromkeys(visible for graph in graphs for visible in retrieve.visible(graph)))


@lru_cache(maxsize=1)
def _release_rows():
    """File adapter until the release-owned tables replace it."""
    passages, teaching = defaultdict(list), defaultdict(list)
    for graph in GRAPHS:
        for name, index in (("passages", passages), ("teaching_sources", teaching)):
            path = ROOT / graph / f"{name}.jsonl"
            if not path.is_file():
                continue
            with path.open(encoding="utf-8") as rows:
                for line in rows:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    if row.get("_sample_placeholder") or row.get("graph") != graph:
                        continue
                    keys = row["skill_ids"] if name == "passages" else [row["item_id"]]
                    for key in keys:
                        index[key].append(row)
    return passages, teaching


@lru_cache(maxsize=1)
def _skill_resources():
    from prototype.api.retrieve import resource_solutions

    index = defaultdict(list)
    solutions = resource_solutions()
    for graph in GRAPHS:
        root = ROOT / graph / "ext"
        registry = {row["id"]: row for row in _json(root / "sources.json", [])}
        for path in sorted((root / "resources").glob("*.json")):
            for row in _json(path, {})["resources"]:
                ref = registry.get(row.get("from_source"), {})
                url = public_url(row.get("url"))
                status = row.get("status") or ref.get("status") or "link"
                if not url or status not in {"link", "ship", "ship_nc"}:
                    continue
                solution = solutions.get(row.get("solution_sha256")) or row.get("solution") or {}
                for edge in row.get("covers", []):
                    index[edge["skill"]].append({
                        **row, "url": url, "status": status, "graph": graph,
                        "source_id": row.get("from_source") or row["id"],
                        "doc_type": row.get("doc_type") or ref.get("kind"),
                        "rank": float(edge["w"]), "solution_url": public_url(solution.get("url")),
                        "solution_title": solution.get("title"), "solution_licence": solution.get("licence"),
                    })
    return index


def _resource_passage(row, skill_id):
    return dict(id=row["id"], text="", note_id=None, graph=row["graph"], pages=[], rank=row["rank"],
                sources=[], kind="resource", provenance="external", source_id=row["source_id"],
                source_title=row["title"], skill_ids=[skill_id], citation=row["title"],
                url=row["url"], licence=row.get("licence") or "unknown", status=row["status"])


def learning_links(skill_id, graphs=GRAPHS):
    """External teaching references for navigation or prep. These carry metadata only."""
    rows = [_resource_passage(row, skill_id) for row in _skill_resources().get(skill_id, ())
            if row["graph"] in graphs and row["role"] in {"teach", "video"}]
    for goal in goal_sets().values():
        if goal["graph"] in graphs:
            rows.extend(_resource_passage(dict(link, id=link["source_id"], rank=1.0, graph=goal["graph"], status="link"),
                                          skill_id)
                        for link in goal.get("links", ()) if skill_id in link["skill_ids"] and public_url(link["url"]))
    return sorted(rows, key=lambda row: (-row["rank"], row["id"]))


def _internal(row, skill_id):
    source = (row.get("sources") or [{}])[0]
    title = row.get("name") or source.get("label") or row["id"]
    pages = row.get("pages") or []
    page_label = f", p. {pages[0]}" if len(pages) == 1 else f", pp. {pages[0]}–{pages[-1]}" if pages else ""
    return dict(id=row["id"], text=row.get("text") or "", note_id=row["id"], graph=row["graph"], pages=pages,
                sources=row.get("sources") or [], rank=row["rank"], kind="note", provenance="internal",
                source_id=row["id"], source_title=title, skill_ids=[skill_id], citation=title + page_label,
                url=None, licence="institute", status="internal")


def _safe_passage(row):
    if row["status"] == "link":
        url = public_url(row.get("url"))
        if not url:
            return None
        # Future release rows can have additional fields. Keep link-only payloads to the public contract.
        return {**{key: row[key] for key in Passage.model_fields if key in row}, "kind": "resource",
                "url": url, "text": "", "sources": []}
    if row["status"] in {"ship", "ship_nc", "internal"}:
        return {**row, "url": public_url(row.get("url"))}
    return None


def source_passages(skill_id, graphs=GRAPHS, *, limit=6):
    """Resolve the skill first and retain the internal rows when external grounding is enabled."""
    from prototype.api import retrieval_port

    indexed = _release_rows()[0].get(skill_id, ())
    rows = [row for row in indexed if row["provenance"] == "internal" and row["graph"] in graphs]
    query_graphs = [graph for graph in graphs if graph != "common" or not {"cs", "me", "econ"}.intersection(graphs)]
    for graph in query_graphs:
        notes = retrieval_port.skill_notes(graph, skill_id, limit)
        rows.extend(_internal(note, skill_id) for note in notes if note["graph"] in graphs)
    if config.external_grounding_enabled():
        rows.extend(row for row in indexed if row["provenance"] == "external" and row["graph"] in graphs)
        rows.extend(learning_links(skill_id, graphs))
    by_id = {}
    for row in rows:
        if (safe := _safe_passage(row)) is not None:
            by_id.setdefault(row["id"], safe)
    return sorted(by_id.values(), key=lambda r: (r["provenance"] != "internal", -r["rank"], r["id"]))[:limit]


def _item_skills(item_id):
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute(
            """SELECT DISTINCT e.dst FROM kg_edges e
               JOIN kg_questions q ON q.id = e.src AND NOT q.needs_figure
               WHERE e.type = 'tests' AND q.id = %s ORDER BY e.dst""",
            (item_id,),
        )
        return [row["dst"] for row in cur.fetchall()]


def _teaches(item_id, row, *, derived=False):
    internal = row["provenance"] == "internal"
    return dict(item_id=item_id, graph=row["graph"], source_id=row["source_id"], source_kind=row["kind"],
                provenance="internal" if internal else "external_by_skill", role="teach",
                method="derived_from_edge" if derived else "skill_covers",
                confidence=1.0 if derived else max(0.0, min(1.0, row["rank"])),
                skill_ids=row["skill_ids"], title=row["source_title"], citation=row["citation"],
                licence=row["licence"], status=row["status"], review_state="auto",
                passage_id=row["id"], page=next(iter(row["pages"]), None), url=row.get("url"))


def learn_this(item_id, graphs=GRAPHS, *, limit=8):
    """Return teaching links only. The reverse-sourcing review queue is private."""
    from prototype.api import kg_read, retrieval_port

    qid = kg_read.question_id(item_id)
    indexed = _release_rows()[1]
    rows = [row for key in dict.fromkeys((item_id, qid)) for row in indexed.get(key, ())
            if row["graph"] in graphs and row["role"] == "teach" and row["review_state"] in {"auto", "approved"}]
    if not rows:
        skills = _item_skills(qid)
        if skills:
            direct = retrieval_port.linked_item_notes(qid, graphs)
            for note in direct:
                row = _internal(note, skills[0])
                rows.append(_teaches(item_id, {**row, "skill_ids": skills}, derived=True))
            for skill in skills:
                rows.extend(_teaches(item_id, row) for row in source_passages(skill, graphs)
                            if row["provenance"] == "internal")
                rows.extend(_teaches(item_id, row) for row in learning_links(skill, graphs))
    order = {"internal": 0, "external_by_skill": 1, "external_by_search": 2}
    result = {}
    for row in sorted(rows, key=lambda r: (order[r["provenance"]], -r["confidence"], r["source_id"])):
        url = public_url(row.get("url"))
        if row["status"] == "link" and not url:
            continue
        result.setdefault(row["source_id"], {**{key: row[key] for key in TeachingSource.model_fields if key in row},
                                             "item_id": item_id, "url": url})
    return list(result.values())[:limit]


@router.get("/items/{item_id}/teaching-sources", response_model=list[TeachingSource], response_model_exclude_unset=True)
def teaching_sources_route(item_id: str):
    """Teaching references for a bank item, with source provenance, page and licence."""
    return learn_this(item_id)


@router.get("/skills/{skill_id}/passages", response_model=list[Passage], response_model_exclude_unset=True)
def passages_route(skill_id: str):
    """Cited passages for a skill, with external passages gated by P1_EXTERNAL_GROUNDING."""
    return source_passages(skill_id)


def notes_draft(skill_ids, graphs=GRAPHS):
    """Build one reviewable draft out of verbatim, individually cited passages."""
    blocks, missing, seen = [], [], set()
    for skill_id in dict.fromkeys(skill_ids):
        rows = [row for row in source_passages(skill_id, graphs) if row["text"].strip()]
        if not rows:
            missing.append(skill_id)
        for row in rows:
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            content = {key: row[key] for key in ("text", "pages", "citation", "url", "licence", "provenance")}
            content["passage_id"] = row["id"]
            blocks.append(dict(kind="citation", author="verbatim", skill_id=skill_id,
                               source_id=row["source_id"], content=content))
    return {"status": "proposed" if blocks else "no_notes", "blocks": blocks, "missing_skill_ids": missing}


FILE_EXT = re.compile(r"\.(pdf|pptx?|docx?|xlsx?|mp4|mov|ipynb|html?|txt|md|csv|zip)$", re.I)
GENERIC_TITLE = re.compile(
    r"(index|readme|overview|implementation|assignment|notes?|slides?|checklist|introduction|intro|summary|handout|"
    r"worksheet|exercises?|problems?|problem set|untitled|document|file|"
    r"(lecture|class|chapter|unit|week|part|module|lesson|session|section|topic|slides?|handout|notes?|ps|pset|"
    r"problem set|hw|homework|assignment|lab|tutorial|quiz|video|reading)\s*[\w.-]*)", re.I)


def human_title(title: str, topic: str = "") -> str:
    """A resource's title as a person would write it: no file extension, underscores or trailing dots, sentence case
    for bare slugs, and the topic added when the name alone says nothing (Lecture 6 -> Lecture 6, Matrix multiplication)."""
    t = FILE_EXT.sub("", (title or "").strip()).strip()
    if "_" in t or ("-" in t and " " not in t):
        t = re.sub(r"[_-]+", " ", t)
    if " " not in t:
        t = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", t)  # UserOnboarding -> User Onboarding
    t = re.sub(r"\s+", " ", t).strip().rstrip(".").rstrip("…").strip()
    if t and t == t.lower():
        t = t[0].upper() + t[1:]
    words = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", t)}
    topic_words = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", topic or "")}
    if topic and (not t or words <= topic_words):
        return topic
    if topic and (GENERIC_TITLE.fullmatch(t) or len(words) <= 2) and not words & topic_words:
        return f"{t}, {topic}"
    return t or topic


def _mmss(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def outside_steps(skill_id, preferred_modalities=()):
    """Select one teaching resource and one exercise with a recorded solution."""
    resources = _skill_resources().get(skill_id, ())
    video_first = next(iter(preferred_modalities), None) in {"short_video", "video"}
    preference = "video" if video_first else "teach"
    passages = _release_rows()[0].get(skill_id, ())
    steps = []
    for kind, eligible in (
        ("learn", [r for r in resources if r["role"] in {"teach", "video"}]),
        ("practise", [r for r in resources if r["role"] == "practice"
                      and r["doc_type"] in {"pset", "exercise"} and r["solution_url"]]),
    ):
        if not eligible:
            continue
        row = min(eligible, key=lambda r: (r["role"] != preference, -r["rank"], r["id"]))
        matching = (p for p in passages if p["source_id"] in {row["source_id"], row["id"]}
                    and p["graph"] == row["graph"] and p["status"] in {"ship", "ship_nc"})
        passage = max(matching, key=lambda p: (p.get("rank", 0), bool(p.get("pages"))), default={})
        pages = passage.get("pages", [])
        segment = passage.get("segment") or row.get("segment") or row
        start, end = segment.get("start_s"), segment.get("end_s")
        timed = isinstance(start, (int, float)) and isinstance(end, (int, float)) and 0 <= start < end
        minutes = row.get("minutes")
        if timed:
            minutes = max(1, ceil((end - start) / 60))
        elif row.get("duration_s"):
            minutes = max(1, ceil(row["duration_s"] / 60))
        minutes = minutes or (15 if kind == "practise" else 10)
        from prototype.api.explain import topic_name

        title = human_title(row["title"], topic_name(skill_id))
        verb = "Watch" if row["role"] == "video" else "Read"
        action = f"{verb}: {title}, about {minutes} minutes"
        if kind == "practise":
            action = f"Practise: {title}, then check the solution"
        elif timed:
            action = f"Watch: {title}, {_mmss(start)} to {_mmss(end)}"
        elif pages:
            action = f"Read: {title}, pages {min(pages)}–{max(pages)}"
        steps.append(dict(kind=kind, resource_id=row["id"], source_id=row["source_id"], title=title,
                          citation=passage.get("citation") or row["title"], url=row["url"], minutes=minutes,
                          action=action, licence=row.get("licence") or "unknown",
                          page_range=[min(pages), max(pages)] if pages else None, section=passage.get("section"),
                          segment={"start_s": start, "end_s": end} if timed else None,
                          solution_url=row["solution_url"] if kind == "practise" else None,
                          solution_title=row.get("solution_title") if kind == "practise" else None,
                          solution_licence=row.get("solution_licence") if kind == "practise" else None))
    return steps

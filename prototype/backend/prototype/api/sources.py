"""Where a question, note or resource came from: one `Source` shape for every route (plan R2 and R4, Part 6 F).

    Source = {kind: pyq|tutorial|assignment|derived|note|resource, label, course_code, exam, year, number,
              pages: [int], url, licence, graph, recorded: bool, from: [Source], doc_sha}

Anonymity (R2): labels use course_code, exam, year, number, pages and a fixed label for project notes.
`documents.title` and `documents.dev_path` can name the institute. `doc_sha` is for tech-3's reply sources and is hidden
in the UI. A document marked `dev_only` gets a label but no link.

Anything that doesn't resolve is `recorded: false` with the label "Source not recorded": never hidden, never guessed.
A course (L6) is a Source of kind `resource` (no link), so the shape stays R4's.
"""

from __future__ import annotations

from urllib.parse import urlparse

from prototype.api import db

NOT_RECORDED = "Source not recorded"
AI_NOTE = "not checked by a person"
QUESTION_KINDS = ("pyq", "tutorial", "assignment", "derived")


def pages_text(pages: list[int] | None) -> str:
    """[12, 13, 14] -> 'pp. 12–14'; [5] -> 'p. 5'; [3, 9] -> 'pp. 3, 9'."""
    ps = sorted({int(p) for p in (pages or [])})
    if not ps:
        return ""
    runs, start, prev = [], ps[0], ps[0]
    for p in ps[1:]:
        if p != prev + 1:
            runs.append((start, prev))
            start = p
        prev = p
    runs.append((start, prev))
    body = ", ".join(f"{a}" if a == b else f"{a}–{b}" for a, b in runs)
    return ("p. " if len(ps) == 1 else "pp. ") + body


def blank(kind: str, graph: str | None) -> dict:
    return {"kind": kind, "label": NOT_RECORDED, "course_code": None, "exam": None, "year": None, "number": None,
            "pages": [], "url": None, "licence": None, "graph": graph, "recorded": False, "from": [], "doc_sha": None}


def _host(url: str) -> str:
    h = urlparse(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def _question_label(kind: str, exam, year, number, course) -> str:
    head = {"tutorial": "Tutorial", "assignment": "Assignment"}.get(kind)
    if head is None:  # pyq: an exam name, or "Past paper" when the exam is just "Other"
        head = "Past paper" if exam in (None, "Other") else exam
        if year:
            head += f" {year}"
    elif year:
        head += f" {year}"
    parts = [head, course, (f"Q{number}" if number[:1].isdigit() else number) if number else None]
    return " · ".join(p for p in parts if p)


def _note_source(r: dict) -> dict:
    s = blank("note", r["graph"])
    raw_pages = r["pages"] or []
    count = r.get("page_count") or 0
    if all(type(p) is int and p > 0 and (count <= 0 or p <= count) for p in raw_pages):
        s["pages"] = list(raw_pages)
    s["course_code"] = r["course_code"]
    s["doc_sha"] = r["sha256"]
    if r["document_id"] is None:
        return s
    if r["doc_type"] == "project_note" and s["doc_sha"]:
        s["recorded"] = True
        s["label"] = "Project learning note"
        return s
    if not s["pages"] and not r["course_code"]:
        return s
    s["recorded"] = True
    s["label"] = " ".join(x for x in (r["course_code"], "notes") if x) + (" · " + pages_text(s["pages"]) if s["pages"] else "")
    return s


def _resource_source(r: dict) -> dict:
    s = blank("resource", r["graph"])
    s["course_code"] = r["course_code"]
    s["doc_sha"] = r["sha256"]
    s["licence"] = r["licence"]
    if r["url"]:
        s["recorded"] = True
        s["label"] = f"Link · {_host(r['url'])}"
        s["url"] = r["url"] if not r["dev_only"] else None
    elif r["document_id"] is not None and r["course_code"]:
        s["recorded"] = True
        s["label"] = f"{r['course_code']} material"
    return s


def _derived_source(qid: str, graph: str, notes: list[dict]) -> dict:
    s = blank("derived", graph)
    kids = [_note_source(n) for n in notes]
    s["from"] = kids
    got = [k for k in kids if k["recorded"]]
    if not got:
        s["label"] = f"Made by AI, {AI_NOTE}; {NOT_RECORDED.lower()}"
        return s
    s["recorded"] = True
    s["course_code"] = got[0]["course_code"]
    s["pages"] = sorted({p for k in got if k["course_code"] == s["course_code"] for p in k["pages"]})
    where = " · ".join(x for x in (s["course_code"], pages_text(s["pages"])) if x)
    s["label"] = f"Made by AI from notes: {where or got[0]['label']} ({AI_NOTE})"
    s["doc_sha"] = got[0]["doc_sha"]
    return s


def sources_of(ids: list[str]) -> dict[str, dict]:
    """One Source for each id (a question, note or resource node). Ids that aren't in the graph get `recorded: false`."""
    ids = list(dict.fromkeys(i for i in ids if i))
    out: dict[str, dict] = {}
    if not ids:
        return out
    with db.cursor() as cur:
        cur.execute("SELECT id, kind, graph FROM kg_nodes WHERE id = ANY(%s)", (ids,))
        nodes = {r["id"]: r for r in cur.fetchall()}
        qids = [i for i in ids if nodes.get(i, {}).get("kind") in ("question", "stem")]
        nids = [i for i in ids if nodes.get(i, {}).get("kind") == "note"]
        rids = [i for i in ids if nodes.get(i, {}).get("kind") == "resource"]

        qrows: dict[str, dict] = {}
        derived: dict[str, list[str]] = {}
        if qids:
            cur.execute(
                """SELECT q.id, q.source, q.stem_id,
                          coalesce(s.exam, ss.exam) AS exam, coalesce(s.year, d.exam_year, ss.year, sd.exam_year) AS year,
                          coalesce(s.number, ss.number) AS number,
                          coalesce(d.course_code, sd.course_code) AS course_code,
                          coalesce(d.sha256, sd.sha256) AS sha256,
                          coalesce(s.document_id, ss.document_id) AS document_id
                   FROM kg_questions q
                   LEFT JOIN kg_question_sources s ON s.question_id = q.id
                   LEFT JOIN documents d ON d.id = s.document_id
                   LEFT JOIN kg_question_sources ss ON ss.question_id = q.stem_id AND s.question_id IS NULL
                   LEFT JOIN documents sd ON sd.id = ss.document_id
                   WHERE q.id = ANY(%s)""",
                (qids,),
            )
            qrows = {r["id"]: r for r in cur.fetchall()}
            cur.execute("SELECT src, dst FROM kg_edges WHERE type = 'derived_from' AND src = ANY(%s)", (qids,))
            for r in cur.fetchall():
                derived.setdefault(r["src"], []).append(r["dst"])
        note_ids = sorted(set(nids) | {n for v in derived.values() for n in v})
        notes: dict[str, dict] = {}
        if note_ids:
            cur.execute(
                """SELECT n.id, n.pages, n.document_id, d.course_code, d.sha256, d.doc_type, d.page_count, nn.graph
                   FROM kg_notes n LEFT JOIN documents d ON d.id = n.document_id
                   JOIN kg_nodes nn ON nn.id = n.id AND nn.kind = 'note'
                   WHERE n.id = ANY(%s)""",
                (note_ids,),
            )
            notes = {r["id"]: r for r in cur.fetchall()}
        resources: dict[str, dict] = {}
        if rids:
            cur.execute(
                """SELECT r.id, r.url, r.licence, r.document_id, d.course_code, d.sha256, coalesce(d.dev_only, false) AS dev_only,
                          rn.graph
                   FROM kg_resources r LEFT JOIN documents d ON d.id = r.document_id
                   JOIN kg_nodes rn ON rn.id = r.id AND rn.kind = 'resource'
                   WHERE r.id = ANY(%s)""",
                (rids,),
            )
            resources = {r["id"]: r for r in cur.fetchall()}

    for i in ids:
        node = nodes.get(i)
        g = node["graph"] if node else None
        if node is None:
            out[i] = blank("resource", None)
        elif i in qrows:
            r = qrows[i]
            kind = r["source"] if r["source"] in QUESTION_KINDS else "pyq"
            if i in derived or kind == "derived":
                out[i] = _derived_source(i, g, [notes[n] for n in derived.get(i, []) if n in notes])
                continue
            s = blank(kind, g)
            if r["document_id"] is not None:
                s.update(recorded=True, course_code=r["course_code"], exam=r["exam"], year=r["year"],
                         number=r["number"], doc_sha=r["sha256"],
                         label=_question_label(kind, r["exam"], r["year"], r["number"], r["course_code"]))
            out[i] = s
        elif i in notes:
            out[i] = _note_source(notes[i])
        elif i in resources:
            out[i] = _resource_source(resources[i])
        else:
            out[i] = blank("note" if node["kind"] == "note" else "resource", g)
    return out


def source_of(item_id: str) -> dict:
    return sources_of([item_id])[item_id]


def course_source(course: dict, graph: str | None = None) -> dict:
    """L6: the course row itself is the source of a course fact."""
    s = blank("resource", graph or course.get("graph"))
    code = course.get("course_code") or course.get("id")
    s.update(recorded=True, course_code=code, label=f"Course catalogue · {code}")
    return s


def flatten(srcs: list[dict]) -> list[dict]:
    """The same source once: a route that carries many items lists each distinct label a single time."""
    seen, out = set(), []
    for s in srcs:
        k = (s["kind"], s["label"], s["url"])
        if k not in seen:
            seen.add(k)
            out.append(s)
    return out

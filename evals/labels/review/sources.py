"""T208 review queues for the review page: read pinned branch files with `git show`, never write them.

Each loader returns items {key, type, view}. A view is a generic record:
{"kind": "record", "title": str, "badges": [str], "fields": [[label, value]], "links": [[text, url]]}.
Values may be strings or JSON-able objects (shown pretty-printed). One careful reviewer per item;
verdicts go to the rater's own file like every other set.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

MOJIBAKE = re.compile(r"[ÃÂÎÏâÅ][\x80-\xbfŒœŠšŸŽžƒˆ˜–-™]")


def fix_text(value):
    """Undo UTF-8 read as cp1252 (Ï€ -> π, â€™ -> ’) where the round trip is clean."""
    if isinstance(value, str):
        if MOJIBAKE.search(value):
            try:
                return value.encode("cp1252").decode("utf-8")
            except UnicodeError:
                try:
                    return value.encode("latin-1").decode("utf-8")
                except UnicodeError:
                    return value
        return value
    if isinstance(value, list):
        return [fix_text(v) for v in value]
    if isinstance(value, dict):
        return {k: fix_text(v) for k, v in value.items()}
    return value


def resolve(repo: Path, ref: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", f"{ref}^{{commit}}"],
                         capture_output=True, text=True, check=False)
    if out.returncode:
        raise ValueError(f"branch {ref} is not available locally: run git fetch origin")
    return out.stdout.strip()


def show(repo: Path, sha: str, path: str) -> str:
    out = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{path}"], capture_output=True, check=False)
    if out.returncode:
        raise ValueError(f"{path} is missing on the pinned branch")
    return out.stdout.decode("utf-8")


def ls(repo: Path, sha: str, folder: str) -> list[str]:
    out = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", sha, folder],
                         capture_output=True, text=True, check=False)
    return out.stdout.split()


def jsonl(text: str) -> list[dict]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def as_list(data) -> list:
    if isinstance(data, list):
        return data
    for value in data.values():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            return value
    return [data]


def record(title, fields, badges=(), links=(), image=None):
    return {"kind": "record", "title": title, "badges": [b for b in badges if b], "image": image,
            "fields": [[k, fix_text(v)] for k, v in fields if v not in (None, "", [], {})],
            "links": [[t, u] for t, u in links if u]}


# ---------- 1. T194 dated rows ----------

def dated_rows(repo: Path, entry: dict) -> list[dict]:
    sha = resolve(repo, entry["ref"])
    items = []
    for path in sorted(p for p in ls(repo, sha, "seed/dated") if p.endswith(".jsonl")):
        for row in jsonl(show(repo, sha, path)):
            if row.get("demo"):
                continue
            window = " to ".join(v for v in (row.get("valid_from"), row.get("valid_to")) if v) or "no date"
            items.append({"key": row["id"], "type": row.get("kind", "dated"), "view": record(
                row.get("title") or row["id"],
                [("Dates", window), ("Status", row.get("status")), ("Date kind", row.get("date_kind")),
                 ("Published by", row.get("published_by")), ("Eligibility", row.get("eligibility")),
                 ("Last checked", row.get("last_checked")), ("Goals", ", ".join(row.get("goal_ids") or []))],
                badges=[row.get("kind"), row["id"]],
                links=[("Official page", row.get("source_url")), ("Eligibility page", row.get("eligibility_url"))])})
    return items


# ---------- 2. T195 studio assets ----------

def studio_assets(repo: Path, entry: dict) -> list[dict]:
    sha = resolve(repo, entry["ref"])
    items = []
    for path in entry["paths"]:
        files = sorted(p for p in ls(repo, sha, path) if p.endswith(".json") and "schema" not in p) \
            if not path.endswith(".json") else [path]
        for file in files:
            for n, row in enumerate(as_list(json.loads(show(repo, sha, file)))):
                if not isinstance(row, dict):
                    continue
                key = f"{file}#{row.get('id', n)}"
                title = row.get("title") or row.get("task") or row.get("question") or str(row.get("id", n))
                fields = [(k.replace("_", " ").capitalize(), v) for k, v in row.items() if k not in ("id", "title")]
                items.append({"key": key, "type": entry.get("asset", "asset"),
                              "view": record(str(title)[:160], fields, badges=[file.split("/")[-2], str(row.get("id", n))])})
    return items


# ---------- 3. T123 key changes ----------

def _questions(repo: Path, sha: str) -> dict[str, dict]:
    rows = {}
    for graph in ("common", "cs", "design", "econ", "founder", "me"):
        try:
            for row in json.loads(show(repo, sha, f"seed_data/kg/{graph}/kg_questions.json")):
                rows[row["id"]] = row
        except ValueError:
            continue
    return rows


def _answers(repo: Path, sha: str) -> dict[str, dict]:
    rows = {}
    for graph in ("common", "cs", "design", "econ", "founder", "me"):
        try:
            for row in json.loads(show(repo, sha, f"seed_data/kg/{graph}/kg_answers.json")):
                rows[row["question_id"]] = row
        except ValueError:
            continue
    return rows


def _question_fields(questions, qid):
    q = questions.get(qid, {})
    stem = questions.get(q.get("stem_id") or "", {}).get("question_text")
    return [("Shared stem", stem), ("Question", q.get("question_text") or "(question text not found on this branch)"),
            ("Format", q.get("format"))]


def key_repairs(repo: Path, entry: dict) -> list[dict]:
    sha = resolve(repo, entry["ref"])
    questions = _questions(repo, sha)
    items = []
    for row in jsonl(show(repo, sha, entry["path"])):
        if row.get("method") not in entry["methods"]:
            continue
        before, after = row.get("before") or {}, row.get("after") or {}
        items.append({"key": f"{row['id']}|{row['method']}", "type": row["method"], "view": record(
            row["id"], _question_fields(questions, row["id"]) + [
                ("Options", after.get("options") or before.get("options")),
                ("Key now", before.get("answer")), ("Proposed key", after.get("answer")),
                ("Why", (row.get("evidence") or {}).get("reason") or row.get("check"))],
            badges=[row["method"].replace("_", " "), row.get("check")])})
    return items


# ---------- 7. T230 answer keys held for people ----------

REASON_TEXT = {
    "existing_key_conflict": "The agents' answer disagrees with the key we already store. Our old key may be wrong.",
    "new_t215_candidate": "A new question from the OCR'd PDFs (T215). Nobody has keyed it yet.",
    "low_confidence": "The agents found an answer but weren't sure of it.",
    "needs_human_judgment": "The answer depends on a judgement call.",
    "unparseable_answer": "No usable key format, mostly a multiple-choice question stored without its options.",
    "answer_in_text": "The answer seems to sit inside the question text itself.",
    "g1_shape": "The question fails the G1 shape check (missing parts or context).",
    "needs_data": "Solving it needs data the question doesn't include.",
    "needs_figure": "Solving it needs a figure the bank doesn't have.",
}
REASON_ORDER = ["existing_key_conflict", "low_confidence", "needs_human_judgment", "unparseable_answer", "answer_in_text",
                "g1_shape", "needs_data", "needs_figure"]


def answer_keys(repo: Path, entry: dict) -> list[dict]:
    sha = resolve(repo, entry["ref"])
    questions, answers = _questions(repo, sha), _answers(repo, sha)
    proposals = {}
    for path in entry["candidates"]:
        for row in jsonl(show(repo, sha, path)):
            proposals[row["item_id"]] = row
    queue = []
    for path in entry["queues"]:
        for row in jsonl(show(repo, sha, path)):
            if row.get("review_state", "pending") == "pending":
                queue.append({**row, "queue": path.split("/")[-1]})
    for row in jsonl(show(repo, sha, entry["new_candidates"])):
        if row.get("status") == "review":
            questions.setdefault(row["item_id"], row.get("question") or {})
            proposals[row["item_id"]] = row
            queue.append({"item_id": row["item_id"], "graph": row.get("graph"), "reason": "new_t215_candidate",
                          "source": row.get("origin"), "queue": "t230_t215_new_candidates.jsonl"})
    if entry.get("reasons"):
        queue = [r for r in queue if r["reason"] in entry["reasons"]]
    rank = {r: n for n, r in enumerate(["existing_key_conflict", "new_t215_candidate"] + REASON_ORDER[1:])}
    queue.sort(key=lambda r: (rank.get(r["reason"], 99), r["item_id"]))
    items = []
    for row in queue:
        qid = row["item_id"]
        proposal, current = proposals.get(qid, {}), answers.get(qid, {})
        receipt = proposal.get("receipt") or {}
        items.append({"key": f"{row['queue']}|{qid}", "type": row["reason"], "view": record(
            qid, [("Why it's held", REASON_TEXT.get(row["reason"], row["reason"]))] + _question_fields(questions, qid) + [
                ("Options", current.get("options") or proposal.get("options")),
                ("Key now", current.get("answer") or "(no key stored)"),
                ("Proposed key", proposal.get("answer") or (
                    "(the agents' different answer wasn't saved to the repo; judge the old key yourself)"
                    if row["reason"] == "existing_key_conflict" else "(none: the agents couldn't settle one)")),
                ("Proposed solution", proposal.get("solution")),
                ("Agent confidence", receipt.get("confidence"))],
            badges=[row["reason"].replace("_", " "), row.get("graph"), row.get("source")])})
    return items


# ---------- blocked queues ----------

def blocked(repo: Path, entry: dict) -> list[dict]:
    return [{"key": "blocked", "type": "blocked", "view": record(
        entry["blocked_title"], [(k, v) for k, v in entry["blocked_fields"]], badges=["blocked"])}]


# ---------- 8. figure matches (crops) ----------

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def figures(repo: Path, entry: dict) -> list[dict]:
    """Blocked until the product lead pushes the verdicts and crops (T231); then one card per crop."""
    if not entry.get("ref"):
        return blocked(repo, entry)
    sha = resolve(repo, entry["ref"])
    questions = _questions(repo, sha)
    items = []
    for row in jsonl(show(repo, sha, entry["verdicts"])):
        qid = row.get("item_id") or row.get("question_id") or row.get("id")
        crop = next((row[k] for k in ("crop", "crop_path", "image", "path", "file") if row.get(k)), None)
        if crop and not crop.startswith(entry["images_dir"]):
            crop = f"{entry['images_dir'].rstrip('/')}/{crop.split('/')[-1]}"
        skip = {"item_id", "question_id", "id", "crop", "crop_path", "image", "path", "file", "question_text",
                "verdict", "reviewed_by", "reviewed_on", "shared_with_other_question", "institute_text_on_same_page", "page"}
        extra = [(k.replace("_", " ").capitalize(), v) for k, v in row.items() if k not in skip]
        flags = []
        if row.get("institute_text_on_same_page"):
            flags.append("Institute name is elsewhere on this page: check the crop's edges for a name or logo.")
        if row.get("shared_with_other_question"):
            flags.append("Another question matched the same crop: check it fits this one.")
        fields = [("Check closely", " ".join(flags))] if flags else []
        fields += ([("Question", row["question_text"])] if row.get("question_text") else _question_fields(questions, qid)) + extra
        items.append({"key": f"{qid}|{crop}", "type": "figure", "view": record(
            str(qid), fields, badges=["figure match", row.get("graph"), row.get("exam"), row.get("year")],
            image=f"/img?set={entry['id']}&path={crop}" if crop else None)})
    return items


def image_bytes(repo: Path, entry: dict, path: str) -> tuple[bytes, str]:
    """Only image files under the set's own images folder, read from the pinned branch."""
    suffix = Path(path).suffix.lower()
    if (entry.get("kind") != "figures" or not entry.get("ref") or ".." in path
            or not path.startswith(entry["images_dir"]) or suffix not in IMAGE_TYPES):
        raise ValueError("image not allowed")
    sha = resolve(repo, entry["ref"])
    out = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{path}"], capture_output=True, check=False)
    if out.returncode:
        raise ValueError("image missing on the branch")
    return out.stdout, IMAGE_TYPES[suffix]



# ---------- 9-11. T314 / T315 / T316 (tech-pm and product lead) ----------

def _csv(repo: Path, path: str) -> list[dict]:
    import csv
    return list(csv.DictReader((repo / path).read_text(encoding="utf-8").splitlines()))


def audit_sheet(repo: Path, entry: dict) -> list[dict]:
    """T314: the 150-item audit sheet, in file order. The rater's own verdict only; the other column stays hidden."""
    items = []
    for r in _csv(repo, entry["sheet"]):
        items.append({"key": r["item_id"], "type": r["kind"], "view": record(
            r["item_id"],
            [("Prerequisite" if r["dst_id"] else "Item", f"{r['src_name']}  ({r['src_id']})"),
             ("Leads to / tests", f"{r['dst_name']}  ({r['dst_id']})" if r["dst_id"] else None),
             ("Weight", r.get("weight")), ("Context", r.get("context")), ("Stratum", r["stratum"])],
            badges=[r["kind"], r["graph"]])})
    return items


def confirm_edges(repo: Path, entry: dict) -> list[dict]:
    """T315: the 200 sampled prerequisite links with the model-assisted first-pass verdict."""
    from evals.labels.review.server import _names, edge_key
    rows = _csv(repo, entry["sheet"])
    names = _names(repo, rows[0]["release_sha"]) if rows else {}
    name = lambda i: (names.get(i) or {}).get("name") or i
    return [{"key": edge_key(r), "type": "edge", "view": record(
        f"{name(r['from_skill'])}  needs  {name(r['to_skill'])}",
        [("First-pass verdict", {"y": "sensible", "n": "NOT sensible"}.get(r["label"], r["label"] or "none")),
         ("Link", f"{r['from_skill']} requires {r['to_skill']}")],
        badges=[r["programme"], "model-checked"])} for r in rows]


def confirm_tags(repo: Path, entry: dict) -> list[dict]:
    """T315: the 20 sampled skill tags with the first-pass verdict."""
    return [{"key": r["question_id"], "type": "tag", "view": record(
        r["question_id"], [("Question", r["question"]), ("Tags (weight)", r["skills"]),
                           ("First-pass verdict", r["verdict"] or "none yet"), ("Note", r["note"])],
        badges=[r["graph"], "model-checked"])} for r in _csv(repo, entry["sheet"])]


# ---------- T236 / T126 graph proposals (summaries, prerequisite links, goal weights) ----------

def t126_items(repo: Path, entry: dict) -> list[dict]:
    import csv, io
    sha = resolve(repo, entry["ref"])
    base = "kg/review/t126/"
    which = entry["part"]
    items = []
    if which == "weights":
        page = show(repo, sha, base + "index.html")
        data = re.search(r'<script[^>]*id="weight-data"[^>]*>(.*?)</script>', page, re.S)
        for row in json.loads(data.group(1)):
            items.append({"key": f"weight:{row['goal']}:{row['skill']}", "type": "weight", "view": record(
                f"{row['skill']} for goal {row['goal']}: weight {row['weight']}",
                [("Skill", row["skill"]), ("Goal", row["goal"]), ("Proposed weight (0 to 1)", row["weight"]),
                 ("Question", "How much does this skill matter for the goal? If the number is wrong, press 2 and write the right one in the note.")],
                badges=["goal weight", row["graph"]])})
        return items
    rows = csv.DictReader(io.StringIO(show(repo, sha, base + "source-30-30.csv").lstrip("﻿")))
    for row in rows:
        if row["kind"] != which:
            continue
        if which == "summary":
            view = record(row["name"], [("Proposed summary", row["proposed"]), ("Context", row["context"]), ("Skill id", row["id"])],
                          badges=["summary", row["graph"]])
        else:
            view = record(f"{row['name']} needs {row['required_skill_id']} first",
                          [("Topic", row["name"]), ("Must be learned first", row["required_skill_id"]),
                           ("Proposed link", row["proposed"]), ("Context", row["context"]),
                           ("Question", "Must a student learn the first before this topic? Reject if it is an application, backwards, or only related.")],
                          badges=["prerequisite", row["graph"]])
        items.append({"key": f"{which}:{row['graph']}:{row['id']}", "type": which, "view": view})
    return items


def edge_sheet_items(repo: Path, entry: dict) -> list[dict]:
    import csv, io
    sha = resolve(repo, entry["ref"])
    rows = csv.DictReader(io.StringIO(show(repo, sha, entry["path"]).lstrip("﻿")))
    items = []
    for r in rows:
        view = record(f"To learn \"{r['source_name']}\", do you need \"{r['required_name']}\" first?",
                      [("Topic to learn", r["source_name"]), ("About it", r["source_summary"]),
                       ("Needed first?", r["required_name"]), ("About it", r["required_summary"])],
                      badges=[r["programme"], "prerequisite link"])
        items.append({"key": f"{r['programme']}|{r['edge_id']}", "type": "edge", "view": view})
    return items


def t303_items(repo, entry):
    from evals.labels.review.t303 import t303_items as load
    return load(repo, entry)


LOADERS = {"audit": audit_sheet, "confirm_edges": confirm_edges, "confirm_tags": confirm_tags, "t303": t303_items, "edge_sheet": edge_sheet_items, "t126": t126_items, "figures": figures, "dated": dated_rows, "studio": studio_assets, "repairs": key_repairs, "answer_keys": answer_keys,
           "blocked": blocked}

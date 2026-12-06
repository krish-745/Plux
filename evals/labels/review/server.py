"""Local review page for T196 human labels.

Each person runs their own copy: `python -m evals.labels.review --rater tech-pm`.
It binds to 127.0.0.1, makes no outbound calls and shows a rater only their own
labels. Labels go to one file per rater (`evals/labels/ratings/<set>/<handle>.jsonl`,
held-out sets to the sealed folder), so two raters never see or overwrite each
other. `merge` later fills the official sheets and ratings files for scoring.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import secrets
import subprocess
import threading
import sys
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from evals.labels.review.sources import LOADERS, image_bytes
from evals.labels.schema import CORE, ROLES, VERSION, read_jsonl, text_policy, validate_rating

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CONFIG = HERE / "sets.json"
STORE = REPO / "evals" / "labels" / "ratings"
PROGRAMMES = {"CSE": "cs/cse", "AI & DS": "cs/aids", "Mechanical": "me/me", "Economics": "econ/econ"}
MAX_NOTE = 2000


def load_config(path: Path = CONFIG) -> dict:
    config = json.loads(path.read_text(encoding="utf-8"))
    JOINT[:] = config.get("joint", [])
    roster = config["roster"]
    if len(roster) != 2 or len(set(roster)) != 2 or not set(roster) <= ROLES:
        raise ValueError("roster must name two different team roles")
    ids = [entry["id"] for entry in config["sets"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate set id")
    return config


# ---------- one rater's labels ----------

def store_path(entry: dict, rater: str, repo: Path = REPO) -> Path:
    folder = (repo / entry["store"] if entry.get("store") else repo / STORE.relative_to(REPO)) / entry["id"]
    return folder / f"{rater}.jsonl"


def read_store(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {row["key"]: row for row in read_jsonl(path)}


WRITE_LOCK = threading.RLock()


def write_store(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    body = "".join(json.dumps(rows[key], ensure_ascii=False, sort_keys=True) + "\n" for key in sorted(rows))
    temp.write_text(body, encoding="utf-8", newline="\n")
    os.replace(temp, path)


# ---------- items ----------

def _git_json(repo: Path, sha: str, path: str):
    out = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{path}"], capture_output=True, check=False)
    return json.loads(out.stdout) if out.returncode == 0 else None


def _read_sheet(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _names(repo: Path, sha: str) -> dict[str, dict]:
    """Skill id -> name and course, from every programme graph at the pinned release."""
    names: dict[str, dict] = {}
    listing = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", sha, "kg"],
                             capture_output=True, text=True, check=False).stdout.split()
    for path in (p for p in listing if p.endswith("/out/graph.json")):
        graph = _git_json(repo, sha, path) or {}
        for node in graph.get("nodes", []):
            names.setdefault(node["id"], {"name": node.get("name") or node["id"], "course": node.get("course_id")})
    return names


def _questions(repo: Path, sha: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for graph in ("common", "cs", "design", "econ", "founder", "me"):
        for row in _git_json(repo, sha, f"seed_data/kg/{graph}/kg_questions.json") or []:
            rows[row["id"]] = row
    return rows


def risk_flags(content: dict) -> list[str]:
    """Cheap signs a multiple-choice draft may be wrong. They order the review; they never decide it."""
    flags = []
    options = [o.strip() for o in content.get("options") or []]
    prompt = (content.get("prompt") or "").strip()
    if options:
        lengths = sorted(len(o) for o in options)
        if lengths[-1] > 1.8 * max(lengths[len(lengths) // 2], 1):
            flags.append("one option is much longer than the rest")
        words = [set(o.lower().split()) for o in options]
        for a in range(len(words)):
            for b in range(a + 1, len(words)):
                small = min(len(words[a]), len(words[b])) or 1
                if len(words[a] & words[b]) / small >= 0.8:
                    flags.append("two options say nearly the same thing")
                    break
            else:
                continue
            break
        if any(re.search(r"\b(all|none|both) of (the )?(above|these)\b", o, re.I) for o in options):
            flags.append("uses all/none of the above")
    if re.search(r"\b(not|except|incorrect|false)\b", prompt, re.I):
        flags.append("asks for the wrong or NOT option")
    if len(prompt) < 40:
        flags.append("very short question")
    return flags


def edge_key(row: dict) -> str:
    return f"{row['programme']}|{row['from_skill']}|{row['to_skill']}"


def load_items(entry: dict, repo: Path = REPO) -> list[dict]:
    """Items as {key, view}. Views hold only what a rater needs; nothing hidden leaks out."""
    kind = entry["kind"]
    if kind in LOADERS:
        return LOADERS[kind](repo, entry)
    if kind == "pack":
        path = repo / entry["items"]
        if not path.exists():
            return []
        rows = [r for r in read_jsonl(path) if r["split"] == entry.get("split", "tune")
                and r["set_id"] == entry.get("set_id", r["set_id"]) and r["type"] == entry.get("type", r["type"])]
        items = [{"key": r["item_id"], "type": r["type"], "view": {"kind": "pack", "type": r["type"],
                  "content": r["blinded_content"]}, "record": {k: r[k] for k in CORE}} for r in rows]
        if entry.get("order") == "risk":
            for item in items:
                item["view"]["flags"] = risk_flags(item["view"]["content"])
            items.sort(key=lambda i: (-len(i["view"]["flags"]), i["key"]))
        return items
    rows = _read_sheet(repo / entry["sheet"])
    sha = rows[0]["release_sha"] if rows else ""
    names = _names(repo, sha) if rows else {}

    def skill(skill_id: str) -> dict:
        return {"id": skill_id, **names.get(skill_id, {"name": skill_id, "course": None})}

    if kind == "edge":
        return [{"key": edge_key(r), "type": "edge", "view": {"kind": "edge", "programme": r["programme"],
                 "from": skill(r["from_skill"]), "to": skill(r["to_skill"])}} for r in rows]
    questions = _questions(repo, sha) if rows else {}
    items = []
    for r in rows:
        q = questions.get(r["question_id"], {})
        stem = questions.get(q.get("stem_id") or "", {}).get("question_text")
        tags = []
        for part in filter(None, (p.strip() for p in r["tags"].split("/"))):
            skill_id, _, weight = part.partition(" (")
            tags.append({**skill(skill_id.strip()), "weight": weight.rstrip(")")})
        items.append({"key": r["question_id"], "type": "tag", "view": {
            "kind": "tag", "programme": r["programme"], "stratum": r["stratum"], "stem": stem,
            "question": q.get("question_text") or "(question text not found in this release)", "tags": tags}})
    return items


# ---------- saving ----------

JOINT: list[str] = []  # set from sets.json "joint": both people decided every answer together


def save_label(entry: dict, rater: str, item: dict, label: str, note: str, repo: Path = REPO, fix: str = "") -> dict:
    """Validate and store one decision. An empty label clears it (undo)."""
    if label and label not in {c["value"] for c in entry["choices"]}:
        raise ValueError("label is not one of this set's choices")
    note = note.strip()
    if len(note) > MAX_NOTE:
        raise ValueError("note is too long")
    text_policy(note)
    fix = fix.strip()
    if len(fix) > MAX_NOTE:
        raise ValueError("corrected answer is too long")
    if fix and not entry.get("correction"):
        raise ValueError("this set takes no corrected answer")
    text_policy(fix)
    with WRITE_LOCK:
        return _save(entry, rater, item, label, note, fix, repo)


def _save(entry, rater, item, label, note, fix, repo):
    path = store_path(entry, rater, repo)
    rows = read_store(path)
    if not label:
        rows.pop(item["key"], None)
    else:
        row = {"key": item["key"], "label": label, "note": note}
        if fix and label == "2":
            row["corrected_key"] = fix
        if JOINT:
            row["joint"] = list(JOINT)
        if entry["kind"] == "pack":
            rating = {**item["record"], "item_id": item["key"], "rater_handle": rater, "label": label,
                      "label_detail": {"source": "review-page", **({"joint_review": list(JOINT)} if JOINT else {})},
                      "rationale": note}
            validate_rating(rating)
            row["rating"] = rating
        rows[item["key"]] = row
    write_store(path, rows)
    return {"done": len(rows)}


# ---------- merge for scoring ----------

def merge(config: dict, repo: Path = REPO) -> list[str]:
    """Fill the official sheets and ratings files from every rater's own file."""
    first, second = config["roster"]
    report = []
    by_output: dict[Path, list[dict]] = {}
    for entry in config["sets"]:
        stores = {rater: read_store(store_path(entry, rater, repo)) for rater in config["roster"]}
        counts = ", ".join(f"{rater} {len(rows)}" for rater, rows in stores.items())
        if entry["kind"] == "audit":
            sheet = repo / entry["sheet"]
            rows = _read_sheet(sheet)
            for row in rows:
                a, b = stores[first].get(row["item_id"], {}), stores[second].get(row["item_id"], {})
                row["label"], row["labeller"] = a.get("label", ""), first if a else ""
                row["label_b"], row["labeller_b"] = b.get("label", ""), second if b else ""
                row["note"] = " | ".join(f"{who}: {r['note']}" for who, r in ((first, a), (second, b)) if r.get("note"))
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            sheet.write_text(buffer.getvalue(), encoding="utf-8", newline="")
            report.append(f"{entry['id']}: {counts} -> {entry['sheet']}; then run kg/audit/report.py")
            continue
        if entry["kind"] in LOADERS:
            report.append(f"{entry['id']}: {counts} (one reviewer; verdicts stay in the rater files)")
            continue
        if entry["kind"] == "pack":
            out = repo / entry["ratings_out"]
            by_output.setdefault(out, [])
            by_output[out] += [row["rating"] for rows in stores.values() for row in rows.values()]
            _assign_roster(repo / entry["batches"], entry, config["roster"])
            report.append(f"{entry['id']}: {counts} -> {entry['ratings_out']}")
            continue
        sheet = repo / entry["sheet"]
        rows = _read_sheet(sheet)
        fields = list(rows[0].keys()) if rows else []
        key = edge_key if entry["kind"] == "edge" else (lambda r: r["question_id"])
        for row in rows:
            a, b = stores[first].get(key(row), {}), stores[second].get(key(row), {})
            row["label"], row["label_b"] = a.get("label", ""), b.get("label", "")
            row["note"] = " | ".join(f"{'joint' if r.get('joint') else who}: {r['note']}"
                                     for who, r in ((first, a), (second, b)) if r.get("note"))
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        sheet.write_text(buffer.getvalue(), encoding="utf-8", newline="")
        report.append(f"{entry['id']}: {counts} -> {entry['sheet']} (label={first}, label_b={second})")
    for out, ratings in by_output.items():
        if out.parent.exists():
            body = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                           for r in sorted(ratings, key=lambda r: (r["item_id"], r["rater_handle"])))
            out.write_text(body, encoding="utf-8", newline="\n")
    return report


def _assign_roster(path: Path, entry: dict, roster: list[str]) -> None:
    """Packs built without a roster get the two raters; an existing roster is left alone."""
    if not path.exists():
        return
    rows = read_jsonl(path)
    changed = False
    for row in rows:
        if (row["set_id"] == entry.get("set_id", row["set_id"]) and row["type"] == entry.get("type", row["type"])
                and not row["rater_handles"]):
            row["rater_handles"] = list(roster)
            changed = True
    if changed:
        path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows),
                        encoding="utf-8", newline="\n")


# ---------- web ----------

class App:
    def __init__(self, config: dict, rater: str, repo: Path = REPO):
        if rater not in config["roster"]:
            raise ValueError(f"--rater must be one of {config['roster']}")
        self.config, self.rater, self.repo = config, rater, repo
        self.token = secrets.token_urlsafe(24)
        self.items: dict[str, list[dict]] = {}

    def entry(self, set_id: str) -> dict:
        for entry in self.config["sets"]:
            if entry["id"] == set_id:
                return entry
        raise KeyError(set_id)

    def items_for(self, set_id: str) -> list[dict]:
        if set_id not in self.items:
            self.items[set_id] = load_items(self.entry(set_id), self.repo)
        return self.items[set_id]

    def session(self) -> dict:
        sets = []
        for entry in self.config["sets"]:
            mine = read_store(store_path(entry, self.rater, self.repo))
            ready = entry["kind"] != "pack" or (self.repo / entry["items"]).exists()
            sets.append({k: entry.get(k) for k in ("id", "title", "task", "question", "choices", "hints", "build",
                                                    "note_placeholder", "group", "correction", "grid")}
                        | {"ready": ready, "done": len(mine), "sealed": entry.get("split") == "held-out",
                           "blocked": entry["kind"] == "blocked" or (entry["kind"] == "figures" and not entry.get("ref"))})
        return {"rater": self.rater, "sets": sets}

    def listing(self, set_id: str) -> dict:
        mine = read_store(store_path(self.entry(set_id), self.rater, self.repo))
        return {"items": [{"key": i["key"], "type": i["type"], "view": i["view"],
                           "label": mine.get(i["key"], {}).get("label", ""),
                           "note": mine.get(i["key"], {}).get("note", ""),
                           "fix": mine.get(i["key"], {}).get("corrected_key", "")} for i in self.items_for(set_id)]}

    def rate(self, body: dict) -> dict:
        entry = self.entry(body["set"])
        item = next((i for i in self.items_for(body["set"]) if i["key"] == body["key"]), None)
        if item is None:
            raise ValueError("unknown item")
        return save_label(entry, self.rater, item, str(body.get("label") or ""), str(body.get("note") or ""), self.repo,
                          str(body.get("fix") or ""))


def handler(app: App):
    page = (HERE / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", app.token)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep item text out of the terminal
            pass

        def _send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; connect-src 'self'; img-src 'self'")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, data: dict) -> None:
            self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json")

        def _authorised(self) -> bool:
            return secrets.compare_digest(self.headers.get("X-Review-Token", ""), app.token)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self._send(200, page.encode(), "text/html; charset=utf-8")
            query = parse_qs(url.query)
            if url.path == "/img":
                if not secrets.compare_digest(query.get("t", [""])[0], app.token):
                    return self._json(HTTPStatus.FORBIDDEN, {"error": "bad token"})
                try:
                    body, kind = image_bytes(app.repo, app.entry(query["set"][0]), query["path"][0])
                    return self._send(200, body, kind)
                except (KeyError, ValueError, OSError) as exc:
                    return self._json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
            if not self._authorised():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "bad token"})
            try:
                if url.path == "/api/session":
                    return self._json(200, app.session())
                if url.path == "/api/items":
                    return self._json(200, app.listing(parse_qs(url.query)["set"][0]))
            except (KeyError, ValueError, OSError) as exc:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self):
            if urlparse(self.path).path != "/api/rate" or not self._authorised():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "refused"})
            try:
                length = min(int(self.headers.get("Content-Length", 0)), 16_384)
                return self._json(200, app.rate(json.loads(self.rfile.read(length))))
            except (KeyError, ValueError, OSError, TypeError) as exc:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    return Handler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("merge", help="fill the official sheets and ratings files from every rater's file")
    parser.add_argument("--rater", choices=sorted(ROLES))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    config = load_config()
    if args.command == "merge":
        print("\n".join(merge(config)))
        print("\nScore: python -m evals.labels.agreement --input <ratings_out> --batches <batches>\n"
              "T123:  LLM_FAKE=1 python -m evals.data_quality --release origin/wbs/4.5-bank-v55 --out-dir evals/t123/v55\n"
              "T190:  python -m evals.t190.ship (after both raters finish)")
        return 0
    if not args.rater:
        parser.error("--rater is required, e.g. --rater tech-pm")
    app = App(config, args.rater)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler(app))
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Review page for {args.rater}: {url}  (Ctrl+C to stop; labels save as you click)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

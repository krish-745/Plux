"""Check retrieval gold rows in code, so rows drafted by a model (or a person) are safe to score against.

    PYTHONPATH=. python -m evals.retrieval_port.check_gold evals/retrieval_port/gold_v2.jsonl [more files]
    PYTHONPATH=. python -m evals.retrieval_port.check_gold --off evals/retrieval_port/offtopic_v2.jsonl
    PYTHONPATH=. python -m evals.retrieval_port.check_gold --external-only

Reads the database at DATABASE_URL (the compose db, localhost:5433). Prints one line per problem, `file:line: what`,
and exits 1 if any row fails; a WARN line does not fail. On-topic rows:
- shape: id, graph (one of retrieve.GRAPHS), query, skills, and notes and/or resources (lists of ids); optional pages,
  tags, review ("draft" or "checked"), written_by, reviewed_by (a checked row needs one);
- external cases name a source_id and pages (empty for unpaginated material); the opt-in port must return a matching
  source, page and skill in the top five;
- every id is in kg_nodes, of the right kind, in a graph the row's graph can see (retrieve.visible);
- pages are pages of one of the row's notes; WARN when no listed note or resource covers a listed skill;
- no real course code (kg/build.py REAL_CODE), no email address, no private term (team.yaml names, .anonymity-local);
  a private term is reported by its line number in that file, never printed;
- ids and queries are unique across every file given.
Off-topic rows (--off): id, graph, query, optional why; the same anonymity and uniqueness checks.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOLD_EXTERNAL = Path(__file__).resolve().with_name("gold_external.jsonl")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ON_KEYS = {"id", "graph", "query", "skills", "notes", "resources", "source_id", "pages", "tags", "review", "written_by",
           "reviewed_by"}
OFF_KEYS = {"id", "graph", "query", "why", "tags", "review", "written_by", "reviewed_by"}


def private_terms() -> list[tuple[str, str]]:
    """(where, term) pairs: team.yaml names and .anonymity-local lines. `where` names the place, not the term."""
    out = []
    team = ROOT / "team.yaml"
    if team.exists():
        for i, line in enumerate(team.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"\s+- name:\s*(.+)", line)
            if m and m.group(1).strip():
                out.append((f"team.yaml line {i}", m.group(1).strip()))
    local = ROOT / ".anonymity-local"
    if local.exists():
        for i, line in enumerate(local.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip() and not line.startswith("#"):
                out.append((f".anonymity-local line {i}", line.strip()))
    return out


def _real_code():
    sys.path.insert(0, str(ROOT / "kg"))
    from build import REAL_CODE

    return REAL_CODE


def _anonymity(text: str, terms, real_code) -> list[str]:
    bad = []
    if real_code.search(text):
        bad.append("a real course code (use the alias the database holds, e.g. CSX07)")
    if EMAIL.search(text):
        bad.append("an email address")
    low = text.lower()
    bad += [f"a private term ({where})" for where, t in terms if t.lower() in low]
    return bad


def _rows(path: Path) -> list[tuple[int, dict | None, str]]:
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            out.append((n, row if isinstance(row, dict) else None, "" if isinstance(row, dict) else "not an object"))
        except ValueError as e:
            out.append((n, None, f"not JSON ({e.msg})"))
    return out


def _db():
    from prototype.api import db

    return db


def check(files: list[Path], off: list[Path], *, external_only: bool = False) -> tuple[list[str], list[str]]:
    """(errors, warnings) for these files, each line `file:line: what`."""
    from prototype.api import retrieve

    errors: list[str] = []
    warns: list[str] = []
    terms, real_code = private_terms(), _real_code()
    seen_id: dict[str, str] = {}
    seen_q: dict[str, str] = {}
    db = _db()
    for path, on in [(f, True) for f in files] + [(f, False) for f in off]:
        rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        for n, row, why in _rows(path):
            at = f"{rel}:{n}"
            err = lambda m: errors.append(f"{at}: {m}")  # noqa: E731
            if row is None:
                err(why)
                continue
            if external_only and "source_id" not in row:
                continue
            extra = set(row) - (ON_KEYS if on else OFF_KEYS)
            if extra:
                err(f"unknown fields {sorted(extra)}")
            for k in ("id", "graph", "query"):
                if not isinstance(row.get(k), str) or not row[k].strip():
                    err(f"'{k}' must be a non-empty string")
            graph, rid, query = row.get("graph"), row.get("id"), row.get("query")
            if isinstance(graph, str) and graph not in retrieve.GRAPHS:
                err(f"graph {graph!r} is not one of {', '.join(retrieve.GRAPHS)}")
                graph = None
            if isinstance(rid, str):
                if rid in seen_id:
                    err(f"id {rid!r} already used at {seen_id[rid]}")
                seen_id.setdefault(rid, at)
            if isinstance(query, str):
                key = " ".join(query.lower().split())
                if key in seen_q:
                    err(f"same query as {seen_q[key]}")
                seen_q.setdefault(key, at)
            text = " ".join(str(row.get(k) or "") for k in ("query", "why", "written_by", "reviewed_by"))
            for b in _anonymity(text, terms, real_code):
                err(f"contains {b}")
            review = row.get("review")
            if review is not None and review not in ("draft", "checked"):
                err("'review' must be 'draft' or 'checked'")
            if review == "checked" and not row.get("reviewed_by"):
                err("a checked row needs 'reviewed_by' (a handle, never a name)")
            if row.get("tags") is not None and not (isinstance(row["tags"], list)
                                                    and all(isinstance(t, str) for t in row["tags"])):
                err("'tags' must be a list of strings")
            if not on:
                continue

            lists = {}
            for k in ("skills", "notes", "resources", "pages"):
                v = row.get(k)
                if v is None:
                    continue
                if not isinstance(v, list) or not all(isinstance(x, int if k == "pages" else str) for x in v):
                    err(f"'{k}' must be a list of {'integers' if k == 'pages' else 'ids'}")
                    continue
                lists[k] = v
            if not lists.get("skills"):
                err("'skills' must name at least one skill")
            source_id = row.get("source_id")
            if source_id is not None and (not isinstance(source_id, str) or not re.fullmatch(r"xsrc_[a-z0-9_]+", source_id)):
                err("'source_id' must be an external source id")
                continue
            if not (lists.get("notes") or lists.get("resources") or source_id):
                err("give 'notes', 'resources', or 'source_id': the items that answer the query")
            if graph is None:
                continue
            if source_id:
                from prototype.api import retrieval_port

                if "pages" not in lists or any(p < 1 for p in lists["pages"]):
                    err("external source needs 'pages', empty for an unpaginated source")
                    continue
                matches = retrieval_port.external_passages([graph], query, k=5)
                if not any(external_hit(p, source_id, lists["pages"], lists.get("skills", [])) for p in matches):
                    err(f"external retrieval missed the expected source, page and skill ({source_id})")
                continue
            vis = list(retrieve.visible(graph))
            want = {**{i: "skill" for i in lists.get("skills", [])}, **{i: "note" for i in lists.get("notes", [])},
                    **{i: "resource" for i in lists.get("resources", [])}}
            with db.cursor() as cur:
                cur.execute("SELECT id, kind, graph FROM kg_nodes WHERE id = ANY(%s)", (list(want),))
                found = {r["id"]: r for r in cur.fetchall()}
                for i, kind in want.items():
                    r = found.get(i)
                    if r is None:
                        err(f"{kind} {i!r} is not in the graph (copy ids from a query result)")
                    elif r["kind"] != kind:
                        err(f"{i!r} is a {r['kind']}, listed as a {kind}")
                    elif r["graph"] not in vis:
                        err(f"{i!r} is in graph {r['graph']!r}, which a {graph!r} student can't see")
                items = [i for i in lists.get("notes", []) + lists.get("resources", []) if i in found]
                if items and lists.get("skills"):
                    cur.execute("SELECT 1 FROM kg_skill_material WHERE type = 'covers' AND item = ANY(%s) "
                                "AND skill = ANY(%s) LIMIT 1", (items, lists["skills"]))
                    if cur.fetchone() is None:
                        warns.append(f"{at}: WARN no listed note or resource covers a listed skill")
                if lists.get("pages") and lists.get("notes"):
                    cur.execute("SELECT pages FROM kg_notes WHERE id = ANY(%s)", (lists["notes"],))
                    have = {int(p) for r in cur.fetchall() for p in (r["pages"] or [])}
                    stray = sorted(set(lists["pages"]) - have)
                    if have and stray:
                        err(f"pages {stray} are not pages of the listed notes")
    return errors, warns


def external_hit(passage, source_id, pages, skills):
    found_pages = passage.get("pages", [])
    return (passage.get("source_id") == source_id
            and (bool(set(found_pages) & set(pages)) if pages else not found_pages)
            and bool(set(passage.get("skill_ids", [])) & set(skills)))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*", type=Path, help="on-topic gold files (jsonl)")
    ap.add_argument("--off", action="append", default=[], type=Path, help="off-topic files (jsonl), repeatable")
    ap.add_argument("--external-only", action="store_true",
                    help="check only external source/page cases (defaults to gold_external.jsonl)")
    args = ap.parse_args(argv)
    paths = [p.resolve() for p in args.files]
    if args.external_only and not paths:
        paths = [GOLD_EXTERNAL]
    offs = [p.resolve() for p in args.off]
    missing = [str(p) for p in paths + offs if not p.exists()]
    if missing or not (paths or offs):
        print("no such file: " + ", ".join(missing) if missing else "give at least one file", file=sys.stderr)
        return 2
    errors, warns = check(paths, offs, external_only=args.external_only)
    for line in errors + warns:
        print(line)
    print(f"{len(errors)} problems, {len(warns)} warnings", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

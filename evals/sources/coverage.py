"""R2, the source-coverage gate: per graph, the share of questions, notes and resources whose source resolves.

Resolves means: a question has a source document with an exam or number; a derived question has at least one note that
resolves; a note has a document and pages; a resource has a URL or a document. Everything else is shown as
"Source not recorded" and is listed here (a count and a few ids per graph, for tech-1 to read, not a task).

Run: PYTHONPATH=. python -m evals.sources.coverage   ->   evals/out/source_coverage.json
Also checks that no label carries a document title or a dev path (R2 anonymity), and writes every distinct label to
evals/out/source_labels.txt, one per line, so it can be read or run through the anonymity script's term list.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from prototype.api import db, sources

OUT = Path(__file__).resolve().parents[1] / "out"
GRAPHS = ("common", "cs", "me", "founder", "design")
KIND = {"question": "questions", "note": "notes", "resource": "resources"}


def run() -> dict:
    report: dict = {}
    labels: set[str] = set()
    with db.cursor() as cur:
        cur.execute("SELECT id, kind, graph FROM kg_nodes WHERE kind IN ('question', 'note', 'resource')")
        nodes = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT title, dev_path FROM documents")
        docs = cur.fetchall()
    by_graph: dict[str, dict[str, list[str]]] = {g: {k: [] for k in KIND} for g in GRAPHS}
    for n in nodes:
        by_graph[n["graph"]][n["kind"]].append(n["id"])
    leaks = 0
    forbidden = [d[k].lower() for d in docs for k in ("title", "dev_path") if d[k] and len(d[k]) >= 15]  # shorter titles are generic words such as "assignment"
    for g in GRAPHS:
        report[g] = {}
        for kind, ids in by_graph[g].items():
            ok, missing = 0, []
            for i in range(0, len(ids), 2000):
                for sid, s in sources.sources_of(ids[i:i + 2000]).items():
                    labels.add(s["label"])
                    for k in s["from"]:
                        labels.add(k["label"])
                    if s["recorded"]:
                        ok += 1
                    else:
                        missing.append(sid)
            report[g][KIND[kind]] = {"total": len(ids), "recorded": ok,
                                     "share": round(ok / len(ids), 4) if ids else None,
                                     "not_recorded_sample": missing[:10], "not_recorded": len(missing)}
    blob = "\n".join(lab.lower() for lab in labels)
    for f in set(forbidden):  # one substring scan per title, then a word-boundary check on the hits
        if f in blob and re.search(r"(?<![a-z0-9])" + re.escape(f) + r"(?![a-z0-9])", blob):
            leaks += 1
    report["_checks"] = {"distinct_labels": len(labels), "labels_containing_a_title_or_dev_path": leaks}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_coverage.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (OUT / "source_labels.txt").write_text("\n".join(sorted(labels)) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    r = run()
    for g in GRAPHS:
        row = " ".join(f"{k}={v['recorded']}/{v['total']} ({v['share']})" for k, v in r[g].items() if v["total"])
        print(f"{g:8s} {row}")
    print(r["_checks"])

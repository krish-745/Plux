"""Step 2 of the retention pipeline: shadow mode and the review log (T028).

`review_rows` turns a card's evidence into one row per assessed answer: what the student did, how long since the last
answer, and, for the live scheduler and for each shadow scheduler, the due date and the bucket level it had *before*
that answer. Students only ever see the live scheduler. The shadows are computed silently so we can score all of
them against what students actually answered, which is how a fitted model earns its place (`score_rows`).

Pure: rows are derived from evidence, so the same evidence always gives the same rows and a stored log can be
rebuilt and checked. The caller (stream 7) appends the rows to its store; the engine never reads or writes one.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime

from engine.fsrs import p_correct
from engine.review import LADDER, Review, Scheduler, assessed_history
from engine.types import CardDef, Evidence

ROW_FIELDS = ("card_id", "evidence_id", "leaf", "item_id", "at", "passed", "grade", "kind", "gap_days", "live",
              "shadows")


def review_rows(card: CardDef, evidence: Iterable[Evidence], live: Scheduler = LADDER,
                shadows: Sequence[Scheduler] = ()) -> list[dict]:
    ev = {e.id: e for e in evidence if e.leaf in card.leaves}
    hist = assessed_history(card, ev.values())
    rows = []
    for i, r in enumerate(hist):
        e = ev[r.evidence_id]
        row = {"card_id": card.id, "evidence_id": e.id, "leaf": e.leaf, "item_id": e.item_id, "at": r.at.isoformat(),
               "passed": r.passed, "grade": r.grade, "kind": r.kind,
               "gap_days": None if i == 0 else round((r.at - hist[i - 1].at).total_seconds() / 86400, 4),
               "live": _view(live, hist[:i], r), "shadows": {s.name: _view(s, hist[:i], r) for s in shadows}}
        rows.append(row)
    return rows


def _view(s: Scheduler, before: Sequence[Review], r: Review) -> dict | None:
    """What scheduler `s` believed just before answer `r`. None for the first answer (nothing to predict from)."""
    if not before:
        return None
    due = s.due(before)
    view = {"name": s.name, "due": due.isoformat(), "level": round(s.level(before, r.at), 6),
            "late_days": round((r.at - due).total_seconds() / 86400, 4)}
    if hasattr(s, "rung"):
        view["rung"] = s.rung(before)
    return view


def history_from_rows(rows: Iterable[Mapping]) -> list[Review]:
    """Rebuild a card's history from stored rows alone, so a scheduler can be replayed without the evidence store."""
    return [Review(datetime.fromisoformat(r["at"]), r["passed"], r["kind"], r["grade"], r["evidence_id"])
            for r in sorted(rows, key=lambda r: (r["at"], r["evidence_id"]))]


def score_rows(rows: Iterable[Mapping]) -> dict[str, dict]:
    """Log loss and calibration error of every scheduler that appears in the rows, against what students answered.
    Rows on the same calendar day as the previous answer are skipped (they are the same session, not a review)."""
    acc: dict[str, list[tuple[float, bool]]] = {}
    for row in rows:
        if row["gap_days"] is None or row["gap_days"] < 0.5:
            continue
        for v in (row["live"], *row["shadows"].values()):
            if v:
                acc.setdefault(v["name"], []).append((p_correct(v["level"]), row["passed"]))
    out = {}
    for name, pts in acc.items():
        ll = -sum(math.log(min(max(p if ok else 1 - p, 1e-4), 1)) for p, ok in pts) / len(pts)
        bins: dict[int, list[tuple[float, bool]]] = {}
        for p, ok in pts:
            bins.setdefault(min(9, int(p * 10)), []).append((p, ok))
        rmse = math.sqrt(sum(len(b) * (sum(p for p, _ in b) / len(b) - sum(ok for _, ok in b) / len(b)) ** 2
                             for b in bins.values()) / len(pts))
        out[name] = {"answers": len(pts), "log_loss": ll, "rmse_bins": rmse}
    return out

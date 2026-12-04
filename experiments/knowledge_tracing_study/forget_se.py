"""Conservative FORGET-SE adapter: preserve source fields and uncertain semantics."""

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Event:
    source_row: int
    learner: str
    item: str
    skill: str
    source_order_token: int
    score: Decimal

    @property
    def binary_outcome(self):
        return int(self.score) if self.score in (Decimal(0), Decimal(1)) else None


def load(path):
    events = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row_number, row in enumerate(csv.DictReader(f), 2):
            try:
                score = Decimal(row["correct"])
                token = int(row["log_id"])
                if not score.is_finite() or not 0 <= score <= 1:
                    raise ValueError("score outside [0, 1]")
                if not all(row[key] for key in ("user_id", "qid", "sequence_id")):
                    raise ValueError("missing identifier")
            except (KeyError, ValueError, InvalidOperation) as exc:
                raise ValueError(f"invalid FORGET-SE row {row_number}: {exc}") from exc
            events.append(Event(row_number, row["user_id"], row["qid"], row["sequence_id"], token, score))
    return events

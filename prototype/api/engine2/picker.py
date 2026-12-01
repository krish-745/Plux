"""One selector for all intents. Callers supply the unit and the loaded bank version."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
import json

from prototype.api.engine2.belief import sigmoid

TRUSTED = frozenset({"machine-checked", "teacher-checked", "reviewed", "verified", "published"})
PLACEMENT = frozenset({"diagnose", "placement", "test-out"})
TARGET = {"learn": .8, "practise": .75, "review": .85, "stretch": .6}


@dataclass(frozen=True)
class Candidate:
    id: str
    a: float
    b: float
    c: float
    trust: str
    bank_version: int
    needs_figure: bool = False
    band: str | None = None


def pick(student: str, unit: str, theta: float, candidates: Collection[Candidate], bank_version: int,
         now: datetime, *, intent: str = "practise", seen: Mapping[str, datetime] | None = None,
         notebook: Collection[str] = (), proof_items: Collection[str] = (),
         band: str | None = None, blueprint: Collection[str] = ()) -> tuple[str | None, str]:
    pool = [q for q in candidates if q.bank_version == bank_version and not q.needs_figure and q.id not in notebook]
    if intent == "review":
        pool = [q for q in pool if q.id not in proof_items]
    if intent == "stretch" and band:
        pool = [q for q in pool if q.band == band]
    if intent == "mock":
        pool = [q for q in pool if q.id in blueprint]
    if not pool:
        return None, "no_items"

    pool = [q for q in pool if q.trust in TRUSTED]
    if not pool:
        return None, "all_untrusted"
    recent = now - timedelta(days=14)
    seen = seen or {}
    pool = [q for q in pool if q.id not in seen or seen[q.id] <= recent]
    if not pool:
        return None, "all_seen"

    def order(q: Candidate) -> tuple[float, str]:
        target = (1 + q.c) / 2 if intent in PLACEMENT else TARGET.get(intent, .75)
        chance = q.c + (1 - q.c) * sigmoid(q.a * (theta - q.b))
        distance = 0.0 if intent == "mock" else abs(chance - target)
        key = json.dumps([student, unit, q.id, bank_version], separators=(",", ":")).encode()
        return distance, sha256(key).hexdigest()

    return min(pool, key=order).id, "blueprint" if intent == "mock" else "target_match"

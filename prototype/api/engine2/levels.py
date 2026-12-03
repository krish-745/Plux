"""R-024: Beginner / Intermediate / Advanced for one practice unit. A pure function; no database, no network.

Rules (docs/prd_v2/04e-engine-and-learning-math.md section 5, with ops/insights/I-507's proposal):

* Beginner: 2 different questions passed at easy band or above (so any band), hints allowed, answer weight above 0.
* Checked Intermediate: the proof rule in force, passed in as `proven`. A viva can raise the displayed level
  by one step up to Intermediate. Checked levels, practice offers, and readiness still use in-app evidence.
* Advanced: Intermediate, plus 2 different hard-band passes, at least one timed or mock or in a mixed set.
* A checked level the bank cannot back (fewer than 2 questions in its band) says "not checkable yet" (MOD-06).
* Bands 4-7 / 8-11 / 12-16 and the Advanced rule are marked untested (I-507: the bands come from a proxy and too few
  Advanced crossings happened to read a rate).

The goal asks for a level from the `needs` weight (MOD-03): 1.0 Advanced, 0.7 Intermediate, 0.4 Beginner, 0.2 read only.
Reading the student's passes from the event table, and the bank's band counts, is the router's job (levels_router.py).
"""

from __future__ import annotations

from dataclasses import dataclass

BANDS = ("easy", "medium", "hard")
TIMED = frozenset({"timed", "mock", "mixed"})  # M3, M4 (timed), the mock test, an interleaved set
ORDER = {"none": 0, "beginner": 1, "intermediate": 2, "advanced": 3}
LABEL = {"beginner": "Beginner", "intermediate": "Intermediate", "advanced": "Advanced"}
UNTESTED = ("bands 4-7 / 8-11 / 12-16", "advanced rule")  # I-507 points 3 and 4
NEEDS = 2  # different questions per level


@dataclass(frozen=True)
class Pass:
    """One answered question. `weight` is the answer's evidence weight (0 = it did not count)."""

    question_id: str
    band: str  # easy | medium | hard
    modality: str = "practice"  # practice | timed | mock | mixed
    hints: int = 0
    correct: bool = True
    weight: float = 1.0
    in_window: bool = True  # inside the review window (04e section 5); false once a due review slipped


@dataclass(frozen=True)
class Bank:
    """How many askable questions the unit has in each band."""

    easy: int = 0
    medium: int = 0
    hard: int = 0

    @property
    def total(self) -> int:
        return self.easy + self.medium + self.hard


def band_of(raw: float) -> str:
    """The 4 to 16 rubric score to a band: easy 4-7, medium 8-11, hard 12-16 [untested cuts]."""
    return "easy" if raw <= 7 else "medium" if raw <= 11 else "hard"


def band_from_difficulty(d: float) -> str:
    """The v1 bank stores difficulty 1 to 10, not rubric scores (I-507: a proxy). Spread it onto 4 to 16, then cut."""
    return band_of(4 + (min(max(float(d), 1.0), 10.0) - 1.0) * 12.0 / 9.0)


def goal_asks(weight: float | None) -> dict:
    """The level a goal's `needs` weight asks for (MOD-03). None: the unit is not in the goal, so nothing is asked."""
    if weight is None:
        return {"level": "none", "line": ""}
    if weight >= 0.9:
        return {"level": "advanced", "line": "Goal asks for Advanced"}
    if weight >= 0.55:
        return {"level": "intermediate", "line": "Goal asks for Intermediate"}
    if weight >= 0.3:
        return {"level": "beginner", "line": "Goal asks for Beginner"}
    return {"level": "read_only", "line": "Read only: no test yet"}


def _counted(passes: list[Pass]) -> dict[str, Pass]:
    """One pass per question: the best one (a timed pass beats an untimed one), only right answers that counted."""
    out: dict[str, Pass] = {}
    for p in passes:
        if not p.correct or p.weight <= 0 or not p.in_window:
            continue
        old = out.get(p.question_id)
        if old is None or (p.modality in TIMED and old.modality not in TIMED):
            out[p.question_id] = p
    return out


def compute(
    passes: list[Pass], proven: bool, bank: Bank, goal_weight: float | None = None, *, outside_confirmed: bool = False,
) -> dict:
    counted = _counted(passes)
    hard = [p for p in counted.values() if p.band == "hard"]
    beginner = len(counted) >= NEEDS
    advanced = proven and len(hard) >= NEEDS and any(p.modality in TIMED for p in hard)
    level = "advanced" if advanced else "intermediate" if proven else "beginner" if beginner else "none"

    def status(name: str, held: bool, backed: bool) -> dict:
        return {"status": "held" if held else "not_checkable_yet" if not backed else "not_yet"}

    levels = {
        "beginner": status("beginner", ORDER[level] >= 1, bank.total >= NEEDS),
        "intermediate": status("intermediate", ORDER[level] >= 2, bank.total >= NEEDS),
        "advanced": status("advanced", advanced, bank.hard >= NEEDS),
    }
    levels["beginner"]["passes"] = min(len(counted), NEEDS)
    levels["advanced"]["hard_passes"] = min(len(hard), NEEDS)
    levels["advanced"]["timed_or_mixed"] = any(p.modality in TIMED for p in hard)
    asks = goal_asks(goal_weight)
    want = ORDER.get(asks["level"], 0)
    result = {
        "level": level,
        "label": LABEL.get(level, "Not started"),
        "levels": levels,
        "goal_asks": asks,
        "gap": want > ORDER[level],
        "offer": _offer(level, levels, want),
        "untested": list(UNTESTED),
    }
    if outside_confirmed:
        apply_outside_credit(result)
    return result


def apply_outside_credit(result: dict) -> None:
    level = result["level"]
    if ORDER[level] < ORDER["intermediate"]:
        credited = "beginner" if level == "none" else "intermediate"
        result.update(level=credited, label=LABEL[credited], checked_level=level)


def _offer(level: str, levels: dict, want: int) -> dict | None:
    """The next item worth offering: a harder one, and for Advanced one under time pressure."""
    if level == "beginner":
        return {"band": "medium", "why": "A harder item moves you toward Intermediate."}
    if level == "intermediate" and want >= ORDER["advanced"] and levels["advanced"]["status"] != "not_checkable_yet":
        return {"band": "hard", "timed": True, "why": "Two hard items, one timed, make Advanced."}
    return None

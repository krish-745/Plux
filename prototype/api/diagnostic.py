"""The onboarding check: which question to ask next, when to stop, and what to say about each subject.

It chooses questions and decides when to stop. It never sets a student's mastery: every graded answer is written
to the engine's evidence log as a `diagnostic_quiz` event (engine.World.add_student), so the belief, the proof rule
and the plan all stay the engine's (kt_engine, D017). One belief model, not two.

How it works, per subject (a course in the catalogue, such as CSX03 Data Structure):
- A small grid posterior over the student's ability on that subject, with a prior from what we already know
  (a course they passed, a claim, or nothing).
- Each question's chance of a right answer is 3PL: a guessing floor from its format (1 in n options for an MCQ),
  never tuned on our simulator (I-501, recommendation b), plus a logistic in ability minus difficulty.
- The next question is the most informative one at the current estimate, on a topic not asked yet in this subject,
  so two or three questions sample different parts of it (the 16 Nov meeting's proposal).
- Stop after 2 if both agree (both right or both wrong), otherwise after 3. At most 8 questions in all.

The numbers below are proposals, not decisions. evals/onboarding E1 measures them against the synthetic students' hidden
truth; a number changes only with that result behind it (meeting notes, 16 Nov: "a reason behind every number").
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

GRID = tuple(-4.0 + 0.1 * i for i in range(81))  # ability in logits
PRIOR_SD = 1.5
PRIOR_MEAN = {  # what we know before asking, in logits (0 = an average question is a coin flip)
    "comfortable": 0.8,  # the student said "I'm comfortable with it"
    "passed": 0.0,  # a core course from an earlier semester, assumed passed (no grade yet)
    "a_little": -0.3,  # the student said "I've done a little"
    "none": -0.8,
}
PER_SUBJECT_MAX = 3
PER_SUBJECT_MIN = 2
# Swept over all 63 synthetic students, 3 seeds each (python -m evals.onboarding --subjects S --cap N --seed K, 16 Nov).
# Belief RMSE on the asked topics, check vs no check, mean gain: 2 subjects x 6 questions 1.5%, 3x6 3.0%, 3x8 2.7%,
# 4x8 4.1% (2.5 to 5.3% across seeds, the only setting positive on every seed). So 4 subjects and 8 questions.
# The gain is far below the plan's 20% bar. Likely cause, not yet checked: two or three diagnostic_quiz answers move
# the engine's belief very little. A finding for tech-2 (trail 5), not a number to tune here. Time is not measured.
STAGE_A_CAP = 8
MAX_SUBJECTS = 4
STRONG_AT = 0.70  # chance of solving an average question; at or above: "strong"
WEAK_AT = 0.40  # at or below: "needs work"


@dataclass(frozen=True)
class Item:
    item_id: str  # the engine's resource id (quiz_<question>__<topic>), so evidence lands on a real topic
    question_id: str
    micro: str  # the topic this question tests
    difficulty: float  # in logits
    guess: float  # the chance of a right answer by guessing alone


@dataclass
class Subject:
    code: str
    name: str
    basis: str  # comfortable | passed | a_little | none: where the prior comes from
    items: list[Item] = field(default_factory=list)
    # v2 only. prior_mu: the prior mean in logits, set from grades in code (None: the basis table above).
    # chain: topic -> (its prerequisites, its dependents), both limited to this subject's topics (None: v1 selection).
    prior_mu: float | None = None
    chain: dict[str, tuple[frozenset, frozenset]] | None = None
    placement_min: int = 0  # focused checks gather enough trusted answers for the engine's proof rule


def difficulty_logit(d: int | float | None) -> float:
    """The graph's difficulty rank (1 to 10, recomputed by every load) on the logit scale: 1 -> -2.25, 10 -> +2.25."""
    if d is None:
        return 0.0
    return (float(d) - 5.5) / 2.0


def guess_floor(fmt: str, n_options: int) -> float:
    """1 in n for one right option; 1 in (2^n - 1) non-empty choices for several; 0 for a typed number."""
    if fmt == "mcq" and n_options >= 2:
        return 1.0 / n_options
    if fmt == "msq" and n_options >= 2:
        return 1.0 / (2 ** n_options - 1)
    return 0.0


def p_right(theta: float, item: Item, dont_know: bool = False) -> float:
    c = 0.0 if dont_know else item.guess  # "Don't know" is a miss with no guess behind it
    return c + (1.0 - c) / (1.0 + math.exp(-(theta - item.difficulty)))


def grade_prior_mu(m0: float) -> float:
    """A starting belief in [0, 1] (the engine's own blend of a grade and the cohort mean) as a prior mean in logits."""
    m0 = min(0.95, max(0.05, m0))
    return math.log(m0 / (1.0 - m0))


def posterior(basis: str, answers: list[tuple[Item, bool, bool]], prior_mu: float | None = None) -> list[float]:
    """Weights over GRID. answers: (item, correct, dont_know). prior_mu overrides the basis table (v2: from grades)."""
    mu = prior_mu if prior_mu is not None else PRIOR_MEAN.get(basis, PRIOR_MEAN["none"])
    logw = [-0.5 * ((t - mu) / PRIOR_SD) ** 2 for t in GRID]
    for item, correct, dk in answers:
        for i, t in enumerate(GRID):
            p = min(1 - 1e-9, max(1e-9, p_right(t, item, dk)))
            logw[i] += math.log(p if correct else 1.0 - p)
    top = max(logw)
    w = [math.exp(x - top) for x in logw]
    s = sum(w)
    return [x / s for x in w]


def mean_theta(w: list[float]) -> float:
    return sum(t * x for t, x in zip(GRID, w))


def solve_chance(w: list[float]) -> float:
    """The chance of solving an average question (difficulty 0) unaided: how the reveal and the claims speak."""
    return sum(x / (1.0 + math.exp(-t)) for t, x in zip(GRID, w))


def information(theta: float, item: Item) -> float:
    """Fisher information of a 3PL item at theta."""
    s = 1.0 / (1.0 + math.exp(-(theta - item.difficulty)))
    p = item.guess + (1 - item.guess) * s
    dp = (1 - item.guess) * s * (1 - s)
    return dp * dp / max(1e-9, p * (1 - p))


def _tiebreak(seed: str, item_id: str) -> str:
    """A stable order that differs between students, so two students don't see the same questions."""
    return hashlib.sha256(f"{seed}|{item_id}".encode()).hexdigest()


def next_item(subject: Subject, answers: list[tuple[Item, bool, bool]], seed: str) -> Item | None:
    asked_q = {a[0].question_id for a in answers}
    asked_t = {a[0].micro for a in answers}
    left = [i for i in subject.items if i.question_id not in asked_q]
    if not left:
        return None
    fresh = [i for i in left if i.micro not in asked_t] or left  # spread over different topics first
    theta = mean_theta(posterior(subject.basis, answers, subject.prior_mu))
    if subject.chain is not None:
        return _mid_chain(subject, answers, fresh, theta, seed)
    return min(fresh, key=lambda i: (-round(information(theta, i), 6), _tiebreak(seed, i.item_id)))


def resolved_topics(subject: Subject, answers: list[tuple[Item, bool, bool]]) -> set[str]:
    """Topics an answer already settles (ALEKS-style): a right answer marks the topic and what lies below it
    (its prerequisites) as likely known; a wrong one marks the topic and what lies above it (its dependents) as
    likely unknown. Asked topics count too."""
    out: set[str] = set()
    for item, correct, _ in answers:
        below, above = (subject.chain or {}).get(item.micro, (frozenset(), frozenset()))
        out |= {item.micro} | set(below if correct else above)
    return out


def _mid_chain(subject: Subject, answers, fresh: list[Item], theta: float, seed: str) -> Item:
    """v2: ask on the middle of a prerequisite chain, so one answer says something at both ends. For each topic
    still open, count the open topics below it and above it; the middle is where both counts are high. Ties go to
    the most informative question, then a stable order."""
    chain = subject.chain or {}
    done = resolved_topics(subject, answers)
    open_ = {i.micro for i in subject.items} - done
    pool = [i for i in fresh if i.micro in open_] or fresh

    def key(i: Item):
        below, above = chain.get(i.micro, (frozenset(), frozenset()))
        nb, na = len(below & open_), len(above & open_)
        return (-min(nb, na), -(nb + na), -round(information(theta, i), 6), _tiebreak(seed, i.item_id))

    return min(pool, key=key)


def subject_done(subject: Subject, answers: list[tuple[Item, bool, bool]]) -> str | None:
    """Why this subject's check is over, or None to ask another."""
    n = len(answers)
    if n >= PER_SUBJECT_MAX:
        return "enough"
    if n >= PER_SUBJECT_MIN and len({c for _, c, _ in answers}) == 1:
        if answers[0][1] and n < subject.placement_min and next_item(subject, answers, "") is not None:
            return None
        return "clear"
    if next_item(subject, answers, "") is None:
        return "no_more_questions"
    return None


def level(chance: float) -> str:
    if chance >= STRONG_AT:
        return "strong"
    if chance <= WEAK_AT:
        return "needs_work"
    return "mixed"


def claim_after_check(chance: float) -> float:
    """The claim level for a checked subject's other topics, from the check (the engine's own claim levels).
    This is credit for nearby topics, weighted and never proof (Math Academy-style weighted credit): a claim moves
    a starting belief, and only answers on the topic itself can prove it."""
    return {"strong": 0.85, "mixed": 0.55, "needs_work": 0.25}[level(chance)]


def words(subject_name: str, right: int, asked: int, missed: list[str]) -> str:
    """What the reveal says. Only what happened, never an inference: "2 of 2 right", not "you know this"."""
    head = f"{right} of {asked} right in {subject_name}"
    if not missed:
        return f"{head}."
    return f"{head}. Missed: {', '.join(missed)}."

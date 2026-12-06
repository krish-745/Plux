"""Learning resources: which material to show a learner, and in what order. Pure functions, no I/O.

select_trigger says why material should appear now (or that it should not). recommend picks up to res_max resources
for that reason, using the learner's own events (shown, opened, completed, dismissed) to cool down, rotate and drop.
Thresholds and minute caps are the res_* fields of config.LoopConfig.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .config import LoopConfig
    from .core import SkillState

LOCKED = "locked"  # a proof check is pending: never help
EXPERT_SKIP = "expert_skip"  # proven and not asked for: stay out of the way
LAPSE = "lapse_refresher"
STUCK = "stuck_remediate"
SCAFFOLD = "practice_scaffold"
PRIMER = "primer"
NONE = "none"  # let the learner work the problem
ON_REQUEST = "on_request"

# roles allowed per trigger, in preference order
ROLES_BY_TRIGGER: dict[str, tuple[str, ...]] = {
    PRIMER: ("note", "teach", "video"),
    SCAFFOLD: ("note", "teach", "practice", "video"),
    LAPSE: ("note", "teach", "video"),
    STUCK: ("note", "teach", "video", "practice"),
    ON_REQUEST: ("note", "teach", "video", "practice", "discussion", "platform"),
}

STALE_SHOWN = 3  # shown this many times and never opened: ranked behind the rest


@dataclass(frozen=True)
class Resource:
    resource_id: str
    skill_id: str
    title: str
    url: str | None
    source: str  # "institute" | "external"
    role: str  # "note" | "teach" | "video" | "practice" | "discussion" | "platform"
    weight: float  # how strongly it covers the skill, 0..1
    minutes: float | None  # None = unknown
    section: str | None = None  # pages or section to read
    licence: str | None = None


@dataclass(frozen=True)
class ResourceEvent:
    event_id: str
    learner_id: str
    skill_id: str
    resource_id: str
    trigger: str
    action: str  # "shown" | "opened" | "completed" | "dismissed"
    at: datetime


@dataclass(frozen=True)
class Recommendation:
    resource: Resource
    for_skill: str  # the skill asked about, or the prerequisite it sends the learner to
    trigger: str
    reason: str  # one plain-English sentence for the student
    rank: int  # 1-based

    def to_dict(self) -> dict:
        return {**asdict(self.resource), "for_skill": self.for_skill, "trigger": self.trigger,
                "reason": self.reason, "rank": self.rank}


# ------------------------------------------------------------------------------------------------ trigger
def _recent_misses(st: SkillState, cfg: LoopConfig) -> int:
    return sum(1 for first_right, _score in st.recent[-cfg.res_scaffold_window:] if not first_right)


def select_trigger(st: SkillState, cfg: LoopConfig, on_request: bool = False) -> str:
    if st.pending in ("confirm", "review_confirm"):
        return LOCKED
    if st.status == "proven":
        return ON_REQUEST if on_request else EXPERT_SKIP
    if on_request:
        return ON_REQUEST
    if st.lapses > 0 and st.status == "practising" and st.episode_attempts < cfg.res_lapse_window:
        return LAPSE
    if st.stuck:
        return STUCK
    if _recent_misses(st, cfg) >= cfg.res_scaffold_misses:
        return SCAFFOLD
    if st.status == "new" or not st.seen:
        return PRIMER
    return NONE


# ------------------------------------------------------------------------------------------------ ranking
def _cap(trigger: str, cfg: LoopConfig) -> float | None:
    caps = {PRIMER: cfg.res_cap_primer, SCAFFOLD: cfg.res_cap_scaffold, LAPSE: cfg.res_cap_lapse,
            STUCK: cfg.res_cap_stuck}
    return caps.get(trigger)


def _ranked(resources: list[Resource], trigger: str, cfg: LoopConfig, history: list[ResourceEvent],
            now: datetime) -> list[Resource]:
    roles = ROLES_BY_TRIGGER[trigger]
    dismissed = {e.resource_id for e in history if e.action == "dismissed"}
    cands = [r for r in resources if r.role in roles and r.resource_id not in dismissed]
    cap = _cap(trigger, cfg)
    if cap is not None and cands:
        fits = [r for r in cands if r.minutes is None or r.minutes <= cap]
        cands = fits or [min(cands, key=lambda r: (r.minutes, r.resource_id))]  # all too long: keep the shortest

    cutoff = now - timedelta(days=cfg.res_completed_cooldown_days)
    completed = {e.resource_id for e in history if e.action == "completed" and e.at >= cutoff}
    opened = {e.resource_id for e in history if e.action in ("opened", "completed")}
    shown = Counter(e.resource_id for e in history if e.action == "shown")

    def key(r: Resource):
        stale = shown[r.resource_id] >= STALE_SHOWN and r.resource_id not in opened
        return (int(r.resource_id in completed), int(stale), 0 if r.source == "institute" else 1,
                roles.index(r.role), -r.weight, r.minutes if r.minutes is not None else 999.0, r.resource_id)

    return sorted(cands, key=key)


def _diversify(ranked: list[Resource]) -> list[Resource]:
    """If #2 has the same role as #1, bring up a different role from the next three."""
    if len(ranked) < 2 or ranked[1].role != ranked[0].role:
        return ranked
    for i in range(2, min(len(ranked), 5)):
        if ranked[i].role != ranked[0].role:
            return [ranked[0], ranked[i]] + ranked[1:i] + ranked[i + 1:]
    return ranked


def _weakest_prereq(prerequisites, cfg: LoopConfig) -> str | None:
    for skill_id, state in prerequisites:
        if state is None:
            return skill_id  # no answers yet: counts as score 0
        if state.status != "proven" and state.score().score() < cfg.res_prereq_bar:
            return skill_id
    return None


# ------------------------------------------------------------------------------------------------ reasons
def _reason(trigger: str, prereq: str | None, misses: int, resource: Resource, cfg: LoopConfig) -> str:
    if trigger == PRIMER:
        base = "Optional: a short read before your first question on this skill."
    elif trigger == SCAFFOLD:
        base = (f"You missed {misses} of your last {cfg.res_scaffold_window}; "
                "this worked material walks through the steps.")
    elif trigger == LAPSE:
        base = "You had this skill before and have slipped, so a quick refresher may help."
    elif trigger == STUCK and prereq is not None:
        base = (f"You've missed several questions on this skill; it builds on {prereq}, "
                "so a short refresher there first.")
    elif trigger == STUCK:
        base = "You've missed several questions on this skill; here is worked material to try."
    else:
        base = "Material for this skill, institute notes first."
    if resource.minutes is not None:
        return f"{base.rstrip('.')} ({resource.minutes:g} min)."
    return base


# ------------------------------------------------------------------------------------------------ recommend
def recommend(st: SkillState, by_skill: dict[str, list[Resource]], events: list[ResourceEvent], now: datetime,
              cfg: LoopConfig, *, prerequisites: list[tuple[str, SkillState | None]] = (),
              on_request: bool = False) -> list[Recommendation]:
    trigger = select_trigger(st, cfg, on_request)
    if trigger in (LOCKED, EXPERT_SKIP, NONE):
        return []
    history = [e for e in events if e.learner_id == st.learner_id]
    ranked = _ranked(by_skill.get(st.skill_id, []), trigger, cfg, history, now)
    skill, prereq = st.skill_id, None

    if trigger == STUCK:
        weak = _weakest_prereq(prerequisites, cfg)
        if weak is not None:
            pre_ranked = _ranked(by_skill.get(weak, []), trigger, cfg, history, now)
            if pre_ranked:
                ranked, skill, prereq = pre_ranked, weak, weak

    misses = _recent_misses(st, cfg)
    return [Recommendation(resource=r, for_skill=skill, trigger=trigger,
                           reason=_reason(trigger, prereq, misses, r, cfg), rank=i + 1)
            for i, r in enumerate(_diversify(ranked)[:cfg.res_max])]

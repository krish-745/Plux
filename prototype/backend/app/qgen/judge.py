"""Blind solver and checklist judge (plan §2.4). The model gives answers and yes/no verdicts; code counts them.

Independence with one model comes from roles, inputs and perturbations: the solver never sees the key; every vote
changes the option order or the criterion order; an escalation runs blind to the earlier votes.
"""

from __future__ import annotations

import re

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from app.qgen import prompts
from app.qgen.checks import LETTERS, close, item_hash, norm, permute, render
from app.qgen.config import DEFAULT, QgenConfig
from app.qgen.context import ContextPack
from app.qgen.generate import user_prompt
from app.qgen.model import Ledger, Model
from app.qgen.schema import CRITERIA, JUDGE, SOLVE

SOLVER_NUMERIC_REL = 0.005  # a solver that rounds to 3 significant figures still agrees


# ---------------- solver ----------------

@dataclass
class Solve:
    order: list[int]
    match: bool
    answerable: bool
    answer: Any
    ok: bool = True


def _orders(n: int, seed: str, k: int) -> list[list[int]]:
    """k option orders, each different from the ones before when n allows it."""
    out: list[list[int]] = []
    for i in range(k * 4):
        o = permute(n, f"{seed}:{i}")
        if o not in out or n < 2:
            out.append(o)
        if len(out) == k:
            break
    while len(out) < k:
        out.append(list(reversed(out[-1])))
    return out


def compare(item: dict, order: list[int], reply: dict) -> tuple[bool, Any]:
    """Code compares the solver's answer with the key. Never the model."""
    opts = item.get("options") or []
    if opts:
        picked = set()
        said = " ".join(str(c) for c in reply.get("choice") or []).upper()
        for c in re.findall(r"(?<![A-Z])([A-H])(?![A-Z])", said):     # "A", "A, C", "(B)"
            if c in LETTERS[: len(order)]:
                picked.add(order[LETTERS.index(c)])
        keys = {i for i, o in enumerate(opts) if o["is_key"]}
        return picked == keys, sorted(picked)
    if item["type"] == "numeric":
        v, key = reply.get("value"), item["key"]
        if not isinstance(v, (int, float)) or not isinstance(key.get("value"), (int, float)):
            return False, v
        tol = key.get("tolerance")
        ok = close(float(v), float(key["value"]), tol) or close(float(v), float(key["value"]), None, SOLVER_NUMERIC_REL)
        return ok, v
    got = reply.get("text") or ""
    return norm(got) == norm(item["key"].get("text")), got


def solve_once(model: Model, pack: ContextPack, item: dict, order: list[int], effort: str, ledger: Ledger) -> Solve:
    shown, _ = render(item, order, with_spans=False)
    r = ledger.add(model.ask("solve", system=prompts.STATIC, user=user_prompt(pack, prompts.SOLVE.format(item=shown)),
                             schema=SOLVE, name="qgen_solve", effort=effort))
    if not r.ok or not r.parsed:
        return Solve(order, False, False, None, ok=False)
    match, ans = compare(item, order, r.parsed)
    answerable = bool(r.parsed.get("answerable", True))
    return Solve(order, match and answerable, answerable, ans)


@dataclass
class SolverVerdict:
    status: str                    # pass | reject
    runs: list[Solve] = field(default_factory=list)
    reason: str = ""

    def summary(self) -> dict:
        return {"status": self.status, "reason": self.reason,
                "runs": [{"order": s.order, "match": s.match, "answerable": s.answerable, "answer": s.answer,
                          "ok": s.ok} for s in self.runs]}


def solver_phase(model: Model, pack: ContextPack, item: dict, lane: str, ledger: Ledger, cfg: QgenConfig = DEFAULT,
                 runs: int = 2, pool: ThreadPoolExecutor | None = None) -> SolverVerdict:
    effort = cfg.effort_solve_live if lane in ("live", "reskin") else cfg.effort_solve_bank
    n = len(item.get("options") or [])
    orders = _orders(n, f"{cfg.seed}:{item_hash(item)}:solve", runs + 1)
    first = orders[:runs]
    if pool is not None:
        got = list(pool.map(lambda o: solve_once(model, pack, item, o, effort, ledger), first))
    else:
        got = [solve_once(model, pack, item, o, effort, ledger) for o in first]
    hits = sum(s.match for s in got)
    if hits == len(got):
        return SolverVerdict("pass", got)
    if hits == 0:
        return SolverVerdict("reject", got, "solver_misses_key")
    if lane != "bank" or runs == 1:
        return SolverVerdict("reject", got, "solver_split")
    third = solve_once(model, pack, item, orders[runs], effort, ledger)
    got.append(third)
    hits += third.match
    return SolverVerdict("pass" if hits * 2 > len(got) else "reject", got,
                         "" if hits * 2 > len(got) else "solver_majority_miss")


# ---------------- checklist judge ----------------

def _vote(model: Model, pack: ContextPack, item: dict, crit_order: list[str], opt_order: list[int], effort: str,
          ledger: Ledger) -> dict[str, tuple[str, str]] | None:
    shown, _ = render(item, opt_order, with_key=True, with_solution=True)
    tail = prompts.JUDGE.format(order=", ".join(crit_order), skill=pack.skill, skill_name=pack.skill_name, item=shown)
    r = ledger.add(model.ask("judge", system=prompts.STATIC, user=user_prompt(pack, tail), schema=JUDGE,
                             name="qgen_judge", effort=effort))
    if not r.ok or not r.parsed:
        return None
    out: dict[str, tuple[str, str]] = {}
    for c in r.parsed.get("criteria") or []:
        cid = c.get("id")
        if cid in CRITERIA and cid not in out and c.get("verdict") in ("yes", "no", "na"):
            out[cid] = (c["verdict"], str(c.get("evidence") or "")[:500])
    return out if set(out) == set(CRITERIA) else None   # a vote that skips a criterion is not a vote


def _yes(v: str) -> bool:
    return v in ("yes", "na")


@dataclass
class JudgeVerdict:
    status: str                                        # pass | reject | repair
    final: dict[str, bool] = field(default_factory=dict)
    votes: list[dict[str, tuple[str, str]]] = field(default_factory=list)
    hard_failed: list[str] = field(default_factory=list)
    soft_failed: list[str] = field(default_factory=list)
    splits: list[str] = field(default_factory=list)     # criteria where the votes disagreed
    escalated: dict[str, bool] = field(default_factory=dict)
    reason: str = ""

    def evidence(self, criterion: str) -> str:
        return " | ".join(v[criterion][1] for v in self.votes if criterion in v and not _yes(v[criterion][0]))

    def summary(self) -> dict:
        return {"status": self.status, "reason": self.reason, "final": self.final, "hard_failed": self.hard_failed,
                "soft_failed": self.soft_failed, "splits": self.splits, "escalated": self.escalated,
                "votes": [{k: v[0] for k, v in vote.items()} for vote in self.votes]}


def judge_phase(model: Model, pack: ContextPack, item: dict, lane: str, ledger: Ledger, cfg: QgenConfig = DEFAULT,
                pool: ThreadPoolExecutor | None = None) -> JudgeVerdict:
    crits = list(CRITERIA)
    n = len(item.get("options") or [])
    seed = f"{cfg.seed}:{item_hash(item)}:judge"
    plan = [([crits[i] for i in permute(len(crits), f"{seed}:c{k}")], permute(n, f"{seed}:o{k}")) for k in range(5)]

    def run(k: int):
        c, o = plan[k]
        return _vote(model, pack, item, c, o, cfg.effort_judge, ledger)

    first = list(pool.map(run, [0, 1])) if pool is not None else [run(0), run(1)]
    votes = [v for v in first if v]
    k = 2
    while len(votes) < 2 and k < 4:          # a failed or partial vote is replaced once or twice, never more
        v = run(k)
        k += 1
        if v:
            votes.append(v)
    if len(votes) < 2:
        return JudgeVerdict("reject", votes=votes, reason="judge_unavailable")
    splits = [c for c in crits if len({_yes(v[c][0]) for v in votes}) > 1]
    if splits:
        v = run(k)
        if v:
            votes.append(v)
    final: dict[str, bool] = {}
    two_one: list[str] = []
    for c in crits:
        yes = sum(_yes(v[c][0]) for v in votes)
        no = len(votes) - yes
        final[c] = yes > no if yes != no else False   # a 1-1 tie (third vote failed) counts as a fail
        if c in cfg.criteria_hard and yes and no:
            two_one.append(c)
    jv = JudgeVerdict("pass", final, votes, splits=splits)
    for c in two_one:
        if lane != "bank":
            jv.status, jv.reason = "reject", f"split_on_{c}"
            jv.hard_failed.append(c)
            return jv
        jv.escalated[c] = escalate(model, pack, item, c, ledger, cfg)
        final[c] = jv.escalated[c]
    jv.hard_failed = [c for c in cfg.criteria_hard if not final[c]]
    jv.soft_failed = [c for c in cfg.criteria_soft if not final[c]]
    stuck = [c for c in jv.soft_failed if c in cfg.not_repairable]
    if jv.hard_failed:
        jv.status, jv.reason = "reject", "hard_" + "+".join(jv.hard_failed)
    elif stuck:
        jv.status, jv.reason = "reject", "soft_" + "+".join(stuck)
    elif jv.soft_failed:
        jv.status, jv.reason = "repair", "soft_" + "+".join(jv.soft_failed)
    return jv


def escalate(model: Model, pack: ContextPack, item: dict, criterion: str, ledger: Ledger,
             cfg: QgenConfig = DEFAULT) -> bool:
    """One judge at high effort on one criterion, blind to the earlier votes. Its verdict is final."""
    shown, _ = render(item, None, with_key=True, with_solution=True)
    tail = prompts.ESCALATE.format(criterion=criterion, definition=CRITERIA[criterion], skill=pack.skill,
                                   skill_name=pack.skill_name, item=shown)
    r = ledger.add(model.ask("escalate", system=prompts.STATIC, user=user_prompt(pack, tail), schema=JUDGE,
                             name="qgen_judge", effort=cfg.effort_escalate))
    if not r.ok or not r.parsed:
        return False
    got = [c for c in r.parsed.get("criteria") or [] if c.get("id") == criterion]
    return bool(got) and _yes(got[0].get("verdict", "no"))


def flip_rate(votes: list[dict[str, tuple[str, str]]]) -> dict[str, float]:
    """Share of vote pairs that disagree, per criterion (the survey's conflict rate)."""
    out: dict[str, float] = {}
    for c in CRITERIA:
        vs = [_yes(v[c][0]) for v in votes if c in v]
        pairs = [(a, b) for i, a in enumerate(vs) for b in vs[i + 1:]]
        out[c] = round(sum(a != b for a, b in pairs) / len(pairs), 3) if pairs else 0.0
    return out

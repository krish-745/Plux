"""The pipeline (plan §2): generate → code checks → blind solver ∥ checklist judge → code aggregates →
accept, one targeted repair, escalate (bank lane only) or discard with the reason logged. Never re-roll.

Lanes: `bank` (offline, full pipeline, escalation allowed), `live` (one item, any split rejects, low solver effort),
`reskin` (surface rewrite of a verified item: code checks + key unchanged + two solver runs).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from app.qgen import checks, generate, judge, prompts
from app.qgen.config import DEFAULT, QgenConfig
from app.qgen.context import ContextPack
from app.qgen.model import Ledger, Model


@dataclass
class Candidate:
    item: dict | None
    lane: str
    skill: str
    band: str
    type: str
    status: str = "candidate"      # verified | rejected (pipeline items stop at verified; a person sets reviewed)
    reasons: list[str] = field(default_factory=list)
    stage: str = ""                # where it ended: checks | solver | judge | repair | accepted
    checks: dict = field(default_factory=dict)
    solver: dict = field(default_factory=dict)
    verdicts: dict = field(default_factory=dict)
    repaired: bool = False
    escalated: bool = False
    checked_answer: Any = None
    provenance: dict = field(default_factory=dict)
    usage: dict = field(default_factory=dict)
    ms: int = 0

    @property
    def id(self) -> str:
        return "qg_" + checks.item_hash(self.item) if self.item else ""

    def to_row(self) -> dict:
        return {"id": self.id, "skill": self.skill, "band": self.band, "type": self.type, "lane": self.lane,
                "status": self.status, "item": self.item, "reasons": self.reasons, "stage": self.stage,
                "checks": self.checks, "solver": self.solver, "verdicts": self.verdicts, "repaired": self.repaired,
                "escalated": self.escalated, "checked_answer": self.checked_answer, "provenance": self.provenance,
                "usage": self.usage, "ms": self.ms}


def _model_name() -> str:
    import os

    return os.environ.get("LLM_MODEL") or "scripted"


def provenance(item: dict, pack: ContextPack) -> dict:
    """What code adds to meet the question contract (kb/plan_kbv1.md §8.4, §9.2)."""
    ids = list(dict.fromkeys(s["chunk_id"] for s in item.get("source_spans") or []))
    used = [c for c in (pack.chunk(i) for i in ids) if c]
    return {
        "tests": [{"skill": pack.skill, "primary": True}],
        "derived_from": sorted({c.source_id for c in used if c.source_id}),
        "from_source": [{"chunk": c.id, "source": c.source_id, "locator": c.locator, "licence": c.licence,
                         "lane": c.lane} for c in used],
        "pack": pack.digest(), "flagged_chunks": pack.flagged(),
        "model": _model_name(), "prompt_version": prompts.PROMPT_VERSION,
    }


def _accept(c: Candidate, sv: judge.SolverVerdict) -> Candidate:
    c.status, c.stage = "verified", "accepted"
    hit = next((s for s in sv.runs if s.match), None)
    c.checked_answer = hit.answer if hit else None
    return c


def process(model: Model, pack: ContextPack, raw: dict, *, lane: str, band: str, type_: str,
            cfg: QgenConfig = DEFAULT, pool_texts: Sequence[str] = (), pyq_texts: Sequence[str] = (),
            embed: Callable | None = None, ledger: Ledger | None = None) -> Candidate:
    """One candidate through checks, solver, judge and at most one repair."""
    started = time.monotonic()
    ledger = ledger or Ledger()
    c = Candidate(raw if isinstance(raw, dict) else None, lane, pack.skill, band, type_)
    try:
        return _process(model, pack, c, cfg, pool_texts, pyq_texts, embed, ledger)
    finally:
        c.usage = ledger.totals()
        c.ms = int((time.monotonic() - started) * 1000)


def _code(c: Candidate, item: Any, pack: ContextPack, cfg: QgenConfig, pool_texts, pyq_texts, embed) -> bool:
    res = checks.run_all(item, pack, cfg, pool_texts, pyq_texts, embed)
    c.checks = {"reasons": res.reasons, "notes": res.notes}
    if res.ok and isinstance(item, dict):
        if item.get("skill") and item["skill"] != pack.skill:
            res.reasons.append("off_skill_label")   # the model says it tests another skill: not ours to keep
            c.checks["reasons"] = res.reasons
    if not res.ok:
        c.status, c.stage, c.reasons = "rejected", "checks", list(res.reasons)
    return res.ok


def _process(model: Model, pack: ContextPack, c: Candidate, cfg: QgenConfig, pool_texts, pyq_texts, embed,
             ledger: Ledger) -> Candidate:
    if not _code(c, c.item, pack, cfg, pool_texts, pyq_texts, embed):
        return c
    c.item = checks.shuffle_options(c.item, cfg.seed)    # the LLM's order is never shown
    c.item["skill"] = pack.skill
    c.provenance = provenance(c.item, pack)
    with ThreadPoolExecutor(max_workers=max(cfg.max_workers, 6)) as ex:  # 2 phases + their votes
        fs = ex.submit(judge.solver_phase, model, pack, c.item, c.lane, ledger, cfg, 2, ex)
        fj = ex.submit(judge.judge_phase, model, pack, c.item, c.lane, ledger, cfg, ex) if c.lane != "reskin" else None
        sv = fs.result()
        jv = fj.result() if fj else None
    c.solver = sv.summary()
    if jv:
        c.verdicts = jv.summary()
        c.escalated = bool(jv.escalated)
    if sv.status != "pass":                          # no judge that has seen the key can overrule the solver
        c.status, c.stage, c.reasons = "rejected", "solver", [sv.reason]
        return c
    if jv is None or jv.status == "pass":
        return _accept(c, sv)
    if jv.status == "reject":
        c.status, c.stage, c.reasons = "rejected", "judge", [jv.reason]
        return c
    # one soft criterion (or more) failed: one targeted repair, aimed at the first
    crit = jv.soft_failed[0]
    fixed = generate.repair(model, pack, c.item, crit, jv.evidence(crit), ledger, cfg)
    c.repaired = True
    if fixed is None or not _code(c, fixed, pack, cfg, pool_texts, pyq_texts, embed):
        c.status, c.stage = "rejected", "repair"
        c.reasons = c.reasons or ["repair_failed"]
        return c
    fixed = checks.shuffle_options(fixed, cfg.seed)
    fixed["skill"] = pack.skill
    sv2 = judge.solver_phase(model, pack, fixed, "live", ledger, cfg, runs=1)
    c.solver["after_repair"] = sv2.summary()
    if sv2.status != "pass":
        c.status, c.stage, c.reasons = "rejected", "repair", ["repair_" + sv2.reason]
        return c
    c.item = fixed
    c.provenance = provenance(fixed, pack)
    return _accept(c, sv2)


def run_batch(model: Model, pack: ContextPack, *, lane: str, band: str, type_: str, want: int,
              cfg: QgenConfig = DEFAULT, pool_texts: Sequence[str] = (), pyq_texts: Sequence[str] = (),
              embed: Callable | None = None, max_calls: int = 4, framing: str = "") -> list[Candidate]:
    """Generate until `want` items are accepted or `max_calls` generate calls are spent. Every candidate comes back,
    rejected ones with their reason, so the caller can log them."""
    per = cfg.candidates_per_call_bank if lane == "bank" else cfg.candidates_per_call_live
    out: list[Candidate] = []
    texts = list(pool_texts)
    for _ in range(max_calls):
        if sum(c.status == "verified" for c in out) >= want:
            break
        gen_ledger = Ledger()
        raws = generate.generate(model, pack, type_=type_, band=band, n=per, ledger=gen_ledger, cfg=cfg,
                                 framing=framing)
        if not raws:
            c = Candidate(None, lane, pack.skill, band, type_, status="rejected", stage="generate",
                          reasons=["generate_failed"], usage=gen_ledger.totals())
            out.append(c)
            continue
        share = 1 / len(raws)
        for raw in raws:
            led = Ledger()
            for r in gen_ledger.replies:          # each candidate carries its share of the generate call
                led.add(_scaled(r, share))
            c = process(model, pack, raw, lane=lane, band=band, type_=type_, cfg=cfg, pool_texts=texts,
                        pyq_texts=pyq_texts, embed=embed, ledger=led)
            out.append(c)
            if c.status == "verified":
                texts.append(checks.item_text(c.item))
    return out


def _scaled(r, share: float):
    from dataclasses import replace

    return replace(r, input_tokens=int(r.input_tokens * share), output_tokens=int(r.output_tokens * share),
                   reasoning_tokens=int(r.reasoning_tokens * share), cost_usd=r.cost_usd * share)


def reskin(model: Model, pack: ContextPack, item: dict, framing: str, cfg: QgenConfig = DEFAULT) -> Candidate:
    """Personal re-skin of a verified item (plan §3.5): the key must not move; code checks plus two solver runs."""
    led = Ledger()
    new = generate.reskin(model, pack, item, framing, led, cfg)
    c = Candidate(None, "reskin", pack.skill, item.get("target_band", ""), item.get("type", ""))
    if new is None:
        c.status, c.stage, c.reasons, c.usage = "rejected", "generate", ["reskin_failed"], led.totals()
        return c
    if _key_changed(item, new):
        c.item, c.status, c.stage, c.reasons, c.usage = new, "rejected", "checks", ["reskin_moved_key"], led.totals()
        return c
    return process(model, pack, new, lane="reskin", band=c.band, type_=c.type, cfg=cfg, ledger=led)


def _key_changed(old: dict, new: dict) -> bool:
    if old.get("type") != new.get("type"):
        return True
    if old["type"] == "numeric":
        a, b = old["key"].get("value"), (new.get("key") or {}).get("value")
        return not (isinstance(b, (int, float)) and checks.close(float(a), float(b), old["key"].get("tolerance")))
    ok, nk = [o for o in old.get("options") or [] if o["is_key"]], [o for o in new.get("options") or [] if o.get("is_key")]
    return len(ok) != len(nk) or len(old.get("options") or []) != len(new.get("options") or [])

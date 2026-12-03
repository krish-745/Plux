"""The LLM's writing roles: generate, repair (one targeted fix), re-skin (surface only). Code checks everything after."""

from __future__ import annotations

import json

from app.qgen import prompts
from app.qgen.config import DEFAULT, QgenConfig
from app.qgen.context import ContextPack
from app.qgen.model import Ledger, Model
from app.qgen.schema import CRITERIA, GENERATE, REPAIR


def user_prompt(pack: ContextPack, tail: str) -> str:
    """[context pack] [role tail]: the pack is the second half of the shared prefix."""
    return pack.text() + "\n\n" + tail


def generate(model: Model, pack: ContextPack, *, type_: str, band: str, n: int, ledger: Ledger,
             cfg: QgenConfig = DEFAULT, framing: str = "") -> list[dict]:
    ex = ""
    if pack.exemplars:
        ex = prompts.EXEMPLARS.format(items="\n".join(f"- {e[:600]}" for e in pack.exemplars))
    tail = prompts.GENERATE.format(
        n=n, skill=pack.skill, skill_name=pack.skill_name, type=type_, band=band, exemplars=ex,
        outcome=f"Learning outcome: {pack.outcome}\n" if pack.outcome else "",
        framing=f"Frame it for a student whose goal is: {framing}\n" if framing else "")
    r = ledger.add(model.ask("generate", system=prompts.STATIC, user=user_prompt(pack, tail), schema=GENERATE,
                             name="qgen_items", effort=cfg.effort_generate))
    if not r.ok or not r.parsed:
        return []
    items = r.parsed.get("items") or []
    return [i for i in items if isinstance(i, dict)][:n]


def repair(model: Model, pack: ContextPack, item: dict, criterion: str, evidence: str, ledger: Ledger,
           cfg: QgenConfig = DEFAULT) -> dict | None:
    tail = prompts.REPAIR.format(criterion=criterion, definition=CRITERIA[criterion], evidence=evidence[:600],
                                 item=json.dumps(item, ensure_ascii=False))
    r = ledger.add(model.ask("repair", system=prompts.STATIC, user=user_prompt(pack, tail), schema=REPAIR,
                             name="qgen_repair", effort=cfg.effort_repair))
    if not r.ok or not r.parsed or not isinstance(r.parsed.get("item"), dict):
        return None
    return r.parsed["item"]


def reskin(model: Model, pack: ContextPack, item: dict, framing: str, ledger: Ledger,
           cfg: QgenConfig = DEFAULT) -> dict | None:
    tail = prompts.RESKIN.format(framing=framing[:200], item=json.dumps(item, ensure_ascii=False))
    r = ledger.add(model.ask("reskin", system=prompts.STATIC, user=user_prompt(pack, tail), schema=GENERATE,
                             name="qgen_items", effort=cfg.effort_generate))
    items = (r.parsed or {}).get("items") if r.ok else None
    return items[0] if items and isinstance(items[0], dict) else None

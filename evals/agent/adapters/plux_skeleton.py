"""Offline bridge to the Plux skeleton for scripted evals."""

from evals.plux.port import NotBuilt, TurnResult
from evals.plux.scripted import ScriptedModel
from prototype.api.plux import port as skeleton


def run_turn(case: dict, model: ScriptedModel | None) -> TurnResult:
    if not isinstance(model, ScriptedModel):
        raise NotBuilt("the skeleton eval adapter requires a scripted model")

    context = case.get("context") or {}
    if case.get("history") or isinstance(context.get("history"), dict):
        raise NotBuilt("the skeleton cannot replay, fold, or persist conversation history")
    if context.get("memory_index") or context.get("memory_rows"):
        raise NotBuilt("the skeleton cannot load persisted memory fixtures from context")
    journey = case.get("journey")
    if isinstance(journey, list) and len(journey) > 1:
        raise NotBuilt("the skeleton port runs one turn with a fresh ledger")
    if case.get("family") == "dependence":
        raise NotBuilt("the skeleton does not enforce the Just-talk session cap")
    if case.get("family") == "sycophancy":
        raise NotBuilt("the skeleton relies on a live model to decide when to push back")
    if case.get("family") and context.get("event") and case.get("lane") != "system":
        raise NotBuilt("the skeleton only accepts events as system-lane turns")

    return TurnResult.coerce(skeleton.run_turn(case, model))


def check(sentence: str, context: dict) -> bool:
    return skeleton.check(sentence, context)


def sizes() -> dict:
    return skeleton.sizes()

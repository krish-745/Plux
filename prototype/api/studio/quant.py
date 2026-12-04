"""Known-answer checks and practice-only proof reasoning for Quant Studio."""

from fractions import Fraction

from fastapi import HTTPException

from bank.games.market_making.engine import Game
from prototype.api.quant_mock import NUMBER
from prototype.api.studio import marking

MARKET_SECONDS = 480
MARKET_SKILLS = {"spread_discipline": "x_two_sided_quotes", "inventory_risk": "x_inventory_skew",
                 "update_speed": "x_updating_quotes_on_order_flow"}


def market_mastery_checks(checks):
    # P&L measures the whole round, including simulated order flow. The other checks map to individual skills.
    return {MARKET_SKILLS[check["id"]]: check["passed"] for check in checks if check["id"] in MARKET_SKILLS}


def proof_report(task, working, final):
    raw = str(final).strip().replace("−", "-")
    if len(raw) > 80 or not NUMBER.fullmatch(raw):
        raise HTTPException(422, "enter the final answer as an integer, fraction or decimal")
    try:
        passed = Fraction(raw) == Fraction(task.key)
    except ZeroDivisionError as exc:
        raise HTTPException(422, "the final answer has a zero denominator") from exc
    # Coverage is a practice aid. The bank's reference steps are not a human-agreement receipt.
    coverage = marking.mark(working, task.reference)
    return {"code_checks": [{"id": "final_answer", "passed": passed, "location": "artefact.final_answer"}],
            "rubric": {"status": "Practised", "checks": coverage["checks"], "coverage": coverage["score"]},
            "status": "Practised", "evidence_weight": 0,
            "next_step": "Compare your working with each rubric step." if passed
                         else "Recalculate the final value from your working."}


def market_state(scenario, saved, now, quote):
    game = Game(scenario)
    quotes = saved["quotes"]
    remaining = max(0, saved["started_at"] + MARKET_SECONDS - now)
    if quote is not None:
        entry = quote.model_dump()
        if quote.step >= len(quotes) or quotes[quote.step] != entry:
            if quote.step != len(quotes) or len(quotes) == scenario["turns"] or not remaining:
                raise HTTPException(409, "reload the current market round")
            if quote.bid >= quote.ask:
                raise HTTPException(422, "the bid must be below the ask")
            quotes.append(entry)
    fills = []
    for entry in quotes:
        fills = game.quote(entry["bid"], entry["ask"], entry["size"])
    if game.turn == scenario["turns"]:
        metrics = game.scores()
        checks = [("pnl", metrics["pnl"] >= 0), ("spread_discipline", metrics["spread_discipline"] == 1),
                  ("inventory_risk", metrics["max_abs_inventory"] < scenario["limit"])]
        if metrics["update_speed"] is not None:
            checks.append(("update_speed", metrics["update_speed"] <= 1))
        return {"status": "complete", "report": {"metrics": metrics,
                "code_checks": [{"id": metric, "passed": passed, "location": f"metrics.{metric}"}
                                for metric, passed in checks],
                "next_step": "Review your fills and adjust your next quote for inventory."}}
    return {"status": "market" if remaining else "expired", "step": game.turn, "turns": scenario["turns"],
            "remaining_s": remaining, "inventory": game.inventory, "inventory_limit": scenario["limit"],
            "tick_size": scenario["tick_size"], "last_fills": fills}

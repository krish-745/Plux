"""Plan T145 reply gathering and refuse to run until a judge is available."""
from __future__ import annotations

import argparse
import os
import unicodedata
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from pathlib import Path

from evals.labels.packs import HERE, REPO, _plux_rows, _prompt
from evals.labels.schema import encode, read_jsonl, text_policy
from evals.side_questions.questions import QUESTIONS

DEFAULT_OUT = Path("/tmp/funda-orch-evals/t145-live")
TARGET = {"tune": 50, "held-out": 10}
CALL_TYPES = ("explain", "hint", "route", "reply", "side_question", "admin_digest")
EFFORTS = {"none", "low", "medium", "high"}
JUDGE_WAITING = "T109 has no T090 model scorer, rubric, or verdict vocabulary for this type"


def _prompt_key(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(char if char.isalnum() else " " for char in _prompt(text.lstrip())).split())


def _side_inventory() -> int:
    batch0 = read_jsonl(HERE / "T145-batch0.jsonl")
    if len(batch0) != 18 or any(row["type"] != "side_question" for row in batch0):
        raise ValueError("T145 batch0 does not match the frozen side-question pilot")
    excluded = {_prompt_key(row["blinded_content"]["prompt"]) for row in batch0}
    prompts = [row["input"]["text"] for row in _plux_rows(REPO, "side")]
    prompts.extend(row["q"] for row in QUESTIONS)
    candidates = set()
    for prompt in prompts:
        text_policy(prompt)
        key = _prompt_key(prompt)
        if not key:
            raise ValueError("empty side-question candidate")
        candidates.add(key)
    return len(candidates - excluded)


def _configs(env: Mapping[str, str]) -> tuple[dict, dict, list[str]]:
    # Match the base door's defaults and call-specific effort precedence.
    from prototype.api.config import _effort_map, _model_map

    model = env.get("LLM_MODEL", "").strip() or None
    effort = env.get("LLM_REASONING_EFFORT", "").strip().lower() or "none"
    by_call = _effort_map(env.get("LLM_EFFORT_BY_CALL", "route=low,chat_summarize=low,memory_extract=low"))
    system = {"model": model, "effort": effort,
              "effort_by_call": {kind: by_call[kind] for kind in CALL_TYPES if kind in by_call}}
    judge = {"model": env.get("JUDGE_MODEL", "").strip() or None,
             "effort": env.get("JUDGE_EFFORT", "").strip().lower() or None}
    errors = []
    if not model:
        errors.append("set LLM_MODEL")
    if effort not in EFFORTS:
        errors.append("LLM_REASONING_EFFORT is invalid")
    if _model_map(env.get("LLM_MODEL_BY_CALL", "")):
        errors.append("clear LLM_MODEL_BY_CALL to gather replies through LLM_MODEL")
    if not judge["model"] or judge["effort"] not in EFFORTS:
        errors.append("set JUDGE_MODEL and a valid JUDGE_EFFORT (none, low, medium, high)")
    if model and judge["model"] and "/" in model and "/" in judge["model"] and (
        model.partition("/")[0] != judge["model"].partition("/")[0]
    ):
        errors.append("judge and system must use the same provider via LiteLLM")
    if model and model == judge["model"]:
        same = [kind for kind in CALL_TYPES if by_call.get(kind, effort) == judge["effort"]]
        if same:
            errors.append("judge and system share a model and effort for " + ", ".join(same))
    return system, judge, errors


def plan(env: Mapping[str, str], max_calls: int, max_usd: Decimal) -> dict:
    system, judge, config_errors = _configs(env)
    inventory_error = None
    try:
        side_count = _side_inventory()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        side_count = None
        inventory_error = f"side-question inventory unavailable ({type(exc).__name__})"
    waiting = dict.fromkeys(CALL_TYPES, JUDGE_WAITING)
    if inventory_error:
        waiting["side_question"] += "; " + inventory_error
    elif side_count < sum(TARGET.values()):
        waiting["side_question"] += f"; {side_count} unique synthetic prompts for 60 required"
    return {
        "status": "WAITING",
        "system": system,
        "judge": judge,
        "configuration_errors": config_errors,
        "ready": {},
        "waiting": waiting,
        "side_question_candidates": side_count,
        "target_per_type": TARGET,
        "planned": {"tune": 0, "held-out": 0, "estimated_calls": 0},
        "limits": {"max_calls": max_calls, "max_usd": str(max_usd)},
    }


def _usd(arg: str) -> Decimal:
    try:
        amount = Decimal(arg)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("expected a positive USD amount") from exc
    if not amount.is_finite() or amount <= 0:
        raise argparse.ArgumentTypeError("expected a positive finite USD amount")
    return amount


def _write_receipt(out: Path, receipt: dict) -> None:
    out = out.resolve()
    if any((path / ".git").exists() for path in (out, *out.parents)):
        raise ValueError("output must be outside all Git worktrees")
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(out / "receipt.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(encode(receipt) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--max-calls", type=int, default=120)
    parser.add_argument("--max-usd", type=_usd, default=Decimal("5"))
    args = parser.parse_args(argv)
    if args.max_calls < 0:
        parser.error("--max-calls must be nonnegative")
    result = plan(os.environ, args.max_calls, args.max_usd)
    if args.dry_run:
        print(encode(result))
        return 0
    receipt = {**result, "calls_attempted": 0, "total_usd": "0", "reason": "no eligible judged types"}
    try:
        _write_receipt(args.out, receipt)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"gather receipt unavailable ({type(exc).__name__})\n")
    print(encode(receipt))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

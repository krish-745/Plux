"""Experiment harness: real `scene` calls through the door for a set of cards, per model, with a hard call cap.

    python -m prototype.api.board.gen.harness --models openrouter/openai/gpt-5.6-terra,openrouter/openai/gpt-5.4-mini \
        --skills bst_search_insert,bfs --max-calls 40 --out /tmp/results.json

Models are switched only through LLM_MODEL_BY_CALL (scene=<model>) and the allowed list (LLM_MODELS), never in
code (LLM-RULES). Tokens, cost and call latency are read back from the door's call log (llm_calls) by call id;
first command / first beat / scene time are the pipeline's own clocks from the moment the call starts. Each run
uses a fresh seed so neither cache answers; a second pass replays from the scene cache with no model call.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
from pathlib import Path


def _use_model(model: str) -> None:
    from prototype.api import llm

    allowed = [m for m in (os.environ.get("LLM_MODELS") or "").split(",") if m]
    if model not in allowed and model != os.environ.get("LLM_MODEL"):
        os.environ["LLM_MODELS"] = ",".join([*allowed, model])
    os.environ["LLM_MODEL_BY_CALL"] = f"scene={model}"
    llm._llm = None  # the door reads settings when it is built
    llm.get_llm().door.store.recent_calls(1)  # warm: build the door, import LiteLLM, open the store (a live server has)


def _log_rows(ids: list[int]) -> dict[int, dict]:
    from prototype.api.llm import get_llm

    rows = get_llm().door.store.recent_calls(200)
    return {r["id"]: r for r in rows if r["id"] in ids}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--skills", required=True)
    ap.add_argument("--max-calls", type=int, default=40)
    ap.add_argument("--seed", type=int, default=int(time.time()) % 100_000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache-dir", default=None)
    args = ap.parse_args()

    from prototype.api.board.gen import prompt
    from prototype.api.board.gen.cache import SceneCache
    from prototype.api.board.gen.generator import SceneRun

    cards = prompt.cards()
    out: list[dict] = []
    calls_used = 0
    for mi, model in enumerate(args.models.split(",")):
        _use_model(model)
        cache = SceneCache(Path(args.cache_dir) / f"m{mi}" if args.cache_dir else None)
        for si, skill in enumerate(args.skills.split(",")):
            if calls_used + 1 + 3 > args.max_calls:  # a scene can cost 1 stream + up to 3 repairs
                print(f"stop: call cap ({calls_used} used)")
                break
            card = cards[skill]
            run = SceneRun(card, seed=args.seed + si, cache=cache)
            events, t0 = [], time.monotonic()
            for ev in run.events():
                events.append({"type": ev["type"], "t_ms": int((time.monotonic() - t0) * 1000)})
            s = run.stats
            real = [c for c in s.calls if c and not c.get("cached") and not c.get("fake")]
            calls_used += len(real)
            ids = [c["call_id"] for c in s.calls if c and c.get("call_id")]
            log = _log_rows(ids)
            row = {
                "model": model, "skill": skill, "family": card.family, "mode": s.mode, "source": s.source,
                "complete": s.complete, "first_try_pass": s.first_try_pass, "first_piece_ms": s.first_piece_ms,
                "first_command_ms": s.first_command_ms,
                "first_beat_ms": s.first_beat_ms, "total_ms": s.total_ms, "lines": s.lines,
                "commands_ok": s.commands_ok, "rejected": s.rejected, "dropped": s.dropped, "repairs": s.repairs,
                "repairs_ok": s.repairs_ok, "fallback": s.fallback,
                "beats": sum(1 for e in events if e["type"] == "beat"),
                "calls": [{k: log.get(i, {}).get(k) for k in ("id", "call_type", "model", "latency_ms", "input_tokens",
                                                              "output_tokens", "reasoning_tokens", "cost_usd",
                                                              "cached", "error", "finish_reason")} for i in ids],
                "draft": run.draft,
            }
            out.append(row)
            print(json.dumps({k: row[k] for k in ("model", "skill", "source", "complete", "first_try_pass",
                                                  "first_beat_ms", "total_ms", "repairs", "fallback")}))
            # replay from the scene cache: no model call
            if run.stats.complete and run.stats.source == "model":
                again = SceneRun(card, seed=args.seed + si, cache=cache)
                list(again.events())
                row["cache_replay_first_beat_ms"] = again.stats.first_beat_ms
                row["cache_replay_source"] = again.stats.source
            Path(args.out).write_text(json.dumps(out, indent=1, default=str))
    summary(out)


def summary(rows: list[dict]) -> None:
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r["model"], []).append(r)
    for model, rs in by.items():
        fb = [r["first_beat_ms"] for r in rs if r["source"] == "model" and r["first_beat_ms"] is not None]
        cost = [sum(c["cost_usd"] or 0 for c in r["calls"]) for r in rs]
        print(model, "n", len(rs), "first_beat_p50", statistics.median(fb) if fb else None,
              "pass", sum(r["first_try_pass"] for r in rs), "/", len(rs),
              "cost/scene", round(statistics.mean(cost), 5) if cost else None)


if __name__ == "__main__":
    main()

"""Basic P1 eval (P1-BRIEF §3): a few cards through the live hybrid scene on the real model.

    python -m prototype.api.board.gen.eval_hybrid --skills a,b,c --max-calls 18 --out /tmp/eval.json

Per scene: lints passed (whole scene complete from the model; first try = no line rejected), rendered (every beat
compiled and every compose laid out on the server), layout overlaps in what was sent (must be 0), first beat time
(code) and the time until the model's first beat joined. Tokens and cost come from the door's call log rows.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def overlaps(events: list[dict]) -> int:
    n = 0
    for ev in events:
        cmds = ev["beat"]["commands"] if ev["type"] == "beat" else []
        for c in cmds:
            boxes = (c.get("layout") or {}).get("boxes", [])
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    if a["x"] < b["x"] + b["w"] - .5 and b["x"] < a["x"] + a["w"] - .5 and \
                            a["y"] < b["y"] + b["h"] - .5 and b["y"] < a["y"] + a["h"] - .5:
                        n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills", required=True)
    ap.add_argument("--max-calls", type=int, default=18)
    ap.add_argument("--seed", type=int, default=int(time.time()) % 100_000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from prototype.api.board.gen import hybrid, prompt
    from prototype.api.board.gen.cache import SceneCache
    from prototype.api.llm import get_llm

    get_llm().door.store.recent_calls(1)  # warm the door, as a running server has it
    cards, rows, used = prompt.cards(), [], 0
    for i, skill in enumerate(args.skills.split(",")):
        if used + 4 > args.max_calls:
            print(f"stop: call cap ({used} used)")
            break
        stats: dict = {}
        t0 = time.monotonic()
        events = list(hybrid.hybrid_events(cards[skill], cache=SceneCache(None), seed=args.seed + i, stats=stats))
        run = stats["run"]
        used += sum(1 for c in run.calls if c and not c.get("cached"))
        composes = sum(1 for e in events if e["type"] == "beat" for c in e["beat"]["commands"] if c.get("layout"))
        row = {
            "skill": skill, "family": cards[skill].family, "opener": events[0].get("opener"),
            "source": stats["source"], "complete": stats["complete"], "model_complete": run.complete,
            "first_try": run.first_try_pass and run.complete, "rejected": run.rejected, "repairs": run.repairs,
            "fallback": run.fallback,
            "rendered": all(e["type"] != "error" for e in events), "composes_sent": composes,
            "overlaps": overlaps(events), "first_beat_ms": stats["first_beat_ms"],
            "model_join_ms": stats["model_join_ms"], "total_ms": int((time.monotonic() - t0) * 1000),
            "beats": sum(e["type"] == "beat" for e in events),
            "cost_usd": round(sum((c.get("cost_usd") or 0) for c in run.calls), 5),
            "tokens_out": sum((c.get("output_tokens") or 0) for c in run.calls), "calls": run.calls,
            "events": events,
        }
        rows.append(row)
        print(json.dumps({k: row[k] for k in ("skill", "opener", "source", "complete", "first_try", "composes_sent",
                                              "overlaps", "first_beat_ms", "model_join_ms", "repairs", "cost_usd")}))
        Path(args.out).write_text(json.dumps(rows, indent=1, default=str))


if __name__ == "__main__":
    main()

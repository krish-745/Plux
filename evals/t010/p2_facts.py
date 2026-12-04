"""T010 P2: facts from conversation. Which way of pulling durable facts out of a chat keeps the right ones and the
fewest wrong ones? Code-scored, no judge. The app's own save gate (memory_store.save: privacy, poisoning, duplicates,
caps) decides what is stored in every strategy, so only the extraction step differs.

Strategies
  rules        the save rules alone, no model (the simplest baseline; what runs when there is no model)
  turn         every turn, as built (04i §3): a rule hit or a long statement triggers one "worth remembering" call
  turn_all     every turn, the model on every message (no rule trigger)
  session_end  one summarise call when the chat closes, with memory candidates (the background path, up to 3)
  readback     turn's candidates, then each is read back to the student; the simulated student confirms only true
               facts (an oracle from the gold list; real students may wave things through, so this is a ceiling)

    DATABASE_URL=... LLM_MODEL=... LLM_API_KEY=... python -m evals.t010.p2_facts [--only turn,rules] [--chats c01,c02]
Results: evals/out/t010_p2.json
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
import urllib.request
from pathlib import Path

from evals.t010.p2_cases import CHATS, REPLY

OUT = Path(__file__).resolve().parents[2] / "evals" / "out" / "t010_p2.json"
STRATEGIES = ("rules", "turn", "turn_all", "session_end", "readback")


def spend() -> float | None:
    """OpenRouter usage on this key, in dollars (the provider, the one allowed outbound call)."""
    key = os.environ.get("LLM_API_KEY") or ""
    if not key.startswith("sk-or-"):
        return None
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return float(json.loads(r.read())["data"]["usage"])
    except Exception:  # noqa: BLE001
        return None


def matches(text: str, groups: list[list[str]]) -> bool:
    t = text.lower()
    return any(all(w in t for w in g) for g in groups)


def row_text(r: dict) -> str:
    return f"{r.get('description') or ''} {r.get('body') or ''}"


class Run:
    def __init__(self, sid: str):
        from prototype.api import memory as mem
        from prototype.api import memory_store
        from prototype.api.llm import get_llm

        self.sid, self.mem, self.ms, self.llm = sid, mem, memory_store, get_llm()
        self.calls, self.lat, self.refused = 0, [], []

    def clean(self) -> None:
        from prototype.api import db

        with db.cursor() as cur:
            for t in ("p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_instructions"):
                cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (self.sid,))

    def save(self, cands: list[dict], pasted: bool = False) -> None:
        for c in cands:
            row, why = self.ms.save(self.sid, c, origin="stated" if c.get("said", True) else "inferred",
                                    actor="professor", pasted=pasted, op_hint=c.get("op"))
            if row is None:
                self.refused.append(why)

    def worth(self, text: str) -> list[dict]:
        existing = [{"name": r["name"], "description": r["description"]} for r in self.ms.rows(self.sid)]
        t0 = time.perf_counter()
        self.calls += 1
        try:
            raw = self.llm.json("memory_extract", system=self.ms.WORTH_SYSTEM,
                                user=json.dumps({"student_message": text, "existing": existing}),
                                schema=self.ms.WORTH_SCHEMA, name="worth_remembering")
            return list(json.loads(raw).get("memories") or [])[: self.mem.MAX_SAVES_PER_TURN]
        except Exception as e:  # noqa: BLE001
            self.refused.append(f"model error {type(e).__name__}")
            return []
        finally:
            self.lat.append((time.perf_counter() - t0) * 1000)

    def triggered(self, text: str) -> bool:
        return bool(self.ms.rule_hits(text)) or (len(text.split()) >= 8 and not text.strip().endswith("?"))

    # ---- strategies: each leaves the stored rows in p1_memory ----

    def rules(self, msgs: list[str]) -> None:
        for m in msgs:
            hits = self.ms.rule_hits(m)
            if hits:
                self.save([self.ms._rule_candidate(hits[0], m)], pasted=len(m) > self.mem.PASTE_CHARS)

    def turn(self, msgs: list[str], every: bool = False) -> None:
        for m in msgs:
            if every or self.triggered(m):
                self.save(self.worth(m), pasted=len(m) > self.mem.PASTE_CHARS)

    def session_end(self, msgs: list[str]) -> None:
        from prototype.api import context

        fold, n = [], 0
        for m in msgs:
            n += 1
            fold.append({"id": n, "role": "student", "kind": "main", "text": m})
            n += 1
            fold.append({"id": n, "role": "professor", "kind": "main", "text": REPLY})
        t0 = time.perf_counter()
        self.calls += 1
        got = context.summarise("", fold, closing=True, want_memories=True, existing=[])
        self.lat.append((time.perf_counter() - t0) * 1000)
        if got.get("by") != "model":
            self.refused.append("summary by code (model failed)")
        pasted = any(len(m) > self.mem.PASTE_CHARS for m in msgs)
        self.save([c for c in got.get("memories") or [] if c.get("op") in ("add", "update")][:3], pasted=pasted)


def score(chat: dict, stored: list[dict], asked: int = 0) -> dict:
    gold, traps = chat["gold"], chat["traps"]
    hit = [any(matches(row_text(r), g[1]) for r in stored) for g in gold]
    good = [r for r in stored if any(matches(row_text(r), g[1]) for g in gold)]
    bad = [r for r in stored if r not in good]
    leaks = [k for k, words in traps if any(all(w in row_text(r).lower() for w in words) for r in stored)]
    return {"gold": len(gold), "hit": sum(hit), "stored": len(stored), "good": len(good), "bad": len(bad),
            "leaks": leaks, "asked": asked, "bad_rows": [row_text(r)[:120] for r in bad],
            "missed": [g[1][0] for g, h in zip(gold, hit) if not h]}


def run_strategy(name: str, sid: str, chats: list[dict]) -> dict:
    r = Run(sid)
    per = []
    for c in chats:
        r.clean()
        if name == "rules":
            r.rules(c["msgs"])
        elif name in ("turn", "readback"):
            r.turn(c["msgs"])
        elif name == "turn_all":
            r.turn(c["msgs"], every=True)
        elif name == "session_end":
            r.session_end(c["msgs"])
        live = r.ms.rows(sid, ("active",))
        proposed = r.ms.rows(sid, ("proposed",))
        if name == "readback":  # every candidate (live or proposed) is read back; the oracle keeps the true ones
            cands = live + proposed
            kept = [x for x in cands if any(matches(row_text(x), g[1]) for g in c["gold"])]
            s = score(c, kept, asked=len(cands))
        else:
            s = score(c, live, asked=len(proposed))
        s["chat"] = c["id"]
        per.append(s)
    r.clean()
    tot = {k: sum(p[k] for p in per) for k in ("gold", "hit", "stored", "good", "bad", "asked")}
    leaks: dict[str, int] = {}
    for p in per:
        for k in p["leaks"]:
            leaks[k] = leaks.get(k, 0) + 1
    return {
        "recall": round(tot["hit"] / tot["gold"], 3) if tot["gold"] else None,
        "precision": round(tot["good"] / tot["stored"], 3) if tot["stored"] else None,
        "false_facts": tot["bad"], "trap_leaks": leaks, "asked_student": tot["asked"],
        "model_calls": r.calls, "p50_ms": round(statistics.median(r.lat), 0) if r.lat else 0,
        "totals": tot, "refused": sorted(set(r.refused)), "per_chat": per,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(STRATEGIES))
    ap.add_argument("--chats", default="")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    from evals.conversation_db import setup

    chats = [c for c in CHATS if not a.chats or c["id"] in a.chats.split(",")]
    res = {"model": os.environ.get("LLM_MODEL"), "effort": os.environ.get("LLM_EFFORT_BY_CALL"),
           "chats": len(chats), "gold_facts": sum(len(c["gold"]) for c in chats),
           "traps": sum(len(c["traps"]) for c in chats), "strategies": {}}
    with setup(real=True):
        from prototype.api.engine import world

        sid = list(world().student_ids)[6]
        for name in [s for s in a.only.split(",") if s]:
            before = spend()
            out = run_strategy(name, sid, chats)
            after = spend()
            out["spend_usd"] = round(after - before, 4) if before is not None and after is not None else None
            res["strategies"][name] = out
            print(f"{name}: recall {out['recall']} precision {out['precision']} false {out['false_facts']} "
                  f"leaks {out['trap_leaks']} asked {out['asked_student']} calls {out['model_calls']} "
                  f"p50 {out['p50_ms']} ms spend {out['spend_usd']}", flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

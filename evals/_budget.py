"""Spend guard for live evals: stop before the LiteLLM bill passes a cap.

Live runners call `guard.check()` before each row. Spend is the sum of `cost_usd` over real calls (fake=0, cached=0)
in this run's model-door log (`$P1_DATA_DIR/llm.sqlite3`), plus every earlier run recorded in the ledger
(`evals/out/spend.json`, gitignored). `guard.close()` adds this run to the ledger.

    EVAL_BUDGET_USD   total cap across all runs (default 0.80)
    EVAL_PASS_USD     cap for this run only (optional)

A call with no cost reported counts as EVAL_UNPRICED_USD (default 0.005), so an unpriced model can't slip past the cap.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "evals" / "out" / "spend.json"


class BudgetExceeded(RuntimeError):
    pass


def _ledger() -> list[dict]:
    if LEDGER.exists():
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    return []


def spent_before() -> float:
    return round(sum(r.get("usd", 0.0) for r in _ledger()), 6)


class Guard:
    def __init__(self, name: str, data_dir: str | os.PathLike | None = None) -> None:
        self.name = name
        self.started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.data_dir = Path(data_dir or os.environ.get("P1_DATA_DIR", ROOT / "prototype" / "data"))
        self.total_cap = float(os.environ.get("EVAL_BUDGET_USD", "0.80"))
        self.pass_cap = float(os.environ["EVAL_PASS_USD"]) if os.environ.get("EVAL_PASS_USD") else None
        self.unpriced = float(os.environ.get("EVAL_UNPRICED_USD", "0.005"))
        self.before = spent_before()

    def run_stats(self) -> dict:
        db = self.data_dir / "llm.sqlite3"
        if not db.exists():
            return {"usd": 0.0, "real": 0, "ok": 0, "cached": 0, "fake": 0, "errors": 0}
        con = sqlite3.connect(db)
        try:
            rows = con.execute(
                "SELECT cost_usd, ok, cached, fake FROM llm_calls WHERE created_at >= ?", (self.started,)
            ).fetchall()
        finally:
            con.close()
        real = [r for r in rows if not r[2] and not r[3]]
        usd = sum((r[0] if r[0] is not None else self.unpriced) for r in real)
        return {
            "usd": round(usd, 6),
            "real": len(real),
            "ok": sum(1 for r in real if r[1]),
            "cached": sum(1 for r in rows if r[2]),
            "fake": sum(1 for r in rows if r[3]),
            "errors": sum(1 for r in real if not r[1]),
        }

    def check(self) -> dict:
        s = self.run_stats()
        if self.before + s["usd"] >= self.total_cap:
            raise BudgetExceeded(f"{self.name}: total ${self.before + s['usd']:.4f} reached cap ${self.total_cap:.2f}")
        if self.pass_cap is not None and s["usd"] >= self.pass_cap:
            raise BudgetExceeded(f"{self.name}: pass ${s['usd']:.4f} reached pass cap ${self.pass_cap:.2f}")
        return s

    def close(self) -> dict:
        s = self.run_stats()
        if s["real"]:
            rows = _ledger()
            rows.append({"run": self.name, "started": self.started, **s})
            LEDGER.parent.mkdir(parents=True, exist_ok=True)
            LEDGER.write_text(json.dumps(rows, indent=1), encoding="utf-8")
        return {**s, "total_usd": round(self.before + s["usd"], 6)}

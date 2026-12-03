"""The nightly starting-guess fit (ONBOARDING.md 4.6). Run as a job, never per answer:

    python -m experiments.prototype_2.prior_fit          # needs DATABASE_URL

1. Every student's first real answer on each skill (the first counted answer while the skill was still new) is the
   test: how well did the starting guess predict it? The prediction averages the 3PL over the starting fog, with
   forgetting worked in (prior.p_first_right). The score is the weighted log loss.
2. Students are split by a stable hash: most fit, the rest are held out.
3. A coordinate search over the starting-guess settings, replaying the fit group under each candidate.
4. The fit goes live (a new active p2_config version, never an edit) only if it beats the active settings on the
   held-out group by at least prior_fit_min_gain. Below prior_fit_min_first first answers it does nothing.
Each event keeps the config version it was logged with, so earlier answers replay exactly as before.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import replace

import psycopg

from experiments.prototype_2 import memory, prior, store
from experiments.prototype_2.engine import ReplayCache, replay

# (name, kind, lower, upper): "scale" steps multiply, "shift" steps add
PARAMS = (
    ("mu_pop", "shift", -2.0, 2.0),
    ("sigma_pop", "scale", 0.3, 2.0),
    ("rho_grade", "scale", 0.0, 0.95),
    ("rho_pre_down", "scale", 0.0, 0.95),
    ("rho_pre_up", "scale", 0.0, 0.95),
    ("rho_self_area", "scale", 0.0, 0.95),
    ("rho_self_all", "scale", 0.0, 0.95),
    ("rho_spread_up", "scale", 0.0, 0.95),
    ("rho_spread_down", "scale", 0.0, 0.95),
    ("course_memory_mult", "scale", 0.1, 50.0),
)


def held_out(student_id: str, share: float) -> bool:
    h = int(hashlib.sha256(f"prior|{student_id}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return h < share


def students(conn: psycopg.Connection) -> list[str]:
    return [r[0] for r in conn.execute("SELECT DISTINCT student_id FROM p2_answer_log ORDER BY 1").fetchall()]


_CACHE: dict[int, ReplayCache] = {}


def first_answers(conn: psycopg.Connection, sids: list[str], overrides: dict) -> list[tuple[float, float, float]]:
    """(predicted chance right, y, weight) for every first counted answer on a skill, replayed under `overrides`."""
    cache = _CACHE.setdefault(id(conn), ReplayCache(conn))
    out = []
    for sid in sids:
        rows: list[dict] = []
        replay(conn, sid, overrides, rows, cache)
        for r in rows:
            if r["kind"] != "answer" or not r["independent_recall"] or r["status_before"] != "new":
                continue
            v = memory.var_eff(r["var_before"], r["recall_before"], r["cfg"])
            out.append((prior.p_first_right(r["theta_before"], v, r["a"], r["b"], r["c"]), r["y"], r["weight"]))
    return out


def log_loss(pts: list[tuple[float, float, float]]) -> float:
    eps = 1e-6
    total = sum(w for _, _, w in pts)
    return sum(-w * (y * math.log(max(p, eps)) + (1 - y) * math.log(max(1 - p, eps))) for p, y, w in pts) / total


def _tied(values: dict) -> dict:
    """The fog ceiling follows sigma_pop (ONBOARDING.md 4.2)."""
    return {**values, "var_max": values["sigma_pop"] ** 2}


def search(conn: psycopg.Connection, sids: list[str], start: dict, passes: int = 2) -> tuple[dict, float]:
    best = dict(start)
    best_loss = log_loss(first_answers(conn, sids, _tied(best)))
    for _ in range(passes):
        for name, kind, lo, hi in PARAMS:
            for step in ((-0.25, 0.25) if kind == "shift" else (0.75, 1.33)):
                cand = dict(best)
                x = best[name] + step if kind == "shift" else best[name] * step
                if kind == "scale" and best[name] == 0.0:
                    x = 0.1
                cand[name] = min(hi, max(lo, x))
                if cand[name] == best[name]:
                    continue
                loss = log_loss(first_answers(conn, sids, _tied(cand)))
                if loss < best_loss - 1e-9:
                    best, best_loss = cand, loss
    return best, best_loss


def fit(conn: psycopg.Connection) -> dict:
    store.migrate(conn)
    _CACHE.pop(id(conn), None)  # a fresh graph and fresh versions for every run
    version, cfg = store.active_config(conn)
    sids = students(conn)
    n = len(first_answers(conn, sids, {}))
    if n < cfg.prior_fit_min_first:
        return {"action": "skipped", "first_answers": n, "needed": cfg.prior_fit_min_first}
    fit_s = [s for s in sids if not held_out(s, cfg.prior_fit_held_out_share)]
    test_s = [s for s in sids if held_out(s, cfg.prior_fit_held_out_share)]
    if not fit_s or not test_s:
        return {"action": "skipped", "first_answers": n, "reason": "need students in both the fit and held-out groups"}
    start = {name: getattr(cfg, name) for name, *_ in PARAMS}
    best, fit_loss = search(conn, fit_s, start)
    before = log_loss(first_answers(conn, test_s, _tied(start)))
    after = log_loss(first_answers(conn, test_s, _tied(best)))
    result = {"first_answers": n, "from_version": version, "held_out_before": round(before, 6),
              "held_out_after": round(after, 6), "fit_loss": round(fit_loss, 6),
              "changes": {k: (start[k], best[k]) for k in best if best[k] != start[k]}}
    if before - after >= cfg.prior_fit_min_gain and result["changes"]:
        new = replace(cfg, **_tied(best))
        result["new_version"] = store.adopt_config(conn, new, json.dumps({"source": "prior_fit", "from": version,
                                                                          "held_out": [before, after]}))
        result["action"] = "adopted"
    else:
        result["action"] = "kept"
    return result


if __name__ == "__main__":
    with store.connect() as c:
        print(json.dumps(fit(c), indent=1, default=str))
    sys.exit(0)

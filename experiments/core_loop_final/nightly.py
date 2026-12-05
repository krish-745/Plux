"""Nightly jobs. Each reads the append-only answer log and, only when its guard passes, adopts a new numbered version.

1. calibrate_items: first-try, unaided, first-exposure answers since each item's watermark update its difficulty
   (prototype_2 item_update: Newton with a prior at the current b, learner uncertainty discounting, max shift 1.5);
   an item counts as calibrated from 10 answers; the bank is anchored so mean(b - seed) stays 0.
2. refit_fsrs: FSRS-6 pooled fit on every card's graded history; adopted only if it beats both the current weights
   and the fixed ladder on held-out learners (engine/fsrs.py adopt_if_better). Needs >= 1,000 reviews.
3. refit_lkt: LKT weights refit on Funda first tries; adopted only if held-out log loss beats the current weights by
   lkt_margin. Needs >= 5,000 answers. Until then the XES3G5M pooled weights stay.
4. gate: IRT may take over practice only if, on recent answers to calibrated items, its predictions (logged before
   each answer, beside LKT's) have log loss <= LKT's. Needs >= 500 paired answers. Re-decided every night.

Run: DATABASE_URL=... python -m experiments.core_loop_final.nightly
"""

from __future__ import annotations

import hashlib
import math
import sys
from datetime import UTC, datetime, timedelta

from experiments.core_loop_final.fsrs.fsrs import adopt_if_better, fit_pooled
from experiments.core_loop_final.fsrs.review import Review

from .config import DEFAULT, LoopConfig
from .items import Answer, ItemConfig, calibrate_bank, to_b
from .models import fit_lkt, logloss


def _held_out(learner_id: str, share: float) -> bool:
    return int(hashlib.sha256(learner_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF < share


def calibrate_items(store, icfg: ItemConfig = ItemConfig()) -> dict:
    rows_now = store.item_param_rows()  # id -> (b, var, n, calibrated, through_log_id)
    seeds = {}
    watermarks = {k: v[4] for k, v in rows_now.items()}
    rows = store.calib_rows(watermarks)
    if not rows:
        return {"action": "skipped", "reason": "no new calibration answers"}
    new_answers: dict[str, list[Answer]] = {}
    last_id: dict[str, int] = {}
    for r in rows:
        y = 1.0 if r["first_correct"] else 0.0
        new_answers.setdefault(r["item_id"], []).append(
            Answer(theta=r["theta_before"], var=r["var_before"], y=y, w=1.0, a=1.0, c=r["c"]))
        last_id[r["item_id"]] = max(last_id.get(r["item_id"], 0), r["id"])
    for item_id in set(new_answers) | set(rows_now):
        it = store.get_item(item_id)
        if it is not None:
            seeds[item_id] = to_b(it.difficulty, icfg)
    current = {k: (v[0], v[1], v[2]) for k, v in rows_now.items()}
    for k in new_answers:
        current.setdefault(k, (seeds.get(k, 0.0), icfg.item_var0, 0))
    new_map, pending = calibrate_bank(current, seeds, new_answers, icfg)
    out = {}
    for k, (b, var, n) in new_map.items():
        through = watermarks.get(k, 0) if (k in pending or k not in new_answers) else last_id[k]
        out[k] = (b, var, n, n >= icfg.min_n, through)
    moved = [k for k in new_answers if k not in pending]
    v = store.adopt_items(out, {"job": "calibrate_items", "updated": len(moved), "pending": len(pending),
                                "answers": len(rows)})
    return {"action": "adopted", "version": v, "updated": len(moved), "pending": len(pending), "answers": len(rows)}


def refit_fsrs(store, cfg: LoopConfig = DEFAULT, current=None) -> dict:
    fit, held = [], []
    n_reviews = 0
    for learner_id, _skill, card in store.cards():
        hist = [Review(datetime.fromisoformat(a), g >= 2, "answer", g, f"r{i}") for i, (a, g) in enumerate(card)]
        if len(hist) < 2:
            continue
        n_reviews += len(hist) - 1
        (held if _held_out(learner_id, cfg.fsrs_held_out_share) else fit).append(hist)
    if n_reviews < cfg.fsrs_min_reviews or not fit or not held:
        return {"action": "skipped", "reason": f"{n_reviews} reviews < {cfg.fsrs_min_reviews}"}
    base = current if current is not None else store.load_versions(ItemConfig()).fsrs_weights
    res = fit_pooled(fit, base)
    verdict = adopt_if_better(res["weights"], held, base)
    if not verdict["adopt"]:
        return {"action": "kept", **{k: verdict[k] for k in ("fitted", "base", "ladder")}}
    v = store.adopt_fsrs(res["weights"], {"job": "refit_fsrs", "reviews": n_reviews, **verdict})
    return {"action": "adopted", "version": v, **{k: verdict[k] for k in ("fitted", "base", "ladder")}}


def refit_lkt(store, cfg: LoopConfig = DEFAULT) -> dict:
    rows = store.lkt_rows()
    if len(rows) < cfg.lkt_min_answers:
        return {"action": "skipped", "reason": f"{len(rows)} answers < {cfg.lkt_min_answers}"}
    fit = [r for r in rows if not _held_out(r["learner_id"], cfg.lkt_held_out_share)]
    held = [r for r in rows if _held_out(r["learner_id"], cfg.lkt_held_out_share)]
    if not fit or not held:
        return {"action": "skipped", "reason": "no held-out learners"}

    def xyc(rs):
        return [list(r["x_lkt"]) for r in rs], [1.0 if r["first_correct"] else 0.0 for r in rs], [r["c"] for r in rs]

    w_new = fit_lkt(*xyc(fit))
    w_cur = store.load_versions(ItemConfig()).lkt_weights
    new_ll, cur_ll = logloss(*xyc(held), w_new), logloss(*xyc(held), w_cur)
    if new_ll < cur_ll - cfg.lkt_margin:
        v = store.adopt_lkt(w_new, {"job": "refit_lkt", "held_out_logloss": new_ll, "current_logloss": cur_ll,
                                    "n_fit": len(fit), "n_held_out": len(held)})
        return {"action": "adopted", "version": v, "held_out_logloss": new_ll, "current_logloss": cur_ll}
    return {"action": "kept", "held_out_logloss": new_ll, "current_logloss": cur_ll}


def gate(store, now: datetime, cfg: LoopConfig = DEFAULT) -> dict:
    pairs = store.gate_pairs(now - timedelta(days=cfg.gate_window_days))
    if len(pairs) < cfg.gate_min_pairs:
        allowed, meta = False, {"pairs": len(pairs), "reason": f"fewer than {cfg.gate_min_pairs} paired answers"}
    else:
        def ll(key):
            s = 0.0
            for r in pairs:
                p = min(max(r[key], 1e-9), 1 - 1e-9)
                s -= math.log(p if r["first_correct"] else 1 - p)
            return s / len(pairs)

        l_lkt, l_irt = ll("p_lkt"), ll("p_irt")
        allowed = l_irt <= l_lkt - cfg.gate_margin
        meta = {"pairs": len(pairs), "logloss_lkt": l_lkt, "logloss_irt": l_irt}
    current = store.load_versions(ItemConfig()).irt_allowed
    if allowed == current:
        return {"action": "kept", "irt_allowed": allowed, **meta}
    v = store.adopt_gate(allowed, {"job": "gate", **meta})
    return {"action": "adopted", "version": v, "irt_allowed": allowed, **meta}


def run_all(store, now: datetime | None = None, cfg: LoopConfig = DEFAULT, icfg: ItemConfig = ItemConfig()) -> dict:
    """All four, in order, each in its own transaction; a failure in one does not undo the others."""
    now = now or datetime.now(UTC)
    out = {}
    jobs = (("calibrate_items", lambda: calibrate_items(store, icfg)), ("refit_fsrs", lambda: refit_fsrs(store, cfg)),
            ("refit_lkt", lambda: refit_lkt(store, cfg)), ("gate", lambda: gate(store, now, cfg)))
    for name, fn in jobs:
        try:
            with store.transaction():
                out[name] = fn()
                store.log_job(name, out[name])
        except Exception as exc:  # recorded, and the next job still runs
            out[name] = {"action": "failed", "error": repr(exc)}
            with store.transaction():
                store.log_job(name, out[name])
    return out


def main(argv=None) -> int:
    import json

    from .store import PgStore, connect

    with connect() as conn:
        store = PgStore(conn)
        store.migrate()
        print(json.dumps(run_all(store), indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

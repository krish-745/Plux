"""Feasibility sweeps: can an all-correct run of eligible responses reach tau?

These use the BayesGrid1PL posterior only (no structural floor), except
``feasibility_table``, which asks the full gate (floor included) for the
smallest n that certifies.
"""

from __future__ import annotations

from typing import Iterable

from .contracts import ProofItem, ProofResponse
from .gates import BayesGrid1PL


def _all_correct(items: list[ProofItem], n: int) -> list[ProofResponse]:
    if not items:
        raise ValueError("items must not be empty")
    return [
        ProofResponse(items[i % len(items)], correct=True, first_attempt=True, hinted=False, seen_before=False)
        for i in range(n)
    ]


def max_reachable(gate_factory_kwargs: dict, items: list[ProofItem], n_max: int) -> list[float]:
    """P_above after 1..n_max all-correct eligible responses, cycling through ``items``.

    ``gate_factory_kwargs`` are passed to ``BayesGrid1PL`` (``tau`` is required by
    the constructor, defaults to 0.0, and does not affect the posterior)."""
    kw = dict(gate_factory_kwargs)
    kw.setdefault("tau", 0.0)  # tau does not affect the posterior
    gate = BayesGrid1PL(**kw)
    responses = _all_correct(items, n_max)
    return [gate.p_above(responses[:n]) for n in range(1, n_max + 1)]


def is_feasible(tau: float, items: list[ProofItem], n_max: int, **gate_kwargs) -> bool:
    """True if an all-correct run within n_max reaches P_above >= tau."""
    kw = dict(gate_kwargs, tau=tau)
    return max(max_reachable(kw, items, n_max)) >= tau


def _neutral_items(fmt: str, count: int) -> list[ProofItem]:
    """Neutral items: difficulty 5.5 (b_seed = 0). Two families alternate so the
    structural floor is not the binding constraint. mcq with 4 options for guess runs."""
    n_opt = 4 if fmt == "mcq" else None
    return [
        ProofItem(item_id=f"neutral-{i}", family=("A" if i % 2 == 0 else "B"), fmt=fmt,
                  n_options=n_opt, difficulty=5.5)
        for i in range(count)
    ]


def feasibility_table(
    taus: Iterable[float],
    prior_sds: Iterable[float],
    b_sds: Iterable[float],
    n_maxes: Iterable[int],
    guess: bool,
) -> list[dict]:
    """Rows: min n (1..n_max) at which the full BayesGrid1PL gate certifies on an
    all-correct neutral run, or None if it does not within n_max."""
    taus, prior_sds, b_sds, n_maxes = list(taus), list(prior_sds), list(b_sds), list(n_maxes)
    horizon = max(n_maxes)
    fmt = "mcq" if guess else "numeric"
    items = _neutral_items(fmt, horizon)
    responses = _all_correct(items, horizon)
    rows = []
    for tau in taus:
        for prior_sd in prior_sds:
            for b_sd in b_sds:
                gate = BayesGrid1PL(tau=tau, prior_sd=prior_sd, b_sd=b_sd, guess=guess)
                min_n = None
                for n in range(1, horizon + 1):
                    if gate.decide(responses[:n]).status == "CERTIFY":
                        min_n = n
                        break
                for n_max in n_maxes:
                    rows.append({
                        "tau": tau,
                        "prior_sd": prior_sd,
                        "b_sd": b_sd,
                        "n_max": n_max,
                        "guess": guess,
                        "min_n": min_n if (min_n is not None and min_n <= n_max) else None,
                    })
    return rows

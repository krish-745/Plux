"""Pure, deterministic proof-gate code for the knowledge-tracing study (v2).

No database, no network. Contracts live in ``contracts``, item difficulty
maths in ``difficulty``, gates in ``gates`` and feasibility sweeps in
``feasibility``.
"""

from .contracts import ProofItem, ProofResponse, eligible
from .difficulty import b_seed, guess_floor
from .gates import (
    M01_2of2,
    M01_3of3,
    M01_3of3_items,
    M01_3of4,
    BayesGrid1PL,
    Decision,
    ProofOnlyElo,
    SPRT1PL,
    StructuralGate,
    posterior_distribution,
    posterior_p_above,
    run_gate,
)
from .feasibility import feasibility_table, is_feasible, max_reachable

__all__ = [
    "ProofItem",
    "ProofResponse",
    "eligible",
    "b_seed",
    "guess_floor",
    "Decision",
    "StructuralGate",
    "M01_2of2",
    "M01_3of3",
    "M01_3of4",
    "M01_3of3_items",
    "BayesGrid1PL",
    "SPRT1PL",
    "ProofOnlyElo",
    "posterior_distribution",
    "posterior_p_above",
    "run_gate",
    "max_reachable",
    "is_feasible",
    "feasibility_table",
]

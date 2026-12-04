"""Section 14.3 research candidate mapping; not a certification system.

Construct one fresh gate per proof episode with independently frozen parameters.
The common ledger filters evidence, but callers must establish its provenance,
freeze the actual calibrated bank, log selection probabilities, and keep transfer
items and practice priors separate. These comparators have not established the
plan's empirical 5% false-discovery target or real-world validity.
"""

from dataclasses import dataclass
from types import MappingProxyType

from .dina import DINA
from .gates import SPRT, Elo, FixedRule, GridIRT, MixtureEProcess
from .gates_decision import BayesianDecisionRisk, ConfidenceBoundCurtailment
from .gates_extra import HoeffdingConfidenceSequence, TwoStateBayes
from .gates_more import ConservativeElo, DifficultyUncertainGridIRT, ParallelElo, SequentialGLR
from .glicko_gate import GlickoGate
from .prototype_proof import PrototypeProof
from .selective import Threshold
from .urnings_gate import UrningsGate


@dataclass(frozen=True)
class Candidate:
    name: str
    priority: str
    variants: tuple[str, ...]
    limitation: str


# A family may contain distinct comparators. An empty tuple means unavailable,
# never an invitation to silently substitute a superficially similar gate.
CANDIDATES = MappingProxyType(
    {
        "M00": Candidate(
            "Deployed gate and D017",
            "A",
            ("prototype_mastery",),
            "Checked-in prototype pure mastery on proof-only inputs; deployment and historical D017 unverified.",
        ),
        "M01": Candidate("Fixed evidence and streak", "A", ("fixed", "streak"), "No difficulty-stratified variant."),
        "M02": Candidate(
            "Original Fast-K and Laplace IRT",
            "A",
            ("prototype_laplace",),
            "Prototype 2 pure belief/mastery functions on proof-only inputs; original Fast-K remains unverified.",
        ),
        "M03": Candidate(
            "Grid 3PL", "A", ("grid_3pl",), "Finite grid and fixed item parameters; threshold needs calibration."
        ),
        "M04": Candidate("Guess-aware Elo", "A", ("guess_elo",), "Elo-style approximation, not original Fast-K."),
        "M05": Candidate(
            "Parallel Elo",
            "B",
            ("parallel_elo",),
            "Deterministic split; calibration and selection correction unvalidated.",
        ),
        "M06": Candidate(
            "Urnings",
            "B",
            ("urnings",),
            "Episode-local finite urn; adaptive selection requires a supplied probability model; "
            "no 3PL or shared item state.",
        ),
        "M07": Candidate(
            "Glicko-inspired",
            "B",
            ("glicko", "conservative_elo"),
            "Glicko-inspired sequential rating and deviation, not Glicko-2 or calibrated proof.",
        ),
        "M08": Candidate(
            "IRT SPRT", "A", ("sprt",), "Upper boundary only; external policy must cap and defer or route to practice."
        ),
        "M09": Candidate(
            "Sequential GLR", "B", ("glr",), "Finite grids and empirically calibrated boundary; no automatic guarantee."
        ),
        "M10": Candidate(
            "Confidence bound and curtailment",
            "B",
            ("curtailment",),
            "Posterior predictive score bounds on a fixed sequence, not an IRT confidence interval.",
        ),
        "M11": Candidate(
            "Mixture e-process",
            "A",
            ("mixture_e",),
            "Validity requires predictable selection, correct conditional null and no unbudgeted resets.",
        ),
        "M12": Candidate(
            "Confidence sequence",
            "B",
            ("hoeffding",),
            "Common Bernoulli mean bound, not item-adjusted ability or betting.",
        ),
        "M13": Candidate(
            "Item-uncertain Bayesian IRT",
            "A",
            ("uncertain_difficulty",),
            "Integrates difficulty only, not discrimination or guessing uncertainty.",
        ),
        "M14": Candidate(
            "BKT and HMM",
            "B",
            ("static_two_state",),
            "Static two-state evidence model; no acquisition or forgetting transitions.",
        ),
        "M15": Candidate(
            "Cognitive diagnosis", "B", ("dina",), "Two-skill DINA for joint mastery; no G-DINA or adaptive picker."
        ),
        "M16": Candidate(
            "Selective risk control",
            "A",
            ("selective_grid",),
            "Externally fitted frozen threshold; validity requires independent exchangeable calibration units.",
        ),
        "M17": Candidate(
            "Bayesian decision risk",
            "B",
            ("decision_risk",),
            "One-step lookahead on a fixed sequence; no assessment choice optimization.",
        ),
    }
)


class SelectiveGrid(GridIRT):
    """Grid score with a separately fitted selective threshold, including abstention."""

    def __init__(self, version, available_families, grid, weights, cutoff, fitted_threshold):
        if not isinstance(fitted_threshold, Threshold):
            raise TypeError("a separately fitted Threshold is required")
        self.fitted_threshold = fitted_threshold
        # GridIRT validates its own parameters; its threshold is not used here.
        super().__init__(version, available_families, grid, weights, cutoff, 1.0)

    def passes(self):
        return self.fitted_threshold.accepts(self.statistic())


_FACTORIES = MappingProxyType(
    {
        "fixed": FixedRule,
        "streak": FixedRule,
        "grid_3pl": GridIRT,
        "guess_elo": Elo,
        "parallel_elo": ParallelElo,
        "conservative_elo": ConservativeElo,
        "glicko": GlickoGate,
        "urnings": UrningsGate,
        "prototype_mastery": PrototypeProof,
        "prototype_laplace": PrototypeProof,
        "sprt": SPRT,
        "glr": SequentialGLR,
        "curtailment": ConfidenceBoundCurtailment,
        "mixture_e": MixtureEProcess,
        "hoeffding": HoeffdingConfidenceSequence,
        "uncertain_difficulty": DifficultyUncertainGridIRT,
        "static_two_state": TwoStateBayes,
        "dina": DINA,
        "selective_grid": SelectiveGrid,
        "decision_risk": BayesianDecisionRisk,
    }
)


def make_gate(candidate_id, variant, **parameters):
    """Create a comparator with explicit, externally selected configuration.

    Unavailable families and unknown or mismatched variants fail closed. The
    returned gate exposes the original ledger API and experimental diagnostics.
    """
    candidate = CANDIDATES[candidate_id]
    if variant not in candidate.variants:
        raise ValueError(f"{candidate_id}: unavailable variant {variant!r}; {candidate.limitation}")
    parameters = dict(parameters)
    if variant in ("fixed", "streak"):
        if "streak" in parameters:
            raise ValueError("variant fixes streak mode")
        parameters["streak"] = variant == "streak"
    if variant == "guess_elo":
        if "guess_aware" in parameters:
            raise ValueError("variant requires guess-aware scoring")
        parameters["guess_aware"] = True
    return _FACTORIES[variant](**parameters)


def contract_decision(gate):
    """Translate experimental rejection/deferral to the plan's three states.

    Call gate.decision() and gate.reason() separately to retain the underlying
    reason and route rejected cases to practice. This does not enforce a cap.
    """
    state = gate.decision()
    if state in ("REJECTED", "DEFERRED"):
        return "PROVISIONAL"
    if state not in ("PROVEN", "PROVISIONAL", "INSUFFICIENT_BANK"):
        raise ValueError(f"unknown gate decision: {state!r}")
    return state

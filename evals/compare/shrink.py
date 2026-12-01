"""Delta-debugging shrinker, fixture recorder, and replay harness for evals/compare.

Standalone and namespace-safe: imports only the Python standard library and has
no dependency on other files in ``evals/compare/``. Zero network calls, zero
live model calls, deterministic across runs.

Entrypoint::

    python -m evals.compare.shrink --help
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

DEFAULT_FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
SCHEMA_VERSION = 1

RuleFn = Callable[[Any], Any]


@dataclass(frozen=True)
class RuleOutcome:
    """Result of running a single deterministic verifier rule on an input."""

    passed: bool
    reason: str | None = None
    error_type: str | None = None

    @property
    def violated(self) -> bool:
        return not self.passed


@dataclass(frozen=True)
class ShrinkResult:
    """Outcome of attempting to shrink a candidate case against a verifier rule."""

    seed: int
    rule_id: str
    violated: bool
    shrunk: bool
    original_input: Any
    shrunk_input: Any
    original_size: int
    shrunk_size: int
    shrink_steps: int
    failure_reason: str | None = None
    error_type: str | None = None

    def to_fixture_dict(self, fixture_id: str | None = None) -> dict[str, Any]:
        """Serialize the shrunk failing case to the canonical fixture JSON dict."""
        fid = fixture_id or f"{self.rule_id}_seed_{self.seed}"
        return {
            "schema_version": SCHEMA_VERSION,
            "fixture_id": fid,
            "seed": self.seed,
            "rule_id": self.rule_id,
            "violated_rule_id": self.rule_id,
            "input": copy.deepcopy(self.shrunk_input),
            "original_size": self.original_size,
            "shrunk_size": self.shrunk_size,
            "shrink_steps": self.shrink_steps,
            "failure_reason": self.failure_reason,
            "error_type": self.error_type,
        }


@dataclass(frozen=True)
class ReplayResult:
    """Outcome of replaying a saved fixture JSON against its verifier rule."""

    fixture_id: str
    rule_id: str
    seed: int
    passed: bool
    violated: bool
    reason: str | None = None
    error_type: str | None = None
    recorded_reason: str | None = None
    recorded_error_type: str | None = None
    matches_recorded_failure: bool = False
    path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class RuleRegistry:
    """Deterministic registry mapping rule IDs to plain verifier callables."""

    def __init__(self) -> None:
        self._rules: dict[str, RuleFn] = {}

    def register(self, rule_id: str, fn: RuleFn) -> RuleFn:
        if not rule_id or not isinstance(rule_id, str):
            raise ValueError("rule_id must be a non-empty string")
        if not callable(fn):
            raise TypeError(f"rule {rule_id!r} must be callable")
        self._rules[rule_id] = fn
        return fn

    def unregister(self, rule_id: str) -> None:
        self._rules.pop(rule_id, None)

    def get(self, rule_id: str) -> RuleFn:
        if rule_id not in self._rules:
            raise KeyError(f"Unknown rule_id: {rule_id!r}")
        return self._rules[rule_id]

    def list_ids(self) -> list[str]:
        return sorted(self._rules.keys())

    def __contains__(self, rule_id: object) -> bool:
        return rule_id in self._rules


DEFAULT_REGISTRY = RuleRegistry()


def register_rule(rule_id: str, fn: RuleFn) -> RuleFn:
    """Register a verifier callable in the default global registry."""
    return DEFAULT_REGISTRY.register(rule_id, fn)


def get_rule(rule_id: str) -> RuleFn:
    """Look up a verifier callable in the default global registry."""
    return DEFAULT_REGISTRY.get(rule_id)


def list_rules() -> list[str]:
    """Return sorted list of registered rule IDs."""
    return DEFAULT_REGISTRY.list_ids()


def serialized_size(value: Any) -> int:
    """Deterministic canonical JSON byte length used as the primary size metric."""
    return len(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True))


def _structural_key(value: Any) -> tuple[int, int, float]:
    """Deterministic total-order-friendly complexity metric for tie-breaking.

    Returns ``(serialized_bytes, node_count, numeric_magnitude)``.
    """
    nodes = 0
    magnitude = 0.0

    def walk(v: Any) -> None:
        nonlocal nodes, magnitude
        nodes += 1
        if v is None or isinstance(v, bool):
            return
        if isinstance(v, (int, float)):
            magnitude += abs(float(v))
            return
        if isinstance(v, str):
            nodes += len(v)
            return
        if isinstance(v, list):
            for item in v:
                walk(item)
            return
        if isinstance(v, dict):
            for k in sorted(v.keys()):
                nodes += len(str(k))
                walk(v[k])

    walk(value)
    return (serialized_size(value), nodes, magnitude)


def evaluate_rule(rule: RuleFn, value: Any) -> RuleOutcome:
    """Run a verifier callable on ``value`` and normalize its outcome.

    Supported verifier conventions:
    - returns ``bool``: ``True`` = pass, ``False`` = fail
    - returns ``(bool, reason)`` tuple
    - returns ``dict`` with boolean ``"ok"`` key (and optional ``"reason"``/``"error"``)
    - raises ``AssertionError``: fail with ``error_type="AssertionError"``
    - raises any other exception: fail with ``error_type=type(exc).__name__``
    """
    try:
        res = rule(copy.deepcopy(value))
    except AssertionError as exc:
        return RuleOutcome(
            passed=False,
            reason=str(exc) or "AssertionError",
            error_type="AssertionError",
        )
    except Exception as exc:  # noqa: BLE001
        return RuleOutcome(
            passed=False,
            reason=str(exc) or type(exc).__name__,
            error_type=type(exc).__name__,
        )

    if isinstance(res, bool):
        return RuleOutcome(
            passed=res,
            reason=None if res else "rule returned False",
            error_type=None,
        )
    if isinstance(res, tuple) and len(res) >= 1 and isinstance(res[0], bool):
        reason = None if res[0] else (str(res[1]) if len(res) > 1 and res[1] is not None else "rule returned False")
        return RuleOutcome(passed=res[0], reason=reason, error_type=None)
    if isinstance(res, Mapping) and "ok" in res:
        ok = bool(res["ok"])
        raw_reason = res.get("reason") or res.get("error")
        reason = None if ok else (str(raw_reason) if raw_reason is not None else "rule returned ok=False")
        return RuleOutcome(passed=ok, reason=reason, error_type=None)

    raise TypeError(
        f"Verifier rule must return bool, (bool, reason), or {{'ok': bool}}, got {type(res).__name__}"
    )


def normalize_failure_reason(reason: str | None) -> str | None:
    """Normalize a failure reason string for deterministic signature matching.

    Uses the first non-empty line with collapsed whitespace so multiline
    introspection details (such as pytest assertion-rewrite diffs) do not
    destabilize the failure signature while distinct messages remain distinct.
    """
    if reason is None:
        return None
    for line in reason.splitlines():
        cleaned = " ".join(line.strip().split())
        if cleaned:
            return cleaned
    return ""


def failure_signature(
    outcome: RuleOutcome,
    rule_id: str | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Return canonical failure signature ``(rule_id, error_type, normalized_reason)``."""
    return (rule_id, outcome.error_type, normalize_failure_reason(outcome.reason))


def _same_failure_mode(
    initial: RuleOutcome,
    candidate: RuleOutcome,
    *,
    rule_id: str | None = None,
) -> bool:
    """Ensure a shrunk candidate fails with the exact same failure signature.

    Preserves rule_id, error_type, and normalized failure reason so a shrink
    step cannot degenerate into a schema crash (e.g. KeyError) or silently
    mutate one semantic violation into a different one (e.g. duplicate-ID ->
    empty-ID).
    """
    if candidate.passed:
        return False
    return failure_signature(candidate, rule_id) == failure_signature(initial, rule_id)


def _is_simpler(candidate: Any, current: Any) -> bool:
    """Return True if ``candidate`` is strictly simpler and never larger in JSON size."""
    cand_size = serialized_size(candidate)
    curr_size = serialized_size(current)
    if cand_size > curr_size:
        return False
    return _structural_key(candidate) < _structural_key(current)


class _ShrinkSession:
    """Stateful deterministic delta-debugging shrinker."""

    def __init__(
        self,
        rule: RuleFn,
        initial_outcome: RuleOutcome,
        *,
        rule_id: str | None = None,
        max_steps: int = 2000,
    ) -> None:
        self.rule = rule
        self.initial_outcome = initial_outcome
        self.rule_id = rule_id
        self.max_steps = max_steps
        self.steps = 0
        self.last_outcome = initial_outcome
        self._cache: dict[str, bool] = {}

    def _still_fails(self, candidate: Any) -> bool:
        if self.steps >= self.max_steps:
            return False
        key = json.dumps(candidate, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        self.steps += 1
        outcome = evaluate_rule(self.rule, candidate)
        ok = _same_failure_mode(self.initial_outcome, outcome, rule_id=self.rule_id)
        self._cache[key] = ok
        if ok:
            self.last_outcome = outcome
        return ok

    def shrink(self, value: Any, max_passes: int = 10) -> Any:
        current = copy.deepcopy(value)
        for _ in range(max_passes):
            if self.steps >= self.max_steps:
                break
            updated = self._shrink_node(current, lambda cand: cand)
            if updated == current and type(updated) is type(current):
                break
            if not _is_simpler(updated, current):
                break
            current = updated
        return current

    def _shrink_node(self, node: Any, rebuild: Callable[[Any], Any]) -> Any:
        if self.steps >= self.max_steps:
            return node
        if isinstance(node, list):
            return self._shrink_list(node, rebuild)
        if isinstance(node, dict):
            return self._shrink_dict(node, rebuild)
        if isinstance(node, str):
            return self._shrink_str(node, rebuild)
        if isinstance(node, bool) or node is None:
            return node
        if isinstance(node, int):
            return self._shrink_int(node, rebuild)
        if isinstance(node, float):
            return self._shrink_float(node, rebuild)
        return node

    def _shrink_list(self, items: list[Any], rebuild: Callable[[Any], Any]) -> list[Any]:
        current = list(items)
        if not current:
            return current

        # Try empty list first.
        if self._still_fails(rebuild([])):
            return []

        # Classic ddmin (delta debugging) over list elements.
        n = 2
        while len(current) >= 2 and self.steps < self.max_steps:
            chunk_size = max(1, (len(current) + n - 1) // n)
            chunks = [current[i : i + chunk_size] for i in range(0, len(current), chunk_size)]
            reduced = False

            # 1. Try keeping a single chunk (subset).
            for chunk in chunks:
                if len(chunk) < len(current) and self._still_fails(rebuild(chunk)):
                    current = chunk
                    n = 2
                    reduced = True
                    break
            if reduced:
                continue

            # 2. Try removing a single chunk (complement).
            for idx in range(len(chunks)):
                complement = [el for j, c in enumerate(chunks) if j != idx for el in c]
                if len(complement) < len(current) and self._still_fails(rebuild(complement)):
                    current = complement
                    n = max(n - 1, 2)
                    reduced = True
                    break
            if reduced:
                continue

            if n >= len(current):
                break
            n = min(len(current), n * 2)

        # Single-element drop pass when len == 1 wasn't covered above (already tested []).
        # Recursively shrink each surviving element in index order.
        idx = 0
        while idx < len(current) and self.steps < self.max_steps:
            elem = current[idx]

            def rebuild_elem(new_elem: Any, i: int = idx, snapshot: list[Any] = current) -> Any:
                nxt = list(snapshot)
                nxt[i] = new_elem
                return rebuild(nxt)

            shrunk_elem = self._shrink_node(elem, rebuild_elem)
            if _is_simpler(shrunk_elem, elem):
                current = list(current)
                current[idx] = shrunk_elem
            idx += 1

        return current

    def _shrink_dict(self, mapping: dict[str, Any], rebuild: Callable[[Any], Any]) -> dict[str, Any]:
        keys = sorted(mapping.keys())
        current = {k: mapping[k] for k in keys}
        if not keys:
            return current

        if self._still_fails(rebuild({})):
            return {}

        # Delta-debug keys in deterministic sorted order.
        n = 2
        while len(keys) >= 2 and self.steps < self.max_steps:
            chunk_size = max(1, (len(keys) + n - 1) // n)
            chunks = [keys[i : i + chunk_size] for i in range(0, len(keys), chunk_size)]
            reduced = False

            for chunk in chunks:
                if len(chunk) < len(keys):
                    cand = {k: current[k] for k in chunk}
                    if self._still_fails(rebuild(cand)):
                        keys = list(chunk)
                        current = cand
                        n = 2
                        reduced = True
                        break
            if reduced:
                continue

            for idx in range(len(chunks)):
                kept = [k for j, c in enumerate(chunks) if j != idx for k in c]
                if len(kept) < len(keys):
                    cand = {k: current[k] for k in kept}
                    if self._still_fails(rebuild(cand)):
                        keys = kept
                        current = cand
                        n = max(n - 1, 2)
                        reduced = True
                        break
            if reduced:
                continue

            if n >= len(keys):
                break
            n = min(len(keys), n * 2)

        # Recursively shrink each remaining value in sorted key order.
        for k in list(keys):
            if self.steps >= self.max_steps:
                break
            val = current[k]

            def rebuild_val(new_val: Any, key: str = k, snapshot: dict[str, Any] = current) -> Any:
                nxt = dict(snapshot)
                nxt[key] = new_val
                return rebuild(nxt)

            shrunk_val = self._shrink_node(val, rebuild_val)
            if _is_simpler(shrunk_val, val):
                current = dict(current)
                current[k] = shrunk_val

        return current

    def _shrink_str(self, text: str, rebuild: Callable[[Any], Any]) -> str:
        current = text
        if not current:
            return current

        if self._still_fails(rebuild("")):
            return ""

        # If multiline, try shrinking by lines first for fast convergence.
        if "\n" in current:
            lines = current.splitlines()
            if len(lines) >= 2:
                shrunk_lines = self._ddmin_sequence(
                    lines,
                    lambda seq: rebuild("\n".join(seq)),
                )
                candidate_str = "\n".join(shrunk_lines)
                if len(candidate_str) < len(current):
                    current = candidate_str

        # Delta-debug characters/substrings.
        chars = list(current)
        shrunk_chars = self._ddmin_sequence(chars, lambda seq: rebuild("".join(seq)))
        return "".join(shrunk_chars)

    def _ddmin_sequence(self, seq: list[str], rebuild_seq: Callable[[list[str]], Any]) -> list[str]:
        current = list(seq)
        n = 2
        while len(current) >= 2 and self.steps < self.max_steps:
            chunk_size = max(1, (len(current) + n - 1) // n)
            chunks = [current[i : i + chunk_size] for i in range(0, len(current), chunk_size)]
            reduced = False

            for chunk in chunks:
                if len(chunk) < len(current) and self._still_fails(rebuild_seq(chunk)):
                    current = chunk
                    n = 2
                    reduced = True
                    break
            if reduced:
                continue

            for idx in range(len(chunks)):
                complement = [el for j, c in enumerate(chunks) if j != idx for el in c]
                if len(complement) < len(current) and self._still_fails(rebuild_seq(complement)):
                    current = complement
                    n = max(n - 1, 2)
                    reduced = True
                    break
            if reduced:
                continue

            if n >= len(current):
                break
            n = min(len(current), n * 2)

        return current

    def _shrink_int(self, num: int, rebuild: Callable[[Any], Any]) -> int:
        if num == 0:
            return 0
        best = num

        # Try 0 first.
        if self._still_fails(rebuild(0)):
            return 0

        # Prefer positive over negative of same magnitude.
        if best < 0 and self._still_fails(rebuild(-best)):
            best = -best

        # Binary search between 0 (known passing) and best (known failing).
        low = 0
        high = best
        while abs(high - low) > 1 and self.steps < self.max_steps:
            mid = low + (high - low) // 2 if high > low else high + (low - high) // 2
            if mid == low or mid == high:
                break
            if self._still_fails(rebuild(mid)):
                high = mid
                best = mid
            else:
                low = mid

        return best

    def _shrink_float(self, num: float, rebuild: Callable[[Any], Any]) -> float | int:
        if num == 0.0:
            return 0.0
        best: float | int = num

        # Try 0, then integer truncation, then rounded decimals.
        for cand in (0, 0.0, int(num), round(num, 0), round(num, 1), round(num, 2)):
            if _is_simpler(cand, best) and self._still_fails(rebuild(cand)):
                best = cand
                if best == 0 or best == 0.0:
                    return best
                if isinstance(best, int):
                    return self._shrink_int(best, rebuild)

        if isinstance(best, float) and best < 0 and self._still_fails(rebuild(-best)):
            best = -best

        # Bounded binary search toward 0.0.
        low = 0.0
        high = float(best)
        for _ in range(20):
            if self.steps >= self.max_steps or abs(high - low) < 1e-6:
                break
            mid = round((low + high) / 2.0, 4)
            if mid == low or mid == high:
                break
            if _is_simpler(mid, best) and self._still_fails(rebuild(mid)):
                high = mid
                best = mid
            else:
                low = mid

        return best


def shrink_case(
    case_input: Any,
    rule: RuleFn | None = None,
    *,
    rule_id: str = "custom",
    seed: int = 0,
    registry: RuleRegistry | None = None,
    max_steps: int = 2000,
    max_passes: int = 10,
) -> ShrinkResult:
    """Evaluate ``rule`` on ``case_input`` and shrink only if it fails.

    A non-failing case is returned untouched with ``violated=False, shrunk=False``.
    """
    resolved_rule = rule if rule is not None else (registry or DEFAULT_REGISTRY).get(rule_id)
    original_copy = copy.deepcopy(case_input)
    orig_size = serialized_size(original_copy)

    initial = evaluate_rule(resolved_rule, original_copy)
    if initial.passed:
        return ShrinkResult(
            seed=seed,
            rule_id=rule_id,
            violated=False,
            shrunk=False,
            original_input=original_copy,
            shrunk_input=copy.deepcopy(original_copy),
            original_size=orig_size,
            shrunk_size=orig_size,
            shrink_steps=0,
            failure_reason=None,
            error_type=None,
        )

    session = _ShrinkSession(resolved_rule, initial, rule_id=rule_id, max_steps=max_steps)
    shrunk_val = session.shrink(original_copy, max_passes=max_passes)
    shrunk_size = serialized_size(shrunk_val)

    # Hard safety invariant: never return a fixture larger than the original.
    if shrunk_size > orig_size:
        shrunk_val = copy.deepcopy(original_copy)
        shrunk_size = orig_size

    # Re-verify the shrunk input still fails with the exact same failure signature.
    final_outcome = evaluate_rule(resolved_rule, shrunk_val)
    if not _same_failure_mode(initial, final_outcome, rule_id=rule_id):
        shrunk_val = copy.deepcopy(original_copy)
        shrunk_size = orig_size
        final_outcome = initial

    return ShrinkResult(
        seed=seed,
        rule_id=rule_id,
        violated=True,
        shrunk=shrunk_val != original_copy,
        original_input=original_copy,
        shrunk_input=shrunk_val,
        original_size=orig_size,
        shrunk_size=shrunk_size,
        shrink_steps=session.steps,
        failure_reason=final_outcome.reason,
        error_type=final_outcome.error_type,
    )


def save_fixture(
    result: ShrinkResult,
    fixtures_dir: Path | str = DEFAULT_FIXTURES_DIR,
    *,
    filename: str | None = None,
    fixture_id: str | None = None,
) -> Path:
    """Save a failing ``ShrinkResult`` as a deterministic JSON fixture file."""
    if not result.violated:
        raise ValueError("Cannot save a fixture for a non-failing case")
    target_dir = Path(fixtures_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    fid = fixture_id or f"{result.rule_id}_seed_{result.seed}"
    fname = filename or f"{fid}.json"
    out_path = target_dir / fname
    payload = result.to_fixture_dict(fixture_id=fid)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path


def load_fixture(path: Path | str) -> dict[str, Any]:
    """Load and validate a fixture JSON file."""
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Fixture {p} must be a JSON object")
    if "input" not in data:
        raise ValueError(f"Fixture {p} is missing required 'input' field")
    if "violated_rule_id" not in data and "rule_id" not in data:
        raise ValueError(f"Fixture {p} is missing required 'violated_rule_id' field")
    return data


def record_and_shrink(
    case_input: Any,
    rule: RuleFn | None = None,
    *,
    rule_id: str = "custom",
    seed: int = 0,
    fixtures_dir: Path | str = DEFAULT_FIXTURES_DIR,
    filename: str | None = None,
    fixture_id: str | None = None,
    registry: RuleRegistry | None = None,
    max_steps: int = 2000,
) -> tuple[ShrinkResult, Path | None]:
    """Record a case, shrink it if it fails, and save the minimal fixture.

    Returns ``(result, saved_path)`` where ``saved_path`` is ``None`` if the
    case did not fail.
    """
    result = shrink_case(
        case_input,
        rule=rule,
        rule_id=rule_id,
        seed=seed,
        registry=registry,
        max_steps=max_steps,
    )
    if not result.violated:
        return result, None
    path = save_fixture(result, fixtures_dir=fixtures_dir, filename=filename, fixture_id=fixture_id)
    return result, path


def replay_fixture(
    fixture: Path | str | Mapping[str, Any],
    rule: RuleFn | None = None,
    *,
    registry: RuleRegistry | None = None,
) -> ReplayResult:
    """Re-run the verifier rule on a saved fixture file or fixture dict."""
    fixture_path: str | None = None
    if isinstance(fixture, (str, Path)):
        fixture_path = str(fixture)
        data = load_fixture(fixture)
    else:
        data = dict(fixture)

    rule_id = str(data.get("violated_rule_id") or data.get("rule_id"))
    fixture_id = str(data.get("fixture_id") or (Path(fixture_path).stem if fixture_path else rule_id))
    seed = int(data.get("seed", 0))
    resolved_rule = rule if rule is not None else (registry or DEFAULT_REGISTRY).get(rule_id)

    outcome = evaluate_rule(resolved_rule, data["input"])
    recorded_reason = data.get("failure_reason")
    recorded_error_type = data.get("error_type")
    matches = (
        outcome.violated
        and outcome.error_type == recorded_error_type
        and (
            recorded_reason is None
            or normalize_failure_reason(outcome.reason) == normalize_failure_reason(recorded_reason)
        )
    )
    return ReplayResult(
        fixture_id=fixture_id,
        rule_id=rule_id,
        seed=seed,
        passed=outcome.passed,
        violated=outcome.violated,
        reason=outcome.reason,
        error_type=outcome.error_type,
        recorded_reason=recorded_reason,
        recorded_error_type=recorded_error_type,
        matches_recorded_failure=matches,
        path=fixture_path,
    )


def replay_directory(
    fixtures_dir: Path | str = DEFAULT_FIXTURES_DIR,
    *,
    registry: RuleRegistry | None = None,
    rules: Mapping[str, RuleFn] | None = None,
) -> list[ReplayResult]:
    """Replay every ``*.json`` fixture in ``fixtures_dir`` in deterministic sorted order."""
    directory = Path(fixtures_dir)
    if not directory.exists():
        return []
    results: list[ReplayResult] = []
    for path in sorted(directory.glob("*.json")):
        data = load_fixture(path)
        rid = str(data.get("violated_rule_id") or data.get("rule_id"))
        explicit_rule = rules.get(rid) if rules is not None else None
        res = replay_fixture(path, rule=explicit_rule, registry=registry)
        results.append(res)
    return results


# ---------------------------------------------------------------------------
# Built-in deterministic verifier rules & synthetic case generator (zero LLM)
# ---------------------------------------------------------------------------


def rule_budget_within_limit(case: Any) -> tuple[bool, str]:
    """Verify total step cost does not exceed declared budget."""
    if not isinstance(case, dict) or "budget" not in case or "steps" not in case:
        raise KeyError("case must have 'budget' and 'steps'")
    budget = case["budget"]
    steps = case["steps"]
    if not isinstance(budget, (int, float)) or isinstance(budget, bool):
        raise TypeError("budget must be numeric")
    if not isinstance(steps, list):
        raise TypeError("steps must be a list")
    total = 0.0
    for step in steps:
        if not isinstance(step, dict) or "cost" not in step:
            raise KeyError("each step must have 'cost'")
        cost = step["cost"]
        if not isinstance(cost, (int, float)) or isinstance(cost, bool):
            raise TypeError("cost must be numeric")
        total += cost
    if total > budget:
        return False, f"total cost exceeds budget"
    return True, "ok"


def rule_no_forbidden_substring(case: Any) -> tuple[bool, str]:
    """Verify no message in ``messages`` contains ``forbidden``."""
    if not isinstance(case, dict) or "messages" not in case or "forbidden" not in case:
        raise KeyError("case must have 'messages' and 'forbidden'")
    forbidden = case["forbidden"]
    messages = case["messages"]
    if not isinstance(forbidden, str) or not forbidden:
        raise ValueError("forbidden must be a non-empty string")
    if not isinstance(messages, list):
        raise TypeError("messages must be a list")
    for msg in messages:
        if not isinstance(msg, str):
            raise TypeError("each message must be a string")
        if forbidden in msg:
            return False, "forbidden substring detected"
    return True, "ok"


def rule_unique_non_empty_ids(case: Any) -> tuple[bool, str]:
    """Verify all items have non-empty unique string IDs."""
    if not isinstance(case, dict) or "items" not in case:
        raise KeyError("case must have 'items'")
    items = case["items"]
    if not isinstance(items, list):
        raise TypeError("items must be a list")
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict) or "id" not in item:
            raise KeyError("each item must have 'id'")
        item_id = item["id"]
        if not isinstance(item_id, str):
            raise TypeError("id must be a string")
        if not item_id.strip():
            return False, "empty item id"
        if item_id in seen:
            return False, "duplicate item id"
        seen.add(item_id)
    return True, "ok"


register_rule("budget_within_limit", rule_budget_within_limit)
register_rule("no_forbidden_substring", rule_no_forbidden_substring)
register_rule("unique_non_empty_ids", rule_unique_non_empty_ids)


def generate_planted_case(rule_id: str, seed: int = 42) -> dict[str, Any]:
    """Deterministically generate a noisy failing case for a built-in rule."""
    rng = random.Random(seed)
    if rule_id == "budget_within_limit":
        budget = rng.randint(5, 20)
        steps = [
            {
                "name": f"step_{i}_{'x' * rng.randint(4, 12)}",
                "cost": rng.randint(0, 3),
                "note": "padding " * rng.randint(1, 5),
            }
            for i in range(6)
        ]
        # Plant a clear budget violation in the middle.
        steps.insert(
            3,
            {
                "name": "planted_overspend_step_extra_padding",
                "cost": budget + rng.randint(10, 50),
                "note": "redundant diagnostic context",
            },
        )
        return {
            "budget": budget,
            "steps": steps,
            "metadata": {"run_tag": f"demo-{seed}", "extra": [1, 2, 3, 4, 5]},
        }
    if rule_id == "no_forbidden_substring":
        token = "LEAK"
        messages = [f"benign message {i} " + ("abc " * rng.randint(2, 6)) for i in range(6)]
        messages.insert(2, f"prefix padding {token} suffix padding " + ("z" * 15))
        return {
            "forbidden": token,
            "messages": messages,
            "unused_notes": ["noise_a", "noise_b", "noise_c"],
        }
    if rule_id == "unique_non_empty_ids":
        items = [{"id": f"item_{i}", "payload": "p" * rng.randint(5, 15)} for i in range(6)]
        items.insert(4, {"id": "item_1", "payload": "duplicate_payload_padding"})
        return {"items": items, "extra_flag": True}
    raise KeyError(f"No built-in generator for rule_id={rule_id!r}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m evals.compare.shrink",
        description="Delta-debugging shrinker and fixture replay harness for evals/compare.",
    )
    parser.add_argument(
        "--list-rules",
        action="store_true",
        help="List registered built-in verifier rule IDs.",
    )
    parser.add_argument(
        "--shrink-demo",
        action="store_true",
        help="Generate a planted failing case for --rule/--seed, shrink it, and optionally save.",
    )
    parser.add_argument(
        "--rule",
        default="budget_within_limit",
        help="Rule ID for --shrink-demo (default: budget_within_limit).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Deterministic RNG seed for --shrink-demo (default: 42).",
    )
    parser.add_argument(
        "--save",
        type=str,
        default=None,
        help="Optional directory or .json file path to save the shrunk fixture.",
    )
    parser.add_argument(
        "--replay",
        nargs="?",
        const=str(DEFAULT_FIXTURES_DIR),
        default=None,
        help="Replay a fixture JSON file or directory (default: evals/compare/fixtures).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.list_rules:
        ids = list_rules()
        if args.json:
            print(json.dumps({"rules": ids}, indent=2))
        else:
            for rid in ids:
                print(rid)
        return 0

    if args.shrink_demo:
        case = generate_planted_case(args.rule, seed=args.seed)
        res = shrink_case(case, rule_id=args.rule, seed=args.seed)
        saved_path: str | None = None
        if args.save and res.violated:
            target = Path(args.save)
            if target.suffix == ".json":
                saved = save_fixture(res, fixtures_dir=target.parent, filename=target.name)
            else:
                saved = save_fixture(res, fixtures_dir=target)
            saved_path = str(saved)
        payload = {
            "rule_id": res.rule_id,
            "seed": res.seed,
            "violated": res.violated,
            "shrunk": res.shrunk,
            "original_size": res.original_size,
            "shrunk_size": res.shrunk_size,
            "shrink_steps": res.shrink_steps,
            "failure_reason": res.failure_reason,
            "shrunk_input": res.shrunk_input,
            "saved_path": saved_path,
        }
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(
                f"SHRINK rule={res.rule_id} seed={res.seed} violated={res.violated} "
                f"size={res.original_size}->{res.shrunk_size} steps={res.shrink_steps}"
            )
            if saved_path:
                print(f"SAVED {saved_path}")
        return 0 if res.violated else 1

    # Default action (or --replay): replay fixtures under DEFAULT_FIXTURES_DIR or given path.
    target = Path(args.replay) if args.replay is not None else DEFAULT_FIXTURES_DIR
    if target.is_file():
        results = [replay_fixture(target)]
    else:
        results = replay_directory(target)

    all_reproduced = bool(results) and all(r.violated and r.matches_recorded_failure for r in results)
    if args.json:
        print(
            json.dumps(
                {
                    "ok": all_reproduced,
                    "count": len(results),
                    "results": [r.to_dict() for r in results],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        for r in results:
            if r.violated and r.matches_recorded_failure:
                status = "FAIL_REPRODUCED"
            elif r.violated:
                status = "FAIL_MISMATCH"
            else:
                status = "UNEXPECTED_PASS"
            print(
                f"{status} fixture={r.fixture_id} rule={r.rule_id} seed={r.seed} "
                f"matches={r.matches_recorded_failure} reason={r.reason}"
            )
        if not results:
            print(f"NO_FIXTURES path={target}")
    return 0 if all_reproduced else 1


if __name__ == "__main__":
    raise SystemExit(main())

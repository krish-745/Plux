"""Three planner and evaluation invariants: R-013 determinism, R-008 style twins, R-051 held-out seal."""
from __future__ import annotations

import copy
from pathlib import Path

from evals.invariants import planner, seal

STYLE_LEVERS = ("language", "voice")
SYNTHETIC_BASES = ("S028", "S026", "S013", "S1024", "N01")


def _fact(value) -> dict:
    return {"value": value, "source": "self_declared", "strength": "weak", "as_of": "2026-11-29"}


def _synthetic_mutations(raw: dict) -> list[tuple[str, dict]]:
    """Build style-only and interest-only twin variants of a visible student profile."""
    variants: list[tuple[str, dict]] = []

    def _pref_variant(name: str, key: str, alt: str) -> None:
        v = copy.deepcopy(raw)
        prefs = v.setdefault("preferences", {})
        cur = (prefs.get(key) or {}).get("value")
        new_val = alt if cur != alt else ("en" if key == "language" else "crisp")
        prefs[key] = _fact(new_val)
        variants.append((name, v))

    _pref_variant("language", "language", "hinglish")
    _pref_variant("voice_style", "voice_style", "strict")
    _pref_variant("resource_style", "resource_style", "video_only")
    _pref_variant("motivation", "motivation", "wants_rewards")
    _pref_variant("step_length", "step_length", "long")
    _pref_variant("ai_use", "ai_use", "writes_assignments")

    v_int = copy.deepcopy(raw)
    v_int["interests"] = [_fact("competitive origami and acoustic guitar")]
    variants.append(("interests_only", v_int))
    return variants


def _find_dev_profile(sid: str) -> Path:
    for d in (
        planner.STUDENTS_ROOT / "profiles",
        planner.STUDENTS_ROOT / "named",
        planner.COHORT150_ROOT / "profiles",
        planner.COHORT150_ROOT / "named",
    ):
        p = d / f"{sid}.yaml"
        if p.is_file():
            return p
    raise FileNotFoundError(f"dev student profile not found: {sid}")


def check_determinism(world: tuple | None = None, include_heldout: bool = True) -> dict:
    """R-013: running the planner twice on the same input gives byte-identical plans across the 150 cohort.

    Held-out students are evaluated in aggregate only: no held-out ID or profile content is returned or printed.
    """
    from experiments.prototype_1_3 import kt_variants as V
    from prototype.api.engine import BELIEF_VARIANT

    if include_heldout:
        seal.ensure_heldout()

    kg, c2l = world if world is not None else planner.load_world()
    dev_paths, heldout_paths = planner.cohort_paths()
    if not include_heldout:
        heldout_paths = []

    dev_passed = 0
    dev_failed: list[dict] = []
    heldout_passed = 0
    heldout_failed = 0

    with V.installed(V.VARIANTS[BELIEF_VARIANT]):
        st1, b1 = planner.make_buddy(kg)
        st2, b2 = planner.make_buddy(kg)

        for path in dev_paths:
            raw = planner.load_yaml(path)
            sid = raw["id"]
            try:
                pd = planner.to_profile_dict(raw, kg, c2l)
                p1 = planner.plan_once(b1, st1, pd)
                p2 = planner.plan_once(b2, st2, pd)
                if p1 == p2:
                    dev_passed += 1
                else:
                    dev_failed.append({"sid": sid, "reason": "non-identical plan bytes"})
            except Exception as exc:  # noqa: BLE001
                dev_failed.append({"sid": sid, "reason": f"{type(exc).__name__}: {exc}"})

        for path in heldout_paths:
            raw = planner.load_yaml(path)
            try:
                pd = planner.to_profile_dict(raw, kg, c2l)
                p1 = planner.plan_once(b1, st1, pd)
                p2 = planner.plan_once(b2, st2, pd)
                if p1 == p2:
                    heldout_passed += 1
                else:
                    heldout_failed += 1
            except Exception:  # noqa: BLE001
                heldout_failed += 1

    ok = (
        len(dev_failed) == 0
        and heldout_failed == 0
        and len(dev_paths) >= 120
        and (not include_heldout or len(heldout_paths) == 30)
    )
    return {
        "ok": ok,
        "dev_total": len(dev_paths),
        "dev_passed": dev_passed,
        "dev_failed": dev_failed,
        "heldout_total": len(heldout_paths),
        "heldout_passed": heldout_passed,
        "heldout_failed": heldout_failed,
        "total": len(dev_paths) + len(heldout_paths),
        "passed": dev_passed + heldout_passed,
    }


def check_style_twins(world: tuple | None = None) -> dict:
    """R-008: students differing only in learning style or interest-only fields get byte-identical plans."""
    from experiments.prototype_1_3 import kt_variants as V
    from prototype.api.engine import BELIEF_VARIANT

    kg, c2l = world if world is not None else planner.load_world()

    # 1. Cohort150 style twins (e.g. T13 language, T14 voice)
    cohort_pairs: list[tuple[str, str, str, dict, dict]] = []
    hidden_dir = planner.COHORT150_ROOT / "hidden"
    for hp in sorted(hidden_dir.glob("*.yaml")):
        h = planner.load_yaml(hp)
        meta = h.get("meta") or {}
        if meta.get("group") == "twin" and meta.get("lever") in STYLE_LEVERS:
            tid = h["id"]
            bid = meta["twin_of"]
            lever = meta["lever"]
            bvis = planner.load_yaml(_find_dev_profile(bid))
            tvis = planner.load_yaml(_find_dev_profile(tid))
            cohort_pairs.append((bid, tid, lever, bvis, tvis))

    # 2. Synthetic learning-style and interest-only twins on representative dev profiles
    synthetic_pairs: list[tuple[str, str, str, dict, dict]] = []
    for bid in SYNTHETIC_BASES:
        bvis = planner.load_yaml(_find_dev_profile(bid))
        for lever, tvis in _synthetic_mutations(bvis):
            tid = f"{bid}__twin_{lever}"
            tvis["id"] = tid
            synthetic_pairs.append((bid, tid, lever, bvis, tvis))

    passed = 0
    failed: list[dict] = []
    base_cache: dict[str, bytes] = {}

    with V.installed(V.VARIANTS[BELIEF_VARIANT]):
        st_base, b_base = planner.make_buddy(kg)
        st_twin, b_twin = planner.make_buddy(kg)

        for bid, tid, lever, bvis, tvis in cohort_pairs + synthetic_pairs:
            try:
                if bid not in base_cache:
                    bpd = planner.to_profile_dict(bvis, kg, c2l)
                    base_cache[bid] = planner.plan_once(b_base, st_base, bpd)
                tpd = planner.to_profile_dict(tvis, kg, c2l)
                twin_bytes = planner.plan_once(b_twin, st_twin, tpd)
                if base_cache[bid] == twin_bytes:
                    passed += 1
                else:
                    failed.append({"base": bid, "twin": tid, "lever": lever, "reason": "plan bytes differ"})
            except Exception as exc:  # noqa: BLE001
                failed.append({"base": bid, "twin": tid, "lever": lever, "reason": f"{type(exc).__name__}: {exc}"})

    total = len(cohort_pairs) + len(synthetic_pairs)
    return {
        "ok": len(failed) == 0 and len(cohort_pairs) >= 2 and total > 0,
        "cohort_twins": len(cohort_pairs),
        "synthetic_twins": len(synthetic_pairs),
        "total": total,
        "passed": passed,
        "failed": failed,
    }


def check_heldout_seal() -> dict:
    """R-051: verify held-out student files match the committed sha256 seal."""
    return seal.verify_seal()

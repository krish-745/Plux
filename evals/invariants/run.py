"""Suite runner for evals/invariants (R-013 determinism, R-008 style twins, R-051 held-out seal).

Exposes `run() -> dict` returning `{"status": "PASS" | "FAIL", "summary": str, "checks": {...}}`
matching the `evals/suites.py` contract. FAKE MODE ONLY (LLM_FAKE=1; no outbound network calls).
Held-out students are reported as aggregates and sha256 only; content and IDs are never printed.
"""
from __future__ import annotations

from evals.invariants import checks, planner


def run(**_) -> dict:
    """Run all three invariant checks (R-013, R-008, R-051) in fake mode."""
    seal_res = checks.check_heldout_seal()
    world = planner.load_world()
    det_res = checks.check_determinism(world=world, include_heldout=True)
    twin_res = checks.check_style_twins(world=world)

    all_ok = bool(seal_res["ok"] and det_res["ok"] and twin_res["ok"])
    sha_short = (seal_res.get("actual") or "none")[:12]
    summary = (
        f"R-013 determinism {det_res['dev_passed']}/{det_res['dev_total']} dev "
        f"+ {det_res['heldout_passed']}/{det_res['heldout_total']} held-out; "
        f"R-008 style twins {twin_res['passed']}/{twin_res['total']} "
        f"(cohort {twin_res['cohort_twins']}, synthetic {twin_res['synthetic_twins']}); "
        f"R-051 seal {'OK' if seal_res['ok'] else 'FAIL'} ({seal_res['students']} students, sha256={sha_short})"
    )
    return {
        "status": "PASS" if all_ok else "FAIL",
        "summary": summary,
        "checks": {
            "determinism": det_res,
            "style_twins": twin_res,
            "heldout_seal": seal_res,
        },
    }


def main() -> int:
    res = run()
    print(f"{res['status']}  {res['summary']}")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

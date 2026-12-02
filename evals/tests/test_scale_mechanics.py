"""Quality and staging coverage for the mechanics prerequisite question wave."""

import os
from collections import Counter
from math import cos, pi, radians, sin, sqrt, tan

import pytest

from evals.learning_loop.scale_mechanics import FORMS, SKILLS, _case_params, generate


def _independent_key(skill, slot, a, b, c):
    """Second implementation for all answer forms; deliberately does not call the generator solver."""
    form = FORMS[slot // 3]
    if skill == "area_moment_of_inertia":
        w, h, d = a, b, c
        ic = w * h**3 / 12
        if form == FORMS[0]:
            return f"{ic:.3f} cm^4"
        if form == FORMS[1]:
            return f"{ic + w * h * d * d:.3f} cm^4"
        if form == FORMS[2]:
            return "4 times as large"
        return f"{ic + w * h * d * d:.3f} cm^4"
    if skill == "dry_friction":
        m, theta = a + 2, 5 + 3 * c
        demand = m * 10 * sin(radians(theta))
        capacity = round(max(0.35 + b / 20, tan(radians(theta)) + 0.25), 2) * m * 10 * cos(radians(theta))
        if form == FORMS[0]:
            return f"{demand:.2f} N; rest is feasible"
        if form == FORMS[1]:
            return f"{capacity:.2f} N"
        if form == FORMS[2]:
            return f"{tan(radians(theta)):.3f}"
        return f"{demand:.2f} N; no slip"
    if skill == "centroids":
        w1, h1, w2, h2 = a, b, c, a + 1
        area1, area2 = w1 * h1, w2 * h2
        y = (area1 * h1 / 2 + area2 * h2 / 2) / (area1 + area2)
        if form in (FORMS[0], FORMS[3]):
            return f"{y:.3f} cm"
        if form == FORMS[1]:
            t = min(a, b, c)
            af = (a + t) * t
            aw = b * t
            ao = t * t
            return f"{(af * t / 2 + aw * b / 2 - ao * t / 2) / (af + aw - ao):.3f} cm"
        before = h1 / 2
        extra = w2 * h1
        after = (area1 * before + extra * (h1 + h1 / 2)) / (area1 + extra)
        return f"{after - before:.3f} cm upward"
    if skill == "system_of_particles_momentum":
        m1, m2, v1, v2 = a, b, c, -(c + 1)
        p = m1 * v1 + m2 * v2
        if form == FORMS[0] or form == FORMS[3]:
            return f"{p} kg·m/s"
        return f"{p / (m1 + m2):.3f} m/s"
    if skill == "potential_equilibrium":
        alpha = a + 1
        root = sqrt(alpha)
        if form in (FORMS[0], FORMS[3]):
            return f"x=±{root:.3f}: stable minima"
        if form == FORMS[1]:
            return "x=0: unstable maximum"
        return f"{sqrt(2 * alpha) / root:.3f} times farther from zero"
    torque, length, diameter = 2 * a, b, c + 2
    polar = pi * diameter**4 / 32
    theta = torque * 1_000_000 * length / (80_000 * polar)
    if form in (FORMS[0], FORMS[3]):
        return f"{theta:.6f} rad"
    if form == FORMS[1]:
        return f"{torque * 1000 * (diameter / 2) / polar:.3f} N/mm²"
    return "1/16 as large"


def test_scale_mechanics_candidates_are_deterministic_unique_and_keyed():
    from kg.release import g1

    for seed in range(21):
        groups = generate(seed)
        assert list(groups) == list(SKILLS)
        assert generate(seed) == groups
        all_items = [item for rows in groups.values() for item in rows]
        assert len(all_items) == 72
        assert len({item["id"] for item in all_items}) == 72
        assert len({item["question_text"] for item in all_items}) == 72, [
            (a["id"], b["id"], a["question_text"])
            for i, a in enumerate(all_items)
            for b in all_items[i + 1 :]
            if a["question_text"] == b["question_text"]
        ]
        for skill, rows in groups.items():
            assert len(rows) == 12
            assert Counter(item["reasoning_form"] for item in rows) == Counter({form: 3 for form in FORMS})
            for slot, item in enumerate(rows):
                assert item["id"].startswith("g_scale_mechanics_")
                assert item["answer"] in "ABCD"
                assert len(item["options"]) == 4
                assert len(set(item["options"])) == 4
                assert item["tests"] == [{"skill": skill, "w": 1.0}]
                assert item["needs_figure"] is False
                assert all(f"{letter} (" in item["solution"] for letter in "ABCD")
                a, b, c = _case_params(seed, skill, slot)
                expected = _independent_key(skill, slot, a, b, c)
                assert item["options"]["ABCD".index(item["answer"])] == expected
                assert not g1({**item, "kind": "question"}, item)
    assert generate(22) != generate(21)


def test_scale_mechanics_candidates_admit_to_disposable_question_wave():
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set disposable PostgreSQL variables to run the draft staging check")
    from evals.learning_loop.question_wave import audit_wave
    from evals.metamorphic import run as meta

    assert meta._ensure_env_and_db()
    report = audit_wave({"common": [item for rows in generate(23).values() for item in rows]})
    assert report["draft_questions"] == 72
    assert set(report["skills"]) == set(SKILLS)
    for skill in SKILLS:
        row = report["skills"][skill]
        assert row["drafts_eligible"] + len(row["drafts_as_exercise"]) == 12
        assert len(row["reasoning_forms_eligible"]) >= 3
        assert row["eligible_after"] >= 9


def test_seed_zero_key_pins():
    groups = generate(0)
    expected = {
        "area_moment_of_inertia": ["10.667 cm^4", "2496.000 cm^4", "4 times as large", "56880.000 cm^4"],
        "dry_friction": ["5.57 N; rest is feasible", "59.86 N", "0.554", "129.29 N; no slip"],
        "centroids": ["1.750 cm", "4.556 cm", "2.917 cm upward", "7.817 cm"],
        "system_of_particles_momentum": ["-6 kg·m/s", "0.750 m/s", "1.750 m/s", "80 kg·m/s"],
        "potential_equilibrium": [
            "x=±1.732: stable minima",
            "x=0: unstable maximum",
            "1.414 times farther from zero",
            "x=±4.583: stable minima",
        ],
        "torsion_circular_shafts": ["0.589463 rad", "111.780 N/mm²", "1/16 as large", "1.637287 rad"],
    }
    assert {
        skill: [item["options"]["ABCD".index(item["answer"])] for item in rows[::3]] for skill, rows in groups.items()
    } == expected

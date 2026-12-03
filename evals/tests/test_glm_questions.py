"""Deterministic structural and parametric checks for GLM MCQ candidates."""

import math

from evals.learning_loop import glm_questions as glm


def test_generate_contract_and_pinned_seeds():
    for seed in range(20):
        rows = glm.generate(seed)
        assert len(rows) == 12
        assert [r["reasoning_form"] for r in rows] == [f for f in glm.FORMS for _ in range(4)]
        assert len({r["id"] for r in rows}) == 12
        for row in rows:
            assert row["id"].startswith("g_")
            assert row["format"] == "mcq"
            assert len(row["options"]) == 4 and len(set(row["options"])) == 4
            assert row["answer"] in "ABCD"
            assert row["options"]["ABCD".index(row["answer"])]
            assert row["tests"] == [{"skill": "glm_components", "w": 1.0}]
            assert row["needs_figure"] is False
            assert row["provenance"]["seed"] in range(seed, seed + 4)
            assert sum(glm._check(row["reasoning_form"], row["provenance"]["seed"], o) for o in row["options"]) == 1
            assert glm.generate(seed) == rows


def test_exact_linear_predictor_oracle_1000_cases():
    for seed in range(1000):
        b0, b1, x = glm._parameters(seed)
        assert glm._check("linear_predictor", seed, str(b0 + b1 * x))
        assert not glm._check("linear_predictor", seed, str(b0 + b1 * x + 1))


def test_inverse_link_formula_oracles_1000_cases_each():
    for link in ("logit", "probit", "log"):
        seeds = [s for s in range(12000) if glm.ENTITIES[s % len(glm.ENTITIES)][2] == link][:1000]
        assert len(seeds) == 1000
        for seed in seeds:
            eta = glm._eta(seed)
            expr = glm._key("inverse_link", seed)
            if link == "logit":
                exact = 1 / (1 + math.exp(-eta))
                assert expr == f"1/(1+exp(-({eta})))"
            elif link == "probit":
                exact = (1 + math.erf(eta / math.sqrt(2))) / 2
                assert expr == f"Phi({eta})"
            else:
                exact = math.exp(eta)
                assert expr == f"exp({eta})"
            assert 0 <= exact <= 1 if link != "log" else exact > 0
            _, options, key, _ = glm._case("inverse_link", seed)
            values = {
                f"1/(1+exp(-({eta})))": 1 / (1 + math.exp(-eta)),
                f"Phi({eta})": (1 + math.erf(eta / math.sqrt(2))) / 2,
                f"exp({eta})": math.exp(eta),
                str(eta): eta,
            }
            assert len({values[option] for option in options}) == 4
            assert key == expr and values[expr] == exact


def test_component_oracle_1000_cases():
    for seed in range(1000):
        expected = glm._key("identify_components", seed)
        assert glm._check("identify_components", seed, expected)
        assert not glm._check("identify_components", seed, "wrong")

"""Original, independently checked GLM structure questions for QB-01."""

from __future__ import annotations

import math
import random

SKILL = "glm_components"
VERSION = 2
FORMS = ("identify_components", "linear_predictor", "inverse_link")
ENTITIES = (
    ("binary employment indicator", "Bernoulli", "logit"),
    ("number of clinic visits", "Poisson", "log"),
    ("binary programme enrollment", "Bernoulli", "probit"),
    ("count of purchases", "Poisson", "log"),
    ("binary loan approval indicator", "Bernoulli", "logit"),
    ("number of job applications", "Poisson", "log"),
    ("binary benefit take-up indicator", "Bernoulli", "probit"),
    ("count of quarterly claims", "Poisson", "log"),
    ("binary union membership indicator", "Bernoulli", "logit"),
    ("count of monthly transactions", "Poisson", "log"),
    ("binary training participation indicator", "Bernoulli", "probit"),
    ("count of customer visits", "Poisson", "log"),
)


def _cdf(x: float) -> float:
    return (1 + math.erf(x / math.sqrt(2))) / 2


def _parameters(seed: int):
    b0 = (-2, -1, 0, 1, 2, 3)[seed % 6]
    b1 = (1, 2, -1, 3, -2, 1)[(seed // 2) % 6]
    x = (1, 2, 3, -1)[(seed // 3) % 4]
    return b0, b1, x


def _eta(seed: int) -> float:
    # At zero, the inverse probit and inverse logit give the same value.
    return (-1.5, -0.5, -2.0, 0.5, 1.5, 2.0)[seed % 6]


def _key(form: str, seed: int) -> str:
    if form == "identify_components":
        _, family, link = ENTITIES[seed % len(ENTITIES)]
        return f"{family}; beta_0 + beta_1 x; {link}"
    if form == "linear_predictor":
        b0, b1, x = _parameters(seed)
        return str(b0 + b1 * x)
    if form == "inverse_link":
        _, family, link = ENTITIES[seed % len(ENTITIES)]
        eta = _eta(seed)
        return {"logit": f"1/(1+exp(-({eta})))", "probit": f"Phi({eta})", "log": f"exp({eta})"}[link]
    raise ValueError(f"Unknown form: {form}")


def _check(form: str, seed: int, proposed: str) -> bool:
    """Independent exact-answer oracle; it does not inspect rendered options."""
    return proposed == _key(form, seed)


def _case(form: str, seed: int):
    outcome, family, link = ENTITIES[seed % len(ENTITIES)]
    if form == "identify_components":
        stem = (
            f"For {outcome}, suppose Y|x has a {family} distribution and "
            f"g(E[Y|x]) = beta_0 + beta_1 x using the {link} link. "
            "Which triple is (random component; systematic component; link)?"
        )
        key = _key(form, seed)
        options = [
            key,
            f"{family}; g(beta_0 + beta_1 x); identity",
            f"Normal; beta_0 + beta_1 x; {link}",
            f"{family}; beta_0 + beta_1 x; identity",
        ]
        solution = (
            f"The {family} distribution is the random component. The systematic component is beta_0 + beta_1 x, "
            f"and {link} is the link."
        )
    elif form == "linear_predictor":
        b0, b1, x = _parameters(seed)
        value = b0 + b1 * x
        stem = (
            f"A GLM has eta = beta_0 + beta_1 x, with beta_0={b0}, beta_1={b1}, and x={x}. "
            "What is the exact linear predictor eta?"
        )
        key = str(value)
        misconceptions = [b1 * x, b0 + x, b0 + b1, b0 - b1 * x]
        distractors = dict.fromkeys(str(candidate) for candidate in misconceptions if candidate != value)
        for offset in (1, -1, 2):
            distractors.setdefault(str(value + offset), None)
        options = [key, *list(distractors)[:3]]
        solution = f"Substitute into eta = beta_0 + beta_1 x: {b0} + ({b1})({x}) = {value}."
    elif form == "inverse_link":
        eta = _eta(seed)
        key = _key(form, seed)
        options = [f"1/(1+exp(-({eta})))", f"Phi({eta})", f"exp({eta})", str(eta)]
        value = {"logit": 1 / (1 + math.exp(-eta)), "probit": _cdf(eta), "log": math.exp(eta)}[link]
        stem = (
            f"A {family} model uses the {link} link and linear predictor eta={eta}. "
            "Which expression gives the fitted mean E[Y|x]? Here Phi is the standard normal CDF."
        )
        solution = {
            "logit": f"The inverse logit is 1/(1+exp(-eta)); here it is {value:.6g}.",
            "probit": f"The inverse probit is Phi(eta); here Phi({eta}) = {value:.6g}.",
            "log": f"The inverse log link is exp(eta); here exp({eta}) = {value:.6g}.",
        }[link]
    else:
        raise ValueError(f"Unknown form: {form}")
    return stem, options, key, solution


def generate(seed: int = 0) -> list[dict]:
    """Return twelve stable MCQs, four consecutive variants in each form."""
    rows = []
    for form in FORMS:
        for offset in range(4):
            case_seed = seed + offset
            stem, options, key, solution = _case(form, case_seed)
            if not _check(form, case_seed, key):
                raise ValueError(f"key check failed: {form}/{case_seed}")
            random.Random(f"glm:{form}:{case_seed}:options").shuffle(options)
            if len(set(options)) != 4 or sum(_check(form, case_seed, choice) for choice in options) != 1:
                raise ValueError(f"ambiguous choices: {form}/{case_seed}")
            rows.append(
                {
                    "id": f"g_glm_{form}_v{VERSION}_{case_seed:04d}",
                    "question_text": stem,
                    "format": "mcq",
                    "options": options,
                    "answer": "ABCD"[options.index(key)],
                    "solution": solution,
                    "reasoning_form": form,
                    "tests": [{"skill": SKILL, "w": 1.0}],
                    "provenance": {"kind": "original_eval_only", "family": "glm", "seed": case_seed},
                    "needs_figure": False,
                }
            )
    return rows

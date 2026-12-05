import itertools
import json
import math
import random
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

import numpy as np

from bank.common import OUT, band, check_item, check_spread
from bank.families.quant_finance import generate as g

ITEMS = g.generate(0)


def _meta(item):
    n = int(item["id"].rsplit("_", 1)[1]) - 1
    return g.SKILLS[n // 9], (n % 9) // 3, n % 3


def _val(item):
    if item["format"] == "numeric":
        return float(F(item["answer"]))
    return float(F(item["options"]["ABCD".index(item["answer"])]))


def _p(item):
    sk, lv, va = _meta(item)
    p = g.problem(sk, lv, va, 0)
    return p if p["stem"] in item["question_text"] else None


def test_schema_spread_and_counts():
    assert len(ITEMS) == 153
    assert all(not check_item(i) for i in ITEMS), [check_item(i) for i in ITEMS if check_item(i)][:3]
    assert not check_spread(ITEMS)
    c = Counter(m["skill"] for i in ITEMS for m in [i["tests"][0]])
    assert set(c) == set(g.SKILLS) and set(c.values()) == {9}
    for i in ITEMS:
        assert abs(sum(t["w"] for t in i["tests"]) - 1.0) < 1e-9
        assert 2 <= len(i["solution"].splitlines()) <= 5
    for sk in g.SKILLS:
        bands = Counter(band(i["difficulty_raw"]) for i in ITEMS if i["tests"][0]["skill"] == sk)
        assert bands == {"easy": 3, "medium": 3, "hard": 3}, (sk, bands)
    fm = Counter(i["format"] for i in ITEMS)
    assert fm["mcq"] >= 40 and fm["numeric"] >= 40


def test_published_output_matches_generate_zero():
    rows = [json.loads(x) for x in (OUT / "quant_finance.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows == json.loads(json.dumps(sorted(g.generate(0), key=lambda i: i["id"])))
    assert g.generate(0) == g.generate(0)


def test_mcq_distractors_distinct_and_reasoned():
    for i in ITEMS:
        if i["format"] != "mcq":
            continue
        floats = [float(F(o)) for o in i["options"]]
        key = "ABCD".index(i["answer"])
        assert len({round(f, 9) for f in floats}) == 4
        assert all(abs(floats[k] - floats[key]) > 1e-9 for k in range(4) if k != key)
        assert i["distractor_reasons"][key] == "" and all(r for k, r in enumerate(i["distractor_reasons"]) if k != key)
    assert max(Counter(i["answer"] for i in ITEMS if i["format"] == "mcq").values()) <= 20


def test_numeric_stem_states_rounding_and_tolerance():
    for i in ITEMS:
        if i["format"] == "numeric":
            assert "rounded to" in i["question_text"] or "exact integer" in i["question_text"]
            assert i["tolerance"] >= 0
            assert abs(float(i["answer"]) - i["answer_value"]) < 1e-12


def test_other_seeds_valid():
    for seed in range(1, 5):
        its = g.generate(seed)
        assert len(its) == 153 and all(not check_item(i) for i in its)


# ---------- independent re-computation (different method from the generator's two) ----------

def _paths_price(S0, K, u, d, R, n, kind):
    q = (R - d) / (u - d)
    tot = 0
    for path in itertools.product((0, 1), repeat=n):
        s, pr = S0, 1
        for m in path:
            s, pr = s * (u if m else d), pr * (q if m else 1 - q)
        tot += pr * (max(s - K, 0) if kind == "call" else max(K - s, 0))
    return float(tot / R ** n)


def _crr_bs(S, K, r, sig, T, kind, n=3000):
    dt = T / n
    u = math.exp(sig * math.sqrt(dt))
    d = 1 / u
    q = (math.exp(r * dt) - d) / (u - d)
    disc = math.exp(-r * dt)
    j = np.arange(n + 1)
    st = S * u ** j * d ** (n - j)
    v = np.maximum(st - K, 0) if kind == "call" else np.maximum(K - st, 0)
    for _ in range(n):
        v = disc * (q * v[1:] + (1 - q) * v[:-1])
    return float(v[0])


def _mc_walk(p, i, N, seed=7, sims=40000):
    rng = np.random.default_rng(seed)
    p = float(p)
    pos = np.full(sims, i)
    steps = np.zeros(sims)
    alive = np.ones(sims, bool)
    while alive.any():
        pos[alive] += np.where(rng.random(alive.sum()) < p, 1, -1)
        steps[alive] += 1
        alive &= (pos > 0) & (pos < N)
    return float((pos == N).mean()), float(steps.mean())


def test_independent_recomputation_by_kind():
    seen = Counter()
    for it in ITEMS:
        p = _p(it)
        if p is None:
            continue
        k, P, val = p["kind"], p["params"], _val(it)
        tol = max(10 ** -p["dp"], 1e-9)
        if k == "bin_price":
            assert abs(val - _paths_price(P["S0"], P["K"], P["u"], P["d"], P["R"], P["n"], P["kind"])) < 0.006
        elif k in ("bs_call", "bs_put"):
            ref = _crr_bs(P["S"], P["K"], P["r"], P["sig"], P["T"], "call" if k == "bs_call" else "put")
            assert abs(val - ref) < 0.0025 * (P["S"] + P["K"]) + 0.02
        elif k == "bs_straddle":
            ref = _crr_bs(P["S"], P["K"], P["r"], P["sig"], P["T"], "call") + _crr_bs(P["S"], P["K"], P["r"], P["sig"], P["T"], "put")
            assert abs(val - ref) < 0.005 * (P["S"] + P["K"]) + 0.04
        elif k == "greek_putdelta":
            h = 0.5
            ref = (_crr_bs(P["S"] + h, P["K"], P["r"], P["sig"], P["T"], "put") - _crr_bs(P["S"] - h, P["K"], P["r"], P["sig"], P["T"], "put")) / (2 * h)
            assert abs(val - ref) < 0.006
        elif k in ("ruin_fair_ruin", "ruin_fair_reach", "ruin_unfair_reach", "ruin_unfair_broke", "ruin_big"):
            pr, dur = _mc_walk(P["p"], P["i"], P["N"])
            ref = {"ruin_fair_ruin": 1 - pr, "ruin_unfair_broke": 1 - pr}.get(k, pr)
            assert abs(val - ref) < 0.02, (k, val, ref)
        elif k in ("ruin_fair_dur", "ruin_unfair_dur", "ruin_big_dur"):
            pr, dur = _mc_walk(P["p"], P["i"], P["N"])
            assert abs(val - dur) < 0.04 * dur + 0.3, (k, val, dur)
        elif k in ("bond_price", "bond_semi"):
            m = 2 if k == "bond_semi" else 1
            cf = [(t / m, P["F"] * P["c"] / m) for t in range(1, P["n"] * m + 1)]
            cf[-1] = (cf[-1][0], cf[-1][1] + P["F"])
            assert abs(val - sum(c / (1 + P["y"] / m) ** (t * m) for t, c in cf)) < 0.006
        elif k == "bond_ytm2":
            y = (val)
            assert abs(P["C"] / (1 + y) + (P["C"] + P["F"]) / (1 + y) ** 2 - P["pr"]) < 0.1
        elif k == "dur_mac":
            n, y = P["n"], P["y"]
            C = P["F"] * P["c"]
            cfs = [C] * (n - 1) + [C + P["F"]]
            pv = [cf / (1 + y) ** t for t, cf in enumerate(cfs, 1)]
            assert abs(val - sum(t * x for t, x in enumerate(pv, 1)) / sum(pv)) < 5e-4
        elif k in ("ar_k", "ar_far", "ar_3"):
            rng = np.random.default_rng(3)
            kk = P.get("k", 3)
            x = np.full(20000, P["r0"])
            for _ in range(kk):
                x = P["c"] + P["ph"] * x + rng.normal(0, 1, x.size)
            assert abs(val - x.mean()) < 0.05
        elif k in ("mv_var", "mv_sd"):
            rng = np.random.default_rng(1)
            cov = [[P["s1"] ** 2, P["rho"] * P["s1"] * P["s2"]], [P["rho"] * P["s1"] * P["s2"], P["s2"] ** 2]]
            xs = rng.multivariate_normal([0, 0], cov, 400000) @ np.array([P["w"], 1 - P["w"]])
            ref = xs.var() if k == "mv_var" else xs.std()
            assert abs(val - ref) < 0.02 * ref
        elif k == "garch_k":
            om, al, be = P["om"], P["al"], P["be"]
            rng = np.random.default_rng(5)
            s1 = om + al * P["e"] ** 2 + be * P["s2"]
            s = np.full(200000, s1)
            for _ in range(P["k"] - 1):
                e2 = s * rng.normal(size=s.size) ** 2
                s = om + al * e2 + be * s
            assert abs(val - s.mean()) < 0.03 * val
        else:
            continue
        seen[k] += 1
    # every independent kind above was actually reached
    assert {"bin_price", "bs_call", "ruin_fair_dur", "bond_price", "dur_mac", "ar_k", "mv_var", "garch_k"} <= set(seen), seen
    assert sum(seen.values()) >= 25


BS_PRICE_KINDS = {"bs_call", "bs_put", "bs_timevalue", "bs_parity", "bs_straddle", "bs_call2", "bs_digital"}


def test_black_scholes_keys_match_closed_form_and_state_assumptions():
    seen = 0
    for i in ITEMS:
        p = _p(i)
        if p and p["kind"] in BS_PRICE_KINDS:
            seen += 1
            assert abs(float(p["value"]) - float(p["check"])) <= 0.02, (i["id"], p["value"], p["check"])
            if i["format"] == "numeric":
                assert abs(float(i["answer"]) - float(p["check"])) <= 0.02 and i["tolerance"] >= 0.02
            assert "no dividends" in i["question_text"] or "non-dividend-paying" in i["question_text"], i["id"]
    assert seen >= 7


def test_no_impossible_mcq_options():
    for i in ITEMS:
        p = _p(i)
        if i["format"] != "mcq" or not p:
            continue
        vals = [float(F(o)) for o in i["options"]]
        if p["units"] == "probability":
            assert all(0 <= v <= 1 for v in vals), (i["id"], i["options"])
        if p["units"] == "percent squared":
            assert all(v >= 0 for v in vals), (i["id"], i["options"])
        if p["kind"].startswith("bs_") and p["units"] == "currency units":
            assert all(v >= 0 for v in vals), (i["id"], i["options"])


def test_stems_state_their_assumptions():
    for i in ITEMS:
        p = _p(i)
        q = i["question_text"]
        if p and p["kind"].startswith("var_") and p["kind"] != "var_hist":
            assert "positive loss" in q and "z" in q and ("normal" in q), i["id"]
            if p["kind"] in ("var_mean", "var_horizon_mean"):
                assert "mean is included" in q
            if i["format"] == "numeric":
                assert i["tolerance"] >= 0.005
        if p and p["kind"].startswith("ar_"):
            assert "white noise" in q and "percent" in q, i["id"]
        if p and p["kind"] in ("ito_mean", "ito_m2"):
            assert "constants" in q and "(2\\mu" not in q and i["tolerance"] >= 0.02
            assert all(len(x.split("= ")[-1].rstrip("$")) >= 8 for x in q.split("constants: ")[1].split(". What")[0].split(", "))

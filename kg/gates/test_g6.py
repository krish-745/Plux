import json

from kg.gates import g6_dupes as g6


def test_groups_keep_siblings_apart():
    assert g6.group("q_mex04_ese2025_75ac63_4_d") == g6.group("q_mex04_ese2025_75ac63_2_a")
    assert g6.group("q_mex04_ese2025_75ac63_4_d") != g6.group("q_mex04_ese2024_491f16_4_d")
    assert g6.group("g_mental_maths_0038") == g6.group("g_mental_maths_sprint_0025")
    assert g6.group("g_probability_0001") != g6.group("g_statistics_0001")


def test_jaccard():
    assert g6.jaccard("Find the mean.", "find the MEAN") == 1.0
    assert g6.jaccard("a b", "c d") == 0.0


def test_report_matches_its_rules():
    fails = json.loads((g6.HERE / "g6_fails.json").read_text(encoding="utf-8"))
    assert fails and all(f["cosine"] >= g6.COSINE or f["jaccard"] >= g6.JACCARD for f in fails)
    assert all(g6.group(f["a"]) != g6.group(f["b"]) for f in fails)
    assert len(json.loads((g6.HERE / "g6_planted.json").read_text(encoding="utf-8"))) == 10

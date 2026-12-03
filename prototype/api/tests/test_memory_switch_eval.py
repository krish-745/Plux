"""B-2d.2e and B-2d.2f: the repeatable memory-search sweep (evals/memory_switch) includes the deployed duplicate cut
0.65, prints the `hindi` category as its own line, and splits Devanagari from romanised probes. The numbers on a fake
embedder mean nothing; this checks the wiring and the report shape. The pure helpers need no database."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import numpy as np
import pytest

from evals.memory_switch import run as ms
from evals.memory_switch.cases import PROBES

ROOT = Path(__file__).resolve().parents[3]


def test_the_sweep_includes_the_deployed_duplicate_cut():
    compose = (ROOT / "prototype" / "compose.yaml").read_text(encoding="utf-8")
    shipped = float(re.search(r"MEMORY_DUP_COS:\s*\$\{MEMORY_DUP_COS:-([0-9.]+)\}", compose).group(1))
    assert shipped == ms.SHIPPED_DUP_COS == 0.65
    assert shipped in ms.DUP_COS and 0.70 in ms.DUP_COS and ms.DUP_COS == sorted(set(ms.DUP_COS))


def test_dup_sweep_reports_a_row_at_the_shipped_cut():
    def emb(texts, query):  # identical live and candidate text: cosine 1.0 for every pair
        return np.array([[1.0, 0.0] for _ in texts], dtype=np.float32)

    rows, cos = ms.dup_sweep(emb)
    assert [r["dup_cos"] for r in rows][:2] == [0.65, 0.70]
    at = next(r for r in rows if r["dup_cos"] == 0.65)
    assert at["recall"] == 1.0 and len(cos) == 16


def test_devanagari_and_romanised_probes_are_told_apart():
    hindi = [(i, p) for i, p in enumerate(PROBES) if p[1] == "hindi"]
    assert len(hindi) == 12
    dev = [i for i, p in hindi if ms.is_devanagari(p[2])]
    assert len(dev) == 2 and not ms.is_devanagari("shaam ke baad hi padhai hoti hai")
    picks = {i: (p[3] if i in dev else []) for i, p in enumerate(PROBES)}  # devanagari found, romanised all missed
    s = ms.score(picks)
    assert s["hindi_devanagari"]["recall"] == 1.0 and s["hindi_romanised"]["recall"] == 0.0
    assert s["hindi"]["recall"] == round(2 / 12, 3)
    rows = ms.hindi_probe_rows(picks)
    assert len(rows) == 12 and sum(r["script"] == "devanagari" for r in rows) == 2
    assert all(r["hit"] for r in rows if r["script"] == "devanagari") and not any(
        r["hit"] for r in rows if r["script"] == "romanised")
    line = ms.hindi_line("m", s)
    assert "hindi recall" in line and "romanised 0.0" in line and "devanagari 1.0" in line and "no gate floor" in line


def test_hindi_stays_out_of_the_switch_on_rule():
    assert ms.TARGETS == ("paraphrase", "hinglish") and "hindi" not in ms.TARGETS and "hindi" in ms.TARGETS_ALL


def test_the_door_run_in_fake_mode_prints_hindi_and_the_shipped_cut(client, tmp_path, capsys):
    from prototype.api import llm

    assert os.environ.get("LLM_FAKE") == "1"
    llm._llm = None
    out = tmp_path / "ms.json"
    assert ms.main(["--door", "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert "hindi recall" in text and "no gate floor" in text and "duplicate cut 0.65" in text
    res = json.loads(out.read_text(encoding="utf-8"))
    (model,) = res["models"].values()
    assert 0.65 in [d["dup_cos"] for d in model["dups"]]
    for b in model["best"].values():
        assert len(b["hindi_probes"]) == 12 and "hindi_devanagari" in b["by_category"]
    assert "hindi" in res["methods"]["words"]["by_category"]
    llm._llm = None

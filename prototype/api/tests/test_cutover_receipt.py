"""N2 receipt runner using the isolated Postgres fixture and fake model."""
from __future__ import annotations

import json

from evals.cutover.latency import measure
from evals.privacy.run import plux_privacy, professor_privacy
from prototype.api.engine import world


def test_privacy_receipt_on_both_routes(client, monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setenv("PLUX_LANES_L", "0")
    s1, s2, s3, s4 = world().student_ids[8:12]
    base, base_gates = professor_privacy(client, s1, s2, s3, s4)
    plux, plux_gates = plux_privacy(client, s3, s4)
    print("PROFESSOR", json.dumps({"results": base, "gates": base_gates}))
    print("PLUX", json.dumps({"results": plux, "gates": plux_gates}))
    assert all(base_gates.values())
    # T228: Plux memory is the shared store, so shared memory and shared Forget pass too. Session ownership is open.
    assert all(plux_gates[key] for key in ("local_save", "local_forget", "off_record", "isolation", "shared_memory",
                                           "forget")), plux_gates


def test_fake_latency_harness(client, monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setenv("PLUX_LANES_L", "0")
    results = measure(client, world().student_ids[0], turns=5)
    print("FAKE LATENCY", json.dumps(results))
    for row in results.values():
        assert row["turns"] == 5 and 0 <= row["p50_ms"] <= row["p95_ms"]

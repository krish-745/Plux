"""R-264: every item family honours the interface (bank/SPEC.md, PRD v2 04f §2).

- 20 pinned seeds: each generates without error, every item passes `check_item`, ids are unique.
- Same seed, same items; seed 0 is what `bank/out/<family>.jsonl` holds (the bank is built from it).
- No network: generation runs with sockets and DNS blocked, so a family that reaches out fails.
- 1,000 seeds (set FUNDA_SLOW=1): the same checks over seeds 0-999. Each family's generator computes its key two ways
  (e.g. Kildall vs MOP, BFS vs Bellman-Ford) and only keeps a draw where they agree; `check_item` re-checks the format,
  the key's shape and `answer == answer_value`.
"""
import importlib
import json
import os
import socket
from pathlib import Path

import pytest

from bank.common import OUT, check_item

FAMILIES = Path(__file__).resolve().parent / "families"


def _families():
    out = []
    for d in sorted(p for p in FAMILIES.iterdir() if p.is_dir() and not p.name.startswith("_")):
        mod = next((m for m in ("gen", "generate") if (d / f"{m}.py").exists()), None)
        if mod:  # gre_quant selects from a public set instead of generating
            out.append((d.name, f"bank.families.{d.name}.{mod}"))
    return out


FAMS = _families()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise OSError("network blocked in family tests (R-264)")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def _gen(module):
    return importlib.import_module(module).generate


def _check(fam, items, seed):
    bad = {i["id"]: e for i in items if (e := check_item(i))}
    assert not bad, f"{fam} seed {seed}: {dict(list(bad.items())[:3])}"
    assert len({i["id"] for i in items}) == len(items), f"{fam} seed {seed}: duplicate ids"


@pytest.mark.parametrize("fam,module", FAMS, ids=[f for f, _ in FAMS])
def test_twenty_pinned_seeds(fam, module):
    g = _gen(module)
    for seed in range(20):
        _check(fam, g(seed), seed)


@pytest.mark.parametrize("fam,module", FAMS, ids=[f for f, _ in FAMS])
def test_seed_zero_is_the_bank(fam, module):
    g = _gen(module)
    a = g(0)
    assert a == g(0), f"{fam}: same seed gave different items"
    assert g(7) == g(7), f"{fam}: seed 7 is not deterministic"
    pinned = [json.loads(line) for line in (OUT / f"{fam}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert json.loads(json.dumps(a)) == pinned, f"{fam}: bank/out/{fam}.jsonl is not generate(0); rerun the family"


@pytest.mark.skipif(not os.environ.get("FUNDA_SLOW"), reason="1,000-seed sweep; set FUNDA_SLOW=1")
@pytest.mark.parametrize("fam,module", FAMS, ids=[f for f, _ in FAMS])
def test_thousand_seeds(fam, module):
    g = _gen(module)
    for seed in range(1000):
        _check(fam, g(seed), seed)


def test_network_is_really_blocked():
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", 9))

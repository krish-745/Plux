"""LLM v2 step 11: the frontier block (docs/prd_v2/04c-agent-and-tools.md §4).

Decided 2026-12-01: the frontier lists goal skills from the graph (the same ids as the engine's topics); proof words
map from views.proof_state with misses (proven Proven; review_due, or practising with the last check missed, Shaky;
practising In progress; you_said_so and not_started Not started); it is its own section right after S2, capped at
150 tokens and never cut. Topic state comes only through views.model rows, never the engine's raw state."""

from __future__ import annotations

from prototype.api import context as C


def row(t, state, *, missed=False, belief=0.5, level=3, name=None):
    return {"topic": t, "name": name or t.replace("_", " "), "state": state, "goal_level": level,
            "progress": {"last_missed": missed, "belief": belief}}


ROWS = {r["topic"]: r for r in [
    row("kruskal_mst", "practising"),
    row("union_find", "practising", belief=0.3),
    row("sorting", "practising", missed=True, belief=0.2),
    row("graphs_basics", "proven"),
    row("greedy", "review_due", belief=0.6),
    row("heaps", "not_started"),
    row("prim_mst", "practising"),
]}
REQUIRES = {"kruskal_mst": ["union_find", "sorting", "graphs_basics", "greedy", "heaps"]}


def test_proof_words_map_with_misses():
    assert C.proof_word(row("a", "proven")) == "Proven"
    assert C.proof_word(row("a", "review_due")) == "Shaky"
    assert C.proof_word(row("a", "practising", missed=True)) == "Shaky"
    assert C.proof_word(row("a", "practising")) == "In progress"
    assert C.proof_word(row("a", "you_said_so")) == "Not started"
    assert C.proof_word(row("a", "not_started")) == "Not started"
    assert C.proof_word(None) == "Not started"


def test_frontier_order_focus_then_weak_prereqs_then_week():
    lines = C.frontier_lines(["kruskal_mst"], ROWS, REQUIRES, ["prim_mst", "kruskal_mst", "heaps"])
    ids = [x.split(" | ")[0] for x in lines]
    # focus; then prereqs that are In progress or Shaky, lowest belief first (Proven and Not started left out);
    # then this week's plan, in plan order, without duplicates
    assert ids == ["kruskal_mst", "sorting", "union_find", "greedy", "prim_mst", "heaps"]


def test_frontier_line_shape():
    lines = C.frontier_lines(["kruskal_mst"], ROWS, REQUIRES, [])
    assert lines[0] == "kruskal_mst | kruskal mst | In progress | 3"
    assert "sorting | sorting | Shaky | 3" in lines


def test_proven_focus_is_skipped_and_at_most_two_focus():
    lines = C.frontier_lines(["graphs_basics", "kruskal_mst", "prim_mst", "heaps"], ROWS, {}, [])
    assert [x.split(" | ")[0] for x in lines] == ["kruskal_mst", "prim_mst"]


def test_at_most_four_prereqs_and_ten_lines():
    rows = {f"p{i}": row(f"p{i}", "practising", belief=i / 10) for i in range(8)}
    rows["f"] = row("f", "practising")
    week = [f"w{i}" for i in range(20)]
    lines = C.frontier_lines(["f"], rows, {"f": [f"p{i}" for i in range(8)]}, week)
    ids = [x.split(" | ")[0] for x in lines]
    assert ids[:5] == ["f", "p0", "p1", "p2", "p3"]
    assert len(ids) == C.FRONTIER_MAX


def test_unknown_skill_has_no_level_and_not_started():
    assert C.frontier_lines(["new_skill"], {}, {}, []) == ["new_skill | new skill | Not started | -"]


def test_frontier_trimmed_from_the_end_to_the_token_cap():
    long = {f"s{i}": row(f"s{i}", "practising", name="a very long skill name " * 6) for i in range(10)}
    lines = C.frontier_lines([], long, {}, list(long))
    assert C.est(C.render_frontier(lines)) <= C.CAPS["S2_frontier"]
    assert lines and [x.split(" | ")[0] for x in lines] == [f"s{i}" for i in range(len(lines))]


def _build(frontier, **kw):
    inp = C.Inputs(card={"goal": "x"}, plan={"p": 1}, message="hi", frontier=frontier, **kw)
    return C.build(inp, target=100_000)


def test_build_puts_the_frontier_right_after_the_card():
    msgs, about = _build(["kruskal_mst | kruskal mst | In progress | 3"])
    keys = [p["section"] for p in msgs[0]["content"]]
    assert keys[keys.index("S2") + 1] == "S2_frontier"
    text = next(p["text"] for p in msgs[0]["content"] if p["section"] == "S2_frontier")
    assert "kruskal_mst | kruskal mst | In progress | 3" in text
    assert about["frontier_hash"] and about["sections"]["S2_frontier"] > 0


def test_no_frontier_no_section():
    msgs, about = _build([])
    assert "S2_frontier" not in [p["section"] for p in msgs[0]["content"]]
    assert about["frontier_hash"] is None


def test_frontier_is_never_cut():
    assert "S2_frontier" in C.NEVER_CUT
    msgs, about = C.build(C.Inputs(card={}, message="hi", frontier=["a | a | Shaky | 3"], summary="x " * 2000),
                          target=50, min_level=C.MAX_LEVEL)
    assert any(p["section"] == "S2_frontier" for p in msgs[0]["content"])


def test_same_frontier_same_bytes_and_hash():
    a = _build(["a | a | Shaky | 3"])
    b = _build(["a | a | Shaky | 3"])
    assert a == b
    assert _build(["a | a | Proven | 3"])[1]["frontier_hash"] != a[1]["frontier_hash"]


def test_frontier_of_reads_views_and_never_breaks(monkeypatch):
    from prototype.api import views

    class W:
        def latest(self, sid):
            return 1, {"week": {"blocks": [{"micro": "prim_mst"}, {"micro": "heaps"}]}}

    monkeypatch.setattr(views, "model", lambda w, sid: {"topics": list(ROWS.values())})
    monkeypatch.setattr(C, "requires_of", lambda: REQUIRES)
    ids = [x.split(" | ")[0] for x in C.frontier_of(W(), "S1", {"topic": "kruskal_mst"})]
    assert ids == ["kruskal_mst", "prim_mst", "sorting", "union_find", "greedy", "heaps"]
    # no page topic: plan step 1 is the focus
    assert C.frontier_of(W(), "S1", {})[0].startswith("prim_mst | ")
    monkeypatch.setattr(views, "model", lambda w, sid: 1 / 0)
    assert C.frontier_of(W(), "S1", {"topic": "kruskal_mst"}) == []

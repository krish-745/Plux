import json
from pathlib import Path
from bank.scripts.sop.check import structure

HERE = Path(__file__).parent

def test_prompts_and_checks():
    rows = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
    assert len(rows) == len({r["id"] for r in rows}) == 10
    assert sum(r["kind"] == "sop" for r in rows) == 6
    assert sum(r["kind"] == "paper_summary" for r in rows) == 4
    for row in rows:
        assert row["instruction"] and row["word_limit"] > 0 and row["skills"] == []
        expected = {"motivation", "preparation", "research fit", "goals"} if row["kind"] == "sop" else {"problem", "method", "result", "limitation"}
        assert set(row["required_parts"]) == expected and all(row["required_parts"].values())
        if row["kind"] == "sop":
            assert row["programme_type"]
        result = structure(" ".join(cues[0] for cues in row["required_parts"].values()), row)
        assert all(result["parts"].values()) and result["within_limit"]
        bad = structure("unrelated " * (row["word_limit"] + 1), row)
        assert not any(bad["parts"].values()) and not bad["within_limit"] and bad["word_count"] == row["word_limit"] + 1
        assert structure("word " * row["word_limit"], row)["within_limit"]

from collections import Counter
import json

from bank.common import OUT, band
from bank.families.gre_quant.select import AREAS, select


def test_gre_quant_selection():
    data = select(0)
    assert data == select(0)
    assert set(data) == {"items", "by_area"}
    items = data["items"]
    by_area = data["by_area"]
    assert len(items) == 100 and len(set(items)) == 100
    assert set(by_area) == set(AREAS)
    for area, ids in by_area.items():
        assert len(ids) == 25
    assert [i for area in AREAS for i in by_area[area]] == items

    # Load all source items to verify valid IDs and ~1/3 per band
    by_id = {}
    for fam in ("mental_maths", "sequences", "statistics", "probability", "gre_algebra", "gre_geometry"):
        for line in (OUT / f"{fam}.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                it = json.loads(line)
                by_id[it["id"]] = it
    for iid in items:
        assert iid in by_id
    bands = Counter(band(by_id[iid]["difficulty_raw"]) for iid in items)
    assert bands == {"easy": 33, "medium": 34, "hard": 33}

    # Check all 6 source families are represented
    fams_used = {by_id[iid]["family"] for iid in items}
    assert fams_used == {"mental_maths", "sequences", "statistics", "probability", "gre_algebra", "gre_geometry"}

    # Written file matches select(0) byte-for-byte
    written = (OUT / "gre_quant_set.json").read_bytes()
    expected = (json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    assert written == expected

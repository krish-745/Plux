"""Deterministic 100-item GRE quant set selector across four GRE quant areas."""
import json
from pathlib import Path
from random import Random

from bank.common import OUT, band

AREAS = {
    "arithmetic": ("mental_maths", "sequences"),
    "algebra": ("gre_algebra",),
    "geometry": ("gre_geometry",),
    "data_analysis": ("statistics", "probability"),
}

# Band quotas per area summing to (33 easy, 34 medium, 33 hard) and 25 per area.
AREA_QUOTAS = {
    "arithmetic": {"easy": 8, "medium": 9, "hard": 8},
    "algebra": {"easy": 8, "medium": 9, "hard": 8},
    "geometry": {"easy": 8, "medium": 8, "hard": 9},
    "data_analysis": {"easy": 9, "medium": 8, "hard": 8},
}


def _load_family(family: str) -> list[dict]:
    path = OUT / f"{family}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _pick_interleaved(rng: Random, pools: list[list[dict]], k: int) -> list[str]:
    """Deterministically shuffle each family pool and interleave picks up to k."""
    shuffled = []
    for pool in pools:
        p = sorted(pool, key=lambda x: x["id"])
        rng.shuffle(p)
        shuffled.append(p)
    picked = []
    idx = 0
    while len(picked) < k:
        progressed = False
        for p in shuffled:
            if idx < len(p) and len(picked) < k:
                picked.append(p[idx]["id"])
                progressed = True
        if not progressed:
            break
        idx += 1
    assert len(picked) == k, f"needed {k} items, got {len(picked)}"
    return picked


def selected_bands(seed: int = 0) -> dict[str, dict[str, list[str]]]:
    """Select the checked-format candidate IDs by area and source difficulty band."""
    rng = Random(seed)
    by_area = {}
    for area, families in AREAS.items():
        by_fam = {fam: _load_family(fam) for fam in families}
        by_area[area] = {}
        for b, need in AREA_QUOTAS[area].items():
            pools = [[it for it in by_fam[fam] if band(it["difficulty_raw"]) == b] for fam in families]
            by_area[area][b] = _pick_interleaved(rng, pools, need)
    return by_area


def select(seed: int = 0) -> dict:
    """Select 100 unique item IDs (25 per area, ~1/3 per difficulty band)."""
    by_area = {area: sorted(qid for ids in bands.values() for qid in ids)
               for area, bands in selected_bands(seed).items()}
    all_items = [qid for ids in by_area.values() for qid in ids]
    assert len(all_items) == 100 and len(set(all_items)) == 100
    return {"items": all_items, "by_area": by_area}


def write_selection(seed: int = 0) -> Path:
    data = select(seed)
    path = OUT / "gre_quant_set.json"
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
    return path


if __name__ == "__main__":
    write_selection()

"""Assemble 3 deterministic 65-question (100-mark) GATE CS mock forms."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random

from kg.release import judge

ROOT = Path(__file__).resolve().parent.parent.parent
SEED_CS = ROOT / "seed_data" / "kg" / "cs"
SEED_ROOT = ROOT / "seed_data" / "kg"
RATINGS_PATH = ROOT / "kg" / "cs" / "gate_ratings.jsonl"  # goal_gate_cs ratings with GATE sections (tracked; work/ is not)
BANK_OUT = ROOT / "bank" / "out"
HELD_ITEMS_PATH = ROOT / "kg" / "gates" / "held_generated_items.json"
MOCKS_OUT = Path(__file__).resolve().parent / "out"

TECH_SECTIONS = [
    "Engineering Mathematics",
    "Digital Logic",
    "Computer Organization and Architecture",
    "Programming and Data Structures",
    "Algorithms",
    "Theory of Computation",
    "Compiler Design",
    "Operating System",
    "Databases",
    "Computer Networks",
]

# Per-form (1-mark, 2-mark) quotas across the 10 technical sections (each form sums to 25 + 30 = 55).
# Quotas respect pool capacity per (section, marks) so 3 forms achieve zero overlap.
FORM_QUOTAS = [
    {
        "Engineering Mathematics": (4, 5),
        "Algorithms": (3, 6),
        "Digital Logic": (3, 3),
        "Computer Organization and Architecture": (3, 3),
        "Programming and Data Structures": (4, 2),
        "Computer Networks": (2, 4),
        "Databases": (2, 3),
        "Operating System": (2, 3),
        "Theory of Computation": (2, 1),
        "Compiler Design": (0, 0),
    },
    {
        "Engineering Mathematics": (4, 5),
        "Algorithms": (3, 5),
        "Digital Logic": (3, 3),
        "Computer Organization and Architecture": (3, 3),
        "Programming and Data Structures": (4, 2),
        "Computer Networks": (2, 4),
        "Databases": (2, 3),
        "Operating System": (2, 3),
        "Theory of Computation": (2, 2),
        "Compiler Design": (0, 0),
    },
    {
        "Engineering Mathematics": (4, 5),
        "Algorithms": (3, 6),
        "Digital Logic": (3, 3),
        "Computer Organization and Architecture": (2, 3),
        "Programming and Data Structures": (5, 1),
        "Computer Networks": (2, 4),
        "Databases": (2, 3),
        "Operating System": (2, 3),
        "Theory of Computation": (2, 2),
        "Compiler Design": (0, 0),
    },
]

# Per-form GA quotas across numerical/quantitative bank families: (1-mark, 2-mark) summing to (5, 5).
GA_QUOTAS = {
    "mental_maths": (1, 1),
    "sequences": (1, 1),
    "statistics": (1, 0),
    "gre_algebra": (1, 2),
    "gate_verbal": (1, 1),
}


def _negative(fmt: str, marks: int) -> float:
    return round(marks / 3, 4) if fmt == "mcq" else 0


def _load_technical_pool():
    qs = {q["id"]: q for q in json.loads((SEED_CS / "kg_questions.json").read_text(encoding="utf-8"))}
    ans = {a["question_id"]: a for a in json.loads((SEED_CS / "kg_answers.json").read_text(encoding="utf-8"))}
    edges = json.loads((SEED_CS / "kg_edges.json").read_text(encoding="utf-8"))
    needs = {e["dst"]: e["w"] for e in edges if e["type"] == "needs" and e["src"] == "goal_gate_cs" and e["w"] >= 0.4}
    tests = defaultdict(list)
    for e in edges:
        if e["type"] == "tests":
            tests[e["src"]].append((e["dst"], e["w"]))
    ratings = {r["id"]: r for r in (json.loads(l) for l in RATINGS_PATH.read_text(encoding="utf-8").splitlines() if l.strip())}

    buckets = defaultdict(list)  # (section, marks) -> list[dict]
    for qid in sorted(qs):
        q = qs[qid]
        if q.get("kind") == "stem" or q.get("format") not in ("mcq", "msq", "numeric"):
            continue
        if any(qid.startswith(f"g_{fam}_") for fam in GA_QUOTAS):  # GA items, drawn from bank/out instead
            continue
        a = ans.get(qid)
        if not a or a.get("answer") in (None, ""):
            continue
        qual = [s for s, _ in tests.get(qid, []) if s in needs]
        if not qual:
            continue
        best_sk = max(qual, key=lambda s: (needs[s], s))
        sec = ratings.get(best_sk, {}).get("section")
        if sec not in TECH_SECTIONS:
            continue
        marks = 2 if (q.get("difficulty") or 0) >= 6 else 1
        buckets[(sec, marks)].append({
            "id": qid,
            "format": q["format"],
            "marks": marks,
            "negative": _negative(q["format"], marks),
            "section": sec,
        })
    return buckets


def _load_ga_pool():
    buckets = defaultdict(list)  # (family, marks) -> list[dict]
    for fam in GA_QUOTAS:
        rows = [json.loads(l) for l in (BANK_OUT / f"{fam}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        for r in rows:
            marks = 2 if r["difficulty_raw"] >= 9 else 1
            buckets[(fam, marks)].append({
                "id": r["id"],
                "format": r["format"],
                "marks": marks,
                "negative": _negative(r["format"], marks),
            })
    return buckets


def _machine_checked_tiers() -> dict[str, str]:
    tiers = {}
    for graph in sorted(p.name for p in SEED_ROOT.iterdir() if p.is_dir()):
        for q, _fails, _code_key, _agreed, tier in judge(graph):
            tiers[q["id"]] = tier
    return tiers


def _machine_checked_pool(buckets, tiers: dict[str, str], held: set[str]):
    return {
        key: [
            {**item, "tier": tiers[item["id"]]}
            for item in items
            if tiers.get(item["id"]) == "machine-checked" and item["id"] not in held
        ]
        for key, items in buckets.items()
    }


def _interleave_by_format(rng: Random, items: list[dict]) -> list[dict]:
    """Shuffle within each format and interleave msq, numeric, mcq for format diversity."""
    by_fmt = defaultdict(list)
    for it in sorted(items, key=lambda x: x["id"]):
        by_fmt[it["format"]].append(it)
    for lst in by_fmt.values():
        rng.shuffle(lst)
    out = []
    order = ["msq", "numeric", "mcq"]
    while any(by_fmt[f] for f in order):
        for f in order:
            if by_fmt[f]:
                out.append(by_fmt[f].pop(0))
    return out


def build_forms(seed: int = 0) -> list[dict]:
    rng = Random(seed)
    tiers = _machine_checked_tiers()
    held = set(json.loads(HELD_ITEMS_PATH.read_text(encoding="utf-8")).get("ids", []))
    tech_buckets = _machine_checked_pool(_load_technical_pool(), tiers, held)
    ga_buckets = _machine_checked_pool(_load_ga_pool(), tiers, held)

    # Pre-order each bucket deterministically so forms pop disjoint items; shortages remain empty.
    tech_queues = {k: _interleave_by_format(rng, v) for k, v in tech_buckets.items()}
    ga_queues = {k: _interleave_by_format(rng, v) for k, v in ga_buckets.items()}
    tech_used = defaultdict(int)
    ga_used = defaultdict(int)

    def draw(queues, used, key, count):
        if count == 0:
            return []
        q = queues.get(key, [])
        start = used[key]
        picked = q[start : start + count]
        used[key] += len(picked)
        return picked

    forms = []
    for idx, quota in enumerate(FORM_QUOTAS, 1):
        ga_items = []
        short_slots = []
        ga_short = defaultdict(int)
        for fam, (m1, m2) in GA_QUOTAS.items():
            for marks, requested in ((1, m1), (2, m2)):
                picked = draw(ga_queues, ga_used, (fam, marks), requested)
                ga_items.extend(picked)
                ga_short[marks] += requested - len(picked)
        ga_items.sort(key=lambda x: (x["marks"], x["id"]))
        short_slots.extend(
            {"section": "General Aptitude", "marks": marks, "count": count}
            for marks, count in sorted(ga_short.items())
            if count
        )

        tech_items = []
        sec_counts = {}
        for sec in TECH_SECTIONS:
            m1, m2 = quota[sec]
            sec_picked = []
            for marks, requested in ((1, m1), (2, m2)):
                picked = draw(tech_queues, tech_used, (sec, marks), requested)
                sec_picked.extend(picked)
                if requested > len(picked):
                    short_slots.append({"section": sec, "marks": marks, "count": requested - len(picked)})
            sec_counts[sec] = len(sec_picked)
            tech_items.extend(sec_picked)

        total_marks = sum(it["marks"] for it in ga_items + tech_items)

        gaps = [
            "Compiler Design: 0 objective (mcq/msq/numeric) questions in seed_data/kg/cs (only 7 short-answer items exist); 0 slots allocated.",
        ]
        if sec_counts["Theory of Computation"] < 3:
            gaps.append(f"Theory of Computation: only {sec_counts['Theory of Computation']} items available.")

        forms.append({
            "name": f"GATE CS Mock Form {idx}",
            "label": "reported format",
            "sections": [
                {"name": "General Aptitude", "items": ga_items},
                {"name": "Technical", "items": tech_items},
            ],
            "total_marks": total_marks,
            "section_counts": sec_counts,
            "format_counts": dict(Counter(it["format"] for it in ga_items + tech_items)),
            "gaps": gaps,
            "short_slots": short_slots,
            "duration_minutes": None,
            "duration_note": "set by the product lead (T193 blueprint)",
        })
    return forms


def write_forms(seed: int = 0) -> list[Path]:
    MOCKS_OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    for idx, form in enumerate(build_forms(seed), 1):
        p = MOCKS_OUT / f"gate_form_{idx}.json"
        p.write_bytes((json.dumps(form, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        paths.append(p)
    return paths


if __name__ == "__main__":
    write_forms()

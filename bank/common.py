"""Shared checks and writer for generated item families (bank/SPEC.md)."""
import json
import re
from fractions import Fraction
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "bank" / "out"
PARTS = ("concepts", "length", "insight", "calculation")
REQUIRED = ("id", "family", "format", "question_text", "answer", "solution", "tests", "difficulty_parts", "difficulty_raw",
            "checked_by")


# Each family's questions load into one graph (D016: founder and design stand alone; Quant lives in cs, on common).
FAMILY_GRAPH = {"numbers_cases": "founder", "founder_mcq": "founder", "design_mcq": "design", "design_cases": "design",
                "me_numeric": "me", "econ_numeric": "econ",
                "core_mex14": "me", "core_mex18": "me", "core_mex20": "me", "core_mex24": "me", "core_mex33": "me",
                "me_numeric2": "me", "econ_numeric2": "econ", "founder_numeric": "founder",
                "founder_numeric2": "founder", "design_numeric": "design", "csat_numeric": "upsc",
                "upsc_gs_mcq": "upsc", "csat_verbal": "upsc"}  # any other family is cs


def graph_of(family: str) -> str:
    return FAMILY_GRAPH.get(family, "cs")


@cache
def leaf_skills(graph: str = "cs") -> frozenset:
    ids = set()
    for g in ((graph, "common") if graph in ("cs", "me", "econ") else (graph,)):  # these three sit on common
        path = ROOT / "seed_data" / "kg" / g / "kg_skills.json"
        if path.exists():  # a graph not seeded yet (upsc before its first export) has no leaves
            ids |= {s["id"] for s in json.loads(path.read_text(encoding="utf-8"))}
    return frozenset(ids)


def is_noncs_quick_family(family: str) -> bool:
    return bool(re.fullmatch(r"quick_(?:noncs|rest|fd)_c[0-9]{2}", family or ""))


def is_quick_family(family: str) -> bool:
    return (family or "").startswith("quick_")


def item_graph(item: dict) -> str:
    """Quick checks for shared leaves belong to common, including older CS families."""
    family = item.get("family")
    if not is_quick_family(family):
        return graph_of(family)
    skills = {test.get("skill") for test in item.get("tests") or []}
    if skills and skills <= leaf_skills("common"):
        return "common"
    if not is_noncs_quick_family(family):
        return graph_of(family)
    if skills and skills <= leaf_skills("cs"):
        return "cs"
    owners = [graph for graph in ("me", "econ", "founder", "design", "upsc") if skills <= leaf_skills(graph)]
    if skills and len(owners) == 1:
        return owners[0]
    raise ValueError("tests must target leaf skills in a single graph")


@cache
def prerequisites(graph: str) -> frozenset:
    graphs = (graph, "common") if graph in ("cs", "me", "econ") else (graph,)
    return frozenset((e["src"], e["dst"]) for g in graphs
                     for e in json.loads((ROOT / "seed_data" / "kg" / g / "kg_edges.json").read_text(encoding="utf-8"))
                     if e["type"] == "requires")


def band(raw: int) -> str:
    return "easy" if raw <= 7 else "medium" if raw <= 11 else "hard"


def check_item(it: dict) -> list[str]:
    """Problems with one item; empty when it follows bank/SPEC.md."""
    e = [f"missing {k}" for k in REQUIRED if it.get(k) in (None, "", [], {})]
    if not str(it.get("id", "")).startswith(f"g_{it.get('family')}_"):
        e.append("id must be g_<family>_<n>")
    if it.get("format") == "mcq":
        opts = it.get("options") or []
        if len(opts) != 4 or len(set(opts)) != 4:
            e.append("mcq needs 4 distinct options")
        if it.get("answer") not in ("A", "B", "C", "D"):
            e.append("mcq answer must be A to D")
        else:
            key = "ABCD".index(it["answer"])
            reasons = it.get("distractor_reasons") or []
            if len(reasons) != 4 or any(bool(r) == (i == key) for i, r in enumerate(reasons)):
                e.append("distractor_reasons: a reason for each wrong option, empty for the key")
    elif it.get("format") == "numeric":
        try:
            v = float(Fraction(str(it["answer"])))
        except (ValueError, KeyError, ZeroDivisionError):
            e.append("numeric answer must be an exact number string")
        else:
            if abs(v - float(it.get("answer_value", "nan"))) > 1e-9 * max(1.0, abs(v)):
                e.append("answer_value must equal answer")
        if "tolerance" not in it and "log_tolerance" not in it:
            e.append("numeric needs tolerance or log_tolerance")
    else:
        e.append("format must be mcq or numeric")
    tests = it.get("tests") or []
    if not 1 <= len(tests) <= 4 or sum(t.get("w", 0) for t in tests) > 1 + 1e-9:
        e.append("tests: 1 to 4 skills, weights summing to at most 1")
    try:
        graph = item_graph(it)
    except ValueError as exc:
        return [*e, str(exc)]
    e += [f"unknown skill {t.get('skill')}" for t in tests if t.get("skill") not in leaf_skills(graph)]
    if "signals" in it:
        signals = it["signals"]
        if it.get("format") != "mcq" or not isinstance(signals, list) or len(signals) != 4:
            e.append("signals: MCQ only, four entries in option order")
        else:
            edges = prerequisites(graph)
            for i, signal in enumerate(signals):
                if signal is not None and (not isinstance(signal, str) or
                    it.get("answer") == "ABCD"[i] or not any((t.get("skill"), signal) in edges for t in tests)):
                    e.append(f"signals: option {'ABCD'[i]} must name a direct prerequisite of a tested skill")
    if "hint" in it:
        h = it["hint"] if isinstance(it["hint"], dict) else {}
        for rung, most in (("nudge", 35), ("step", 80)):
            text = h.get(rung)
            if not isinstance(text, str) or not text.strip() or len(text.split()) > most:
                e.append(f"hint: {rung} must be 1 to {most} words")
    parts = it.get("difficulty_parts") or {}
    if set(parts) != set(PARTS) or any(not 1 <= parts[k] <= 4 for k in parts) or sum(parts.values()) != it.get("difficulty_raw"):
        e.append("difficulty_parts: the four criteria, each 1 to 4, summing to difficulty_raw")
    return e


def check_spread(items: list[dict], need: int = 2) -> list[str]:
    """Every skill the family tests has `need` items in each band."""
    count = {}
    for it in items:
        for t in it["tests"]:
            count.setdefault(t["skill"], {"easy": 0, "medium": 0, "hard": 0})[band(it["difficulty_raw"])] += 1
    return [f"{s}: {b} has {n} < {need}" for s, c in sorted(count.items()) for b, n in c.items() if n < need]


def write_items(family: str, items: list[dict]) -> Path:
    """Check every item, refuse duplicates, write bank/out/<family>.jsonl deterministically."""
    errs = [f"{it.get('id')}: {m}" for it in items for m in check_item(it)]
    if len({it["id"] for it in items}) != len(items):
        errs.append("duplicate ids")
    if len({it["question_text"] for it in items}) != len(items):
        errs.append("duplicate question_text")
    if errs:
        raise ValueError(f"{family}: {len(errs)} problems, first: {errs[:5]}")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{family}.jsonl"
    lines = (json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n" for it in sorted(items, key=lambda i: i["id"]))
    path.write_bytes("".join(lines).encode("utf-8"))
    return path

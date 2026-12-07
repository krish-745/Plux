"""A bank release (PRD v2 04f §5): `build.py --release` writes kg/releases/bank_vN.json from seed_data/kg.

The manifest holds separate fingerprints for the bank files and graph-only seed files and node summaries, item counts
per graph, source, format and trust tier, the gate report (counts passing and failing each gate that has run; gates not
built yet say so), the quality sample's state, the 27 Nov go/no-go share per deep goal, and each item's difficulty band.
Same inputs give the same manifest, byte for byte. A release is not written again when both fingerprints match the
latest one.

Tiers (04f §5 trust ladder), as far as the gates built so far can grant them:
- machine-checked: G1 passes and the key was computed by code (a generated family's own check: G4), or two blind solves
  agreed (G3, the keys provenance files kg/<graph>/keys.json).
- proposed: everything else, including hand-anchored generated items until a person sample (G8) passes.
- person-checked and calibrated: none yet (G8 has not run; no student answers).
"""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SEED = ROOT / "seed_data" / "kg"
OUT = HERE / "releases"
# hints are part of a version, so a replay uses the hints a student saw (T048)
BANK_FILES = ("kg_questions", "kg_answers", "kg_answer_grading", "kg_hints", "kg_question_sources")
GRAPH_FILES = (
    "documents", "kg_courses", "kg_edges", "kg_goals", "kg_nodes", "kg_note_parts", "kg_notes",
    "kg_programme_slots", "kg_resources", "kg_skills", "kg_topics",
)
SUMMARY_FILE = HERE / "node_summaries" / "summaries.jsonl"
OBJECTIVE = ("mcq", "msq", "numeric")
NOT_BUILT = ["G2", "G5", "G6", "G7", "G8", "G9"]
G3_PINS = HERE / "gates" / "g3_legacy_pins.json"
COMPLETENESS_QUARANTINE = HERE / "gates" / "served_completeness_quarantine.json"
FAMILY_GATE_RECEIPTS = HERE / "gates" / "family_gate_receipts.json"
STUDIO_ASSESSMENTS = (
    "bank/mocks/blueprints/goal_designer.json",
    "bank/mocks/build.py",
    "bank/scripts/design_ranges/check.py",
    "bank/scripts/design_ranges/schema.json",
    "bank/scripts/design_ranges/tasks.json",
    "bank/scripts/flows/first_version/harness.py",
    "bank/scripts/flows/first_version/schema.json",
    "bank/scripts/flows/first_version_briefs.json",
    "bank/scripts/framing_cases/check.py",
    "bank/scripts/framing_cases/cases_*.json",
)

sys.path.insert(0, str(HERE / "gates"))
from g1_shape import check as g1, context_review_matches  # noqa: E402
from keygates import g4_receipts, prompt_fingerprint, receipt_matches  # noqa: E402


def read(graph, name, seed=SEED):
    p = seed / graph / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def bank_sha(graphs, seed=SEED):
    h = hashlib.sha256()
    for g in sorted(graphs):
        for name in BANK_FILES:
            p = seed / g / f"{name}.json"
            if p.exists():
                h.update(f"{g}/{name}\n".encode())
                h.update(p.read_bytes().replace(b"\r\n", b"\n"))
        for name in ("keys", "keys_disputed"):  # G3 results move items between tiers, so they are part of a version
            k = HERE / g / f"{name}.json"
            if k.exists():
                h.update(f"{g}/{name}\n".encode())
                h.update(k.read_bytes().replace(b"\r\n", b"\n"))
    # Changes to structural checks or the rules that grant trust also change the release.
    for policy in ("gates/g1_shape.py", "gates/pyq_context_review.json",
                   "gates/pyq_source_metadata.json", "gates/pyq_key_normalizations.json", "gates/keygates.py",
                   "gates/g3_legacy_pins.json", "gates/g3_serving_quarantine.json",
                   "gates/served_completeness_quarantine.json", "gates/g4_receipts.json",
                   "gates/held_generated_items.json", "gates/family_gate_receipts.json", "release.py"):
        h.update(f"{policy}\n".encode())
        h.update((HERE / policy).read_bytes().replace(b"\r\n", b"\n"))
    for policy in ("prototype/api/grading.py", "bank/mocks/supply.py", "bank/mocks/build.py"):
        h.update(f"{policy}\n".encode())
        h.update((ROOT / policy).read_bytes().replace(b"\r\n", b"\n"))
    for pattern in STUDIO_ASSESSMENTS:
        for path in sorted(ROOT.glob(pattern)):
            h.update(f"{path.relative_to(ROOT).as_posix()}\n".encode())  # "/" on every OS, or a Windows cut fails on Mac/Linux
            h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def graph_sha(graphs, seed=SEED, summary_file=SUMMARY_FILE):
    """Fingerprint graph-only seed tables and the separately loaded node summaries."""
    h = hashlib.sha256()
    for g in sorted(graphs):
        for name in GRAPH_FILES:
            p = seed / g / f"{name}.json"
            if p.exists():
                h.update(f"{g}/{name}\n".encode())
                h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    if summary_file and summary_file.exists():
        h.update(b"kg/node_summaries/summaries.jsonl\n")
        h.update(summary_file.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def g3_receipts(graph):
    p = HERE / graph / "keys.json"
    records = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if not isinstance(records, dict):
        raise ValueError(f"expected a question-to-receipt mapping in {p.name} for {graph}")
    return records


def g3_serving_quarantine():
    path = HERE / "gates" / "g3_serving_quarantine.json"
    return set(json.loads(path.read_text(encoding="utf-8"))["ids"])


def completeness_quarantine():
    groups = json.loads(COMPLETENESS_QUARANTINE.read_text(encoding="utf-8"))["groups"]
    return {item for group in groups for item in group["ids"]}


def serving_quarantine():
    return g3_serving_quarantine() | completeness_quarantine()


def judge(g, seed=SEED):
    """Every question of a graph with its gate results and trust tier, for the manifest and for load_pg.stamp."""
    qs, by_q = read(g, "kg_questions", seed), {a["question_id"]: a for a in read(g, "kg_answers", seed)}
    grading = {r["question_id"]: r for r in read(g, "kg_answer_grading", seed)}
    stems = {q["id"]: q for q in qs}
    receipts = g3_receipts(g)
    generated_receipts = g4_receipts()
    quarantined = serving_quarantine()
    historical_pins = json.loads(G3_PINS.read_text(encoding="utf-8"))["by_graph"].get(g, {})
    for q in sorted(qs, key=lambda x: x["id"]):
        if q["kind"] != "question":
            continue
        answer = by_q.get(q["id"]) or {}
        stem = stems.get(q.get("stem_id"))
        fails = g1(q, answer, stem)
        has_marker = q["source"] == "generated" and grading.get(q["id"], {}).get("checked_by") not in (None, "anchor")
        code_key = has_marker and generated_receipts.get(q["id"]) == prompt_fingerprint(q, answer, stem)
        receipt = receipts.get(q["id"])
        agreed = receipt_matches(q, answer, stem, receipt, historical_pins.get(q["id"]))
        eligible = q["id"] not in quarantined and not fails and q["format"] in OBJECTIVE
        tier = "machine-checked" if eligible and (code_key or agreed) else "proposed"
        yield q, fails, code_key, agreed, tier


def manifest(version):
    graphs = sorted(p.name for p in SEED.iterdir() if p.is_dir())
    counts, gates, bands = {}, defaultdict(Counter), {}
    machine = set()
    goals = []
    common_tests = {}
    g3_evidence = Counter(
        legacy_receipts_matching_historical_bank=0, prompt_bound_receipts=0, rejected_or_unmatched_receipts=0,
    )
    quarantined = g3_serving_quarantine()
    prompt_bound = set()
    context_reviewed = set()
    for g in graphs:
        receipts = g3_receipts(g)
        validated = 0
        dp = HERE / g / "keys_disputed.json"  # both blind solves agree against the stored key: a person decides
        disputed = set(json.loads(dp.read_text(encoding="utf-8"))) if dp.exists() else set()
        c = Counter()
        for q, fails, code_key, agreed, tier in judge(g):
            gates["G1"]["pass" if not fails else "fail"] += 1
            if q["source"] == "generated":
                gates["G4"]["pass" if code_key else "no matching code receipt"] += 1
            if agreed:
                gates["G3"]["pass"] += 1
                validated += 1
                evidence = ("prompt_bound_receipts" if "prompt_sha256" in receipts[q["id"]]
                            else "legacy_receipts_matching_historical_bank")
                g3_evidence[evidence] += 1
                if evidence == "prompt_bound_receipts":
                    prompt_bound.add(q["id"])
            elif q["id"] in disputed:
                gates["G3"]["fail (both solvers against the key)"] += 1
            if q["id"] in receipts and not agreed and tier == "proposed":
                quarantined.add(q["id"])
            if tier == "machine-checked":
                machine.add(q["id"])
            c[(q["source"], q["format"] or "none", tier)] += 1
            if q.get("difficulty") is not None:
                bands[q["id"]] = q["difficulty"]
        g3_evidence["rejected_or_unmatched_receipts"] += len(receipts) - validated
        questions = {q["id"]: q for q in read(g, "kg_questions")}
        for q in questions.values():
            parent_text = questions.get(q["stem_id"], {}).get("question_text") or ""
            if context_review_matches(q, q["question_text"], parent_text):
                context_reviewed.add(q["id"])
        counts[g] = [{"source": s, "format": f, "tier": t, "items": n} for (s, f, t), n in sorted(c.items())]
        edges = read(g, "kg_edges")
        tests = defaultdict(set)
        for e in edges:
            if e["type"] == "tests" and e["src"] in machine:
                tests[e["dst"]].add(e["src"])
        if g == "common":
            common_tests = tests
        elif g in ("cs", "me", "econ"):
            for skill, ids in common_tests.items():
                tests[skill].update(ids)
        for goal in sorted(r["id"] for r in read(g, "kg_goals")):
            units = sorted({e["dst"] for e in edges if e["type"] == "needs" and e["src"] == goal})
            ready = sum(len(tests[u]) >= 3 for u in units)
            goals.append({"goal": goal, "units": len(units), "units_with_3_machine_checked": ready,
                          "share": round(ready / len(units), 4) if units else 0.0})
    queue = generation_queue(graphs, machine)
    return {
        "version": f"bank v{version}",
        "bank_sha": bank_sha(graphs),
        "graph_sha": graph_sha(graphs),
        "tiers": dict(sorted(sum((Counter({r["tier"]: r["items"]}) for g in counts.values() for r in g), Counter()).items())),
        "counts": counts,
        "gates": {k: dict(sorted(v.items())) for k, v in sorted(gates.items())} | {k: "not built" for k in NOT_BUILT},
        "g3_receipts": {**g3_evidence, "quarantined_item_ids": sorted(quarantined),
                        "prompt_bound_item_ids": sorted(prompt_bound)},
        "served_completeness_quarantined_item_ids": sorted(completeness_quarantine()),
        "family_gate_receipts": json.loads(FAMILY_GATE_RECEIPTS.read_text(encoding="utf-8")),
        "context_reviewed_item_ids": sorted(context_reviewed),
        "quality_sample": {"sheet": "kg/audit/sheet.csv", "report": "kg/audit/REPORT.md",
                           "note": "the 04f §4 quality table comes from a person's verdicts on this sample (R-047, KG-19)"},
        "go_no_go": {"rule": "share of deep-goal units with 3 or more machine-checked items; 60% or more switches (04e §1)",
                     "goals": goals},
        "generation_queue": queue,
        "bands": dict(sorted(bands.items())),
    }


def generation_queue(graphs, machine, top=100):
    """04f §3: per programme, priority = need x (1 + direct dependents) over skills with fewer than 3 machine-checked
    items. need is the largest `needs` weight from the graph's goals; for a graph without goals (ME, Econ) it is
    1 + the skill's dependents (requires is same- or earlier-semester by construction, so dependents come later)."""
    edges = [e for g in graphs for e in read(g, "kg_edges")]
    dependents, checked = Counter(), Counter()
    for e in edges:
        if e["type"] == "requires":
            dependents[e["dst"]] += 1
        elif e["type"] == "tests" and e["src"] in machine:
            checked[e["dst"]] += 1
    out = {}
    for g in graphs:
        if g == "common":  # its skills are queued by the programmes that use them
            continue
        goals = {r["id"] for r in read(g, "kg_goals")}
        if goals:
            need = {}
            for e in read(g, "kg_edges"):
                if e["type"] == "needs" and e["src"] in goals:
                    need[e["dst"]] = max(need.get(e["dst"], 0), e["w"] or 0)
        else:
            need = {s["id"]: 1 + dependents[s["id"]] for s in read(g, "kg_skills")}
        rows = sorted(({"skill": s, "priority": round(n * (1 + dependents[s]), 4), "need": n,
                        "dependents": dependents[s], "machine_checked": checked[s]}
                       for s, n in need.items() if checked[s] < 3 and n > 0), key=lambda r: (-r["priority"], r["skill"]))
        out[g] = {"skills_below_3": len(rows), "top": rows[:top]}
    return out


def latest():
    vs = sorted((int(p.stem.split("_v")[1]), p) for p in OUT.glob("bank_v*.json"))
    return vs[-1] if vs else (0, None)


def write(version=None):
    n, last = latest()
    version = n + 1 if version is None else version
    if version <= n:
        raise ValueError(f"new bank version must be greater than v{n}")
    m = manifest(version)
    previous = json.loads(last.read_text(encoding="utf-8")) if last else None
    if previous and previous.get("bank_sha") == m["bank_sha"] and previous.get("graph_sha") == m["graph_sha"]:
        print(f"bank unchanged since {last.name}: no new release")
        readiness(m)
        return 0
    OUT.mkdir(exist_ok=True)
    p = OUT / f"bank_v{version}.json"
    p.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{p.relative_to(ROOT)}: {m['tiers']}, gates {json.dumps({k: v for k, v in m['gates'].items() if isinstance(v, dict)})}")
    readiness(m)
    return 0


def readiness(m):
    """R-027: per goal, how many of its units have 3 or more machine-checked questions."""
    for gl in m["go_no_go"]["goals"]:
        print(f"  {gl['goal']}: {gl['units_with_3_machine_checked']}/{gl['units']} units ready ({gl['share']:.0%})")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, help="new bank version, skipping numbers in use on other branches")
    sys.exit(write(parser.parse_args().version))

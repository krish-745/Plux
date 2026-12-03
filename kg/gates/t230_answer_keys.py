"""Validate a T230 candidate overlay and prepare an offline bank staging tree.

Run from the release owner's checkout:
python -m kg.gates.t230_answer_keys --seed seed_data/kg --out /path/to/new/staging
"""
import argparse
import ast
import json
import operator
import re
import shutil
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from kg import release
from keygates import prompt_fingerprint, same

PAST_SOURCES = {"assignment", "pyq", "tutorial"}
SOURCE_REASONS = ("source_solution", "model_agreement", "existing_answer", "model_single_pass")
ARITHMETIC = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
}
OPTION_MARKER = re.compile(r"(?m)(?:^\s*(?:[-*]\s+)?)?\s*\b([A-E])\)\s+")
OUTPUT = Path("kg/gates")
QUARANTINE = "served_completeness_quarantine.json"
OVERLAY = "t230_answer_key_candidates.jsonl"
REVIEW = "t230_t208_review.jsonl"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{number}: {error.msg}") from None
    return rows


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
                    encoding="utf-8")


def question_digest(question, answer, stem):
    return prompt_fingerprint(question, {"options": answer.get("options")}, stem)


def index(rows, key):
    return {row[key]: row for row in rows}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def answer_present(value):
    return ((isinstance(value, (str, int, float)) and not isinstance(value, bool) and bool(str(value).strip()))
            or (isinstance(value, list) and bool(value) and all(map(nonempty, value))))


def key_matches(fmt, left, right):
    if fmt in release.OBJECTIVE:
        return same(fmt, left, right)
    return ((nonempty(left) and nonempty(right))
            and " ".join(left.split()).casefold() == " ".join(right.split()).casefold())


def review_row(graph, q, reason):
    return {"graph": graph, "item_id": q["id"], "source": q["source"], "reason": reason,
            "review_queue": "T208", "review_state": "pending"}


def merged_rows(q, old_answer, old_hints, candidate):
    answer = {"question_id": q["id"], "options": None, **old_answer}
    if q["format"] == "mcq" and not answer.get("options"):
        text = q["question_text"]
        markers = list(OPTION_MARKER.finditer(text))
        if [m.group(1) for m in markers] == list("ABCD"):
            ends = [m.start() for m in markers[1:]] + [len(text)]
            choices = [text[m.end():end].strip().rstrip("-").strip() for m, end in zip(markers, ends)]
            if all(choices) and all("\n" not in choice for choice in choices):
                answer["options"] = choices
    if not answer_present(answer.get("answer")):
        answer["answer"] = candidate.get("answer")
    if not nonempty(answer.get("solution")):
        answer["solution"] = candidate.get("solution")
    hints = {"question_id": q["id"], **old_hints}
    for rung in ("nudge", "step"):
        if not nonempty(hints.get(rung)):
            hints[rung] = candidate.get(rung)
    return answer, hints


def rejection(bank, q, old_answer, old_hints, stem, candidate, draft=None):
    if "needs_figure" in bank.g1(q, old_answer, stem):
        return "needs_figure"
    if candidate is None:
        if draft is not None:
            return {
                "needs_figure": "needs_figure", "unanswerable": "unparseable_answer",
                "open_ended": "needs_human_judgment", "keyed": "blind_confirmation_pending",
                "stale_input": "stale_prompt",
                "needs_data": "needs_data", "low_confidence": "low_confidence",
                "conflicting_output": "conflicting_swarm_output",
            }.get(draft["status"], "unparseable_answer")
        return "no_verified_solution"
    if candidate.get("prompt_sha256") != question_digest(q, old_answer, stem):
        return "stale_prompt"
    proposed_key = candidate.get("answer")
    fmt = q["format"]
    old_key = old_answer.get("answer")
    if answer_present(old_key) and not key_matches(fmt, proposed_key, old_key):
        return "existing_key_conflict"
    receipt = candidate.get("receipt")
    if not isinstance(receipt, dict):
        return "unparseable_receipt"
    if receipt.get("kind") == "source_solution":
        page = receipt.get("page")
        if not nonempty(receipt.get("path")) or type(page) is not int or page < 1:
            return "unparseable_receipt"
    elif receipt.get("kind") == "model_agreement":
        models = receipt.get("models")
        runs = receipt.get("runs", models)
        answers = receipt.get("answers")
        if (not isinstance(models, list) or len(models) != 2 or not all(map(nonempty, models))
                or not isinstance(runs, list) or len(runs) != 2 or not all(map(nonempty, runs))
                or len({run.strip().casefold() for run in runs}) != 2
                or not isinstance(answers, list) or len(answers) != 2):
            return "unparseable_receipt"
        if not all(key_matches(fmt, key, key) for key in [proposed_key, *answers]):
            return "unparseable_answer"
        if not key_matches(fmt, *answers) or not all(key_matches(fmt, proposed_key, key) for key in answers):
            return "solver_disagreement"
    elif receipt.get("kind") == "existing_answer":
        if not nonempty(receipt.get("model")) or not nonempty(receipt.get("run")):
            return "unparseable_receipt"
        if not key_matches(fmt, old_key, proposed_key):
            return "existing_key_conflict"
    elif receipt.get("kind") == "model_single_pass":
        if not nonempty(receipt.get("model")) or not nonempty(receipt.get("run")):
            return "unparseable_receipt"
        if (receipt.get("status") != "open_ended"
                and (receipt.get("status") != "keyed" or receipt.get("confidence") not in {"medium", "high"})):
            return "low_confidence"
    else:
        return "unparseable_receipt"
    answer, hints = merged_rows(q, old_answer, old_hints, candidate)
    if not (answer_present(answer["answer"]) and all(map(nonempty, [answer["solution"], hints["nudge"], hints["step"]]))):
        return "incomplete_candidate"
    if bank.g1(q, answer, stem):
        return "g1_shape"
    return None


def held_scope(quarantine):
    held = {}
    for group in quarantine["groups"]:
        for item in group["ids"]:
            if item in held:
                raise ValueError(f"duplicate quarantine ID {item}")
            held[item] = (group["graph"], group["source"])
    return held


def load_graph(bank, seed, graph):
    return [
        index(bank.read(graph, table, seed), key)
        for table, key in (("kg_questions", "id"), ("kg_answers", "question_id"), ("kg_hints", "question_id"))
    ]


def load_swarm(pattern, *, strict=False):
    rows = {}
    for path in sorted(pattern):
        for row in read_jsonl(path):
            item = row["id"]
            if item in rows:
                prior, _ = rows[item]
                if strict:
                    raise ValueError(f"multiple input rows for {item}")
                if prior != row:
                    rows[item] = {"status": "conflicting_output"}, path.stem
                continue
            rows[item] = row, path.stem
    return rows


def model_key(draft, fmt):
    value = draft.get("answer")
    if fmt == "mcq" and nonempty(value):
        letter = re.match(r"^\s*([A-D])(?:[).:]\s+|\s*$)", value, re.I)
        return letter.group(1).upper() if letter else None
    if fmt == "msq" and nonempty(value):
        return re.sub(r"\s+and\s+", ",", value, flags=re.I).upper()
    if fmt == "numeric":
        if key_matches(fmt, value, value):
            return value
        unit = draft.get("unit")
        if nonempty(value) and nonempty(unit) and value.strip().endswith(unit.strip()):
            scalar = value.strip()[:-len(unit.strip())].strip()
            if same(fmt, scalar, draft.get("numeric")):
                return scalar
        return None
    return value


def arithmetic_value(expression):
    """Recompute a bounded, literal arithmetic expression without executing model text."""
    def calculate(node):
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            return Fraction(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = calculate(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
            return ARITHMETIC[type(node.op)](calculate(node.left), calculate(node.right))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            base, exponent = calculate(node.left), calculate(node.right)
            if exponent.denominator == 1 and abs(exponent) <= 12 and abs(base) <= 10**12:
                return base ** int(exponent)
        raise ValueError("unsupported arithmetic")

    if not nonempty(expression) or len(expression) > 120:
        return None
    try:
        normalized = expression.strip().replace("×", "*").replace("÷", "/").replace("−", "-").replace("^", "**")
        node = ast.parse(normalized, mode="eval").body
        return calculate(node) if isinstance(node, ast.BinOp) else None
    except (SyntaxError, ValueError, ArithmeticError):
        return None


def numeric_check(candidate):
    receipt = candidate["receipt"]
    formula = receipt.get("formula")
    if not formula:
        return "luna single pass", None
    computed = arithmetic_value(formula)
    if computed is None:
        return "luna single pass", None
    if not same("numeric", candidate["answer"], str(computed)):
        return None, "arithmetic_disagreement"
    return "independent second computation", None


def equality_formula(solution, key):
    """Find an explicit substituted equality that reproduces the numeric key."""
    if not nonempty(solution):
        return None
    for expression, result in re.findall(
        r"(?m)(?:^|[=$`:])\s*([\d.eE+*/()×÷−^\- ]{3,120})\s*=\s*"
        r"([+\-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+\-]?\d+)?)(?![\d.eE])",
        solution,
    ):
        computed = arithmetic_value(expression)
        if computed is not None and same("numeric", result, key) and same("numeric", str(computed), key):
            return expression.strip()
    return None


def legacy_receipts(bank, seed, inventory):
    """Bind metadata to existing complete keys without manufacturing solver provenance."""
    by_graph = defaultdict(list)
    for row in inventory:
        by_graph[row["graph"]].append(row)
    receipts = []
    for graph, rows in sorted(by_graph.items()):
        questions, answers, hints = load_graph(bank, seed, graph)
        for row in rows:
            item = row["id"]
            q, answer, hint = questions[item], answers[item], hints[item]
            key = answer.get("answer")
            stem = questions.get(q.get("stem_id"))
            fingerprint = prompt_fingerprint(q, answer, stem)
            if (fingerprint != row["key_sha256"] or not answer_present(key)
                    or not all(map(nonempty, [hint.get("nudge"), hint.get("step"), answer.get("solution")]))):
                raise ValueError(f"receipt-only inventory is stale or incomplete for {item}")
            formula = equality_formula(answer["solution"], key) if q["format"] == "numeric" else None
            if formula:
                evidence = {
                    "kind": "independent_second_computation", "formula": formula,
                    "computed": str(arithmetic_value(formula)), "checked_by": "independent second computation",
                }
            else:
                evidence = {
                    "kind": "legacy_key_carry_forward", "checked_by": "luna single pass",
                    "verification": "unverified_existing_key",
                }
            receipts.append({
                "graph": graph, "item_id": item, "source": q["source"],
                "key_sha256": fingerprint, "receipt": evidence,
            })
    return receipts


def stage_legacy_grading(bank, seed, receipts, out):
    """Stage checked_by labels while preserving pre-existing proof eligibility."""
    grouped = defaultdict(list)
    for row in receipts:
        grouped[row["graph"]].append(row)
    g4 = bank.g4_receipts()
    skipped = []
    out.mkdir(parents=True, exist_ok=False)
    for graph, rows in sorted(grouped.items()):
        grading = index(bank.read(graph, "kg_answer_grading", seed), "question_id")
        questions, _, _ = load_graph(bank, seed, graph)
        for row in rows:
            item = row["item_id"]
            if questions[item]["source"] == "generated" and g4.get(item) == row["key_sha256"]:
                skipped.append(item)
                continue
            grading[item] = {
                "question_id": item, "tolerance": None, "log_tolerance": None,
                "distractor_reasons": None, "source": None, "signals": None,
                **grading.get(item, {}), "checked_by": row["receipt"]["checked_by"],
            }
        folder = out / "seed_data/kg" / graph
        folder.mkdir(parents=True)
        write_json(folder / "kg_answer_grading.json", list(grading.values()))
    return skipped


def from_swarm(graph, q, old_answer, stem, item_input, draft_record, blind_record, *, single_pass=False):
    if draft_record is None:
        return None, None
    draft, draft_shard = draft_record
    if item_input is None or any([
        item_input.get("graph") != graph,
        item_input.get("source") != q["source"],
        item_input.get("format") != q["format"],
        item_input.get("question_text") != q["question_text"],
        (item_input.get("stem_text") or "") != ((stem or {}).get("question_text") or ""),
        item_input.get("options") != old_answer.get("options"),
    ]):
        return None, {"status": "stale_input"}
    if draft["status"] != "keyed" and not (single_pass and draft["status"] == "open_ended"):
        return None, draft
    fmt = q["format"]
    if draft["status"] == "open_ended":
        if fmt in release.OBJECTIVE:
            return None, draft
        key = old_answer.get("answer") or draft.get("solution")
    else:
        key = model_key(draft, fmt)
        if (single_pass and fmt not in release.OBJECTIVE and nonempty(key)
                and key.strip().rstrip(".").casefold() in {"proof", "derivation", "see solution"}):
            key = draft.get("solution")
    if not key_matches(fmt, key, key):
        return None, {"status": "unanswerable"}
    model = draft.get("author")
    run = draft.get("run_id", f"draft/{draft_shard}")
    if blind_record is not None:
        blind, blind_shard = blind_record
        if blind["status"] != "keyed":
            return None, blind
        other_key = model_key(blind, fmt)
        receipt = {
            "kind": "model_agreement", "models": [model, blind.get("author")],
            "runs": [run, blind.get("run_id", f"blind/{blind_shard}")], "answers": [key, other_key],
        }
    elif answer_present(old_answer.get("answer")) and draft["status"] == "keyed":
        receipt = {"kind": "existing_answer", "model": model, "run": run}
        if single_pass and draft["status"] == "keyed" and draft.get("confidence") not in {"medium", "high"}:
            return None, {"status": "low_confidence"}
        if (single_pass and fmt not in release.OBJECTIVE and draft.get("agrees_with_existing") is True
                and item_input.get("existing_answer") == old_answer["answer"]
                and not key_matches(fmt, key, old_answer["answer"])):
            receipt["model_answer"] = key
            receipt["comparison"] = "model_reported_equivalence"
            key = old_answer["answer"]
    elif single_pass:
        receipt = {
            "kind": "model_single_pass", "model": model, "run": run,
            "status": draft["status"], "confidence": draft.get("confidence"),
        }
    else:
        return None, draft
    if single_pass and fmt == "numeric" and receipt["kind"] in {"existing_answer", "model_single_pass"}:
        formula = draft.get("formula") or equality_formula(draft.get("solution"), key)
        if nonempty(formula):
            receipt["formula"] = formula
    return {
        "graph": item_input["graph"], "item_id": q["id"],
        "prompt_sha256": question_digest(q, old_answer, stem),
        "answer": key, "solution": draft.get("solution"), "nudge": draft.get("nudge"),
        "step": draft.get("step"), "receipt": receipt,
    }, draft


def coverage(bank, seed, graphs, hidden, restored=frozenset()):
    """Replicate the past-paper source, visibility, difficulty and figure filters offline."""
    skills = {graph: {r["id"] for r in bank.read(graph, "kg_skills", seed)} for graph in graphs}
    served, newly_served = {}, {}
    groups = defaultdict(set)
    canonical = {r["src"]: r["dst"] for graph in graphs for r in bank.read(graph, "kg_edges", seed)
                 if r["type"] == "same_as"}
    for skill_ids in skills.values():
        for skill in skill_ids:
            groups[canonical.get(skill, skill)].add(skill)
    for graph in graphs:
        visible_edges, new_edges = set(), set()
        questions, answers, _ = load_graph(bank, seed, graph)
        eligible = {
            item for item, q in questions.items()
            if q["kind"] == "question" and q["source"] in PAST_SOURCES
            and (q["difficulty"] is None or 0 <= q["difficulty"] <= 10)
            and "needs_figure" not in bank.g1(q, answers.get(item, {}), questions.get(q.get("stem_id")))
        }
        for row in bank.read(graph, "kg_edges", seed):
            if row["type"] == "tests" and row["src"] in eligible:
                if row["src"] not in hidden:
                    visible_edges.update(groups.get(canonical.get(row["dst"], row["dst"]), ()))
                if row["src"] in restored:
                    new_edges.update(groups.get(canonical.get(row["dst"], row["dst"]), ()))
        served[graph], newly_served[graph] = visible_edges, new_edges

    result = {}
    for graph in graphs:
        visible = (graph, "common") if graph in {"cs", "me", "econ"} else (graph,)
        before = set().union(*(served.get(g, set()) for g in visible))
        added = set().union(*(newly_served.get(g, set()) for g in visible))
        result[graph] = {"v55": len(before & skills[graph]),
                         "with_overlay": len((before | added) & skills[graph])}
    return result


def run(bank, seed, quarantine, candidates, out=None, *, swarm_inputs=None, drafts=None, blinds=None,
        single_pass=False):
    held = held_scope(quarantine)
    graphs = sorted(p.name for p in seed.iterdir() if p.is_dir())
    by_item = {}
    for candidate in candidates:
        item = candidate["item_id"]
        if item in by_item or item not in held or held[item][0] != candidate["graph"]:
            raise ValueError(f"duplicate or out-of-scope candidate {item}")
        by_item[item] = candidate
    g3_held = bank.g3_serving_quarantine()
    swarm_inputs, drafts, blinds = swarm_inputs or {}, drafts or {}, blinds or {}
    out_of_scope = sorted((drafts.keys() | blinds.keys()) - held.keys())
    accepted, review, restored_tables = {}, [], {}
    counts = Counter()
    for graph in sorted({graph for graph, _ in held.values()}):
        questions, answers, hints = load_graph(bank, seed, graph)
        grading = index(bank.read(graph, "kg_answer_grading", seed), "question_id")
        for item, (owner, source) in sorted(held.items()):
            if owner != graph:
                continue
            q = questions[item]
            if q["kind"] != "question" or q["source"] != source:
                raise ValueError(f"quarantine disagrees with seed for {item}")
            counts[graph, source, "held"] += 1
            candidate = by_item.get(item)
            old_answer, old_hints = answers.get(item, {}), hints.get(item, {})
            stem = questions.get(q.get("stem_id"))
            draft = None
            if candidate is None:
                candidate, draft = from_swarm(
                    graph, q, old_answer, stem, swarm_inputs.get(item), drafts.get(item), blinds.get(item),
                    single_pass=single_pass,
                )
            reason = ("g3_hold" if item in g3_held
                      else rejection(bank, q, old_answer, old_hints, stem, candidate, draft))
            checked_by = None
            if (not reason and q["format"] == "numeric"
                    and candidate["receipt"]["kind"] in {"existing_answer", "model_single_pass"}):
                checked_by, reason = numeric_check(candidate)
            if reason:
                review.append(review_row(graph, q, reason))
                counts[graph, source, "review"] += 1
                continue
            accepted[item] = candidate
            counts[graph, source, candidate["receipt"]["kind"]] += 1
            answers[item], hints[item] = merged_rows(q, old_answer, old_hints, candidate)
            if checked_by and not grading.get(item, {}).get("checked_by"):
                grading[item] = {
                    "question_id": item, "tolerance": None, "log_tolerance": None,
                    "distractor_reasons": None, "source": None, "signals": None,
                    **grading.get(item, {}), "checked_by": checked_by,
                }
            restored_tables[graph] = answers, hints, grading

    summary = {
        "counts": [{"graph": graph, "source": source, **{key: counts[graph, source, key] for key in (
            "held", *SOURCE_REASONS, "review",
        )}} for graph, source in sorted(set(held.values()))],
        "review_reasons": dict(Counter(row["reason"] for row in review)),
        "swarm_rows_in_scope": len(drafts.keys() & held.keys()),
        "ignored_out_of_scope_swarm_ids": out_of_scope,
        "coverage": coverage(bank, seed, graphs, g3_held | held.keys(), accepted.keys()),
    }
    if out is None:
        return summary
    out.mkdir(parents=True, exist_ok=False)
    output_seed = out / "seed_data/kg"
    shutil.copytree(seed, output_seed)
    gates = out / OUTPUT
    gates.mkdir(parents=True)
    groups = [{**group, "ids": [item for item in group["ids"] if item not in accepted]}
              for group in quarantine["groups"]]
    staged_quarantine = gates / QUARANTINE
    write_json(staged_quarantine, {**quarantine, "groups": [group for group in groups if group["ids"]]})
    for graph, (answers, hints, grading) in restored_tables.items():
        for name, rows in (("kg_answers", answers), ("kg_hints", hints), ("kg_answer_grading", grading)):
            write_json(output_seed / graph / f"{name}.json", list(rows.values()))
    with patch.object(bank, "COMPLETENESS_QUARANTINE", staged_quarantine):
        for graph in restored_tables:
            if any(fails for q, fails, *_ in bank.judge(graph, output_seed) if q["id"] in accepted):
                raise RuntimeError(f"staged {graph} answer failed the bank shape gate")
    write_jsonl(gates / OVERLAY, accepted.values())
    write_jsonl(gates / REVIEW, review)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--quarantine", type=Path, default=release.COMPLETENESS_QUARANTINE)
    parser.add_argument("--overlay", type=Path, default=Path(__file__).with_name(OVERLAY))
    parser.add_argument("--source-solutions", type=Path, help="verified source-only candidates, taking priority")
    parser.add_argument("--swarm-inputs", type=Path, help="directory of original question-only shardNN.jsonl inputs")
    parser.add_argument("--drafts", type=Path, help="directory of draft shardNN.jsonl outputs")
    parser.add_argument("--blind", type=Path, help="directory of independent shardNN.jsonl outputs")
    parser.add_argument("--single-pass", action="store_true",
                        help="accept high/medium draft keys and open-ended rubrics per T230 authorization")
    parser.add_argument("--legacy-inventory", type=Path, help="prompt-bound receipt-only audit inventory")
    parser.add_argument("--legacy-receipts-out", type=Path, help="write a sidecar of existing-key evidence")
    parser.add_argument("--legacy-grading-out", type=Path, help="stage replacement grading tables in a new directory")
    parser.add_argument("--out", type=Path, help="new staging directory, omit for a read-only audit")
    args = parser.parse_args()
    if args.legacy_inventory:
        if not args.legacy_receipts_out:
            parser.error("--legacy-inventory requires --legacy-receipts-out")
        rows = legacy_receipts(release, args.seed, read_jsonl(args.legacy_inventory))
        write_jsonl(args.legacy_receipts_out, rows)
        skipped = stage_legacy_grading(release, args.seed, rows, args.legacy_grading_out) if args.legacy_grading_out else []
        print(json.dumps({"legacy_receipts": dict(Counter(row["receipt"]["kind"] for row in rows)),
                          "grading_skipped_to_preserve_proof": skipped}))
        return
    candidates = read_jsonl(args.overlay)
    if args.source_solutions:
        sources = read_jsonl(args.source_solutions)
        if any(row["receipt"]["kind"] != "source_solution" for row in sources):
            parser.error("--source-solutions expects only source_solution receipts")
        ids = {row["item_id"] for row in sources}
        candidates = sources + [row for row in candidates if row["item_id"] not in ids]
    if args.drafts and not args.swarm_inputs:
        parser.error("--drafts requires --swarm-inputs")
    inputs = load_swarm(args.swarm_inputs.glob("shard*.jsonl"), strict=True) if args.swarm_inputs else {}
    drafts = load_swarm(args.drafts.glob("shard*.jsonl")) if args.drafts else {}
    blind = load_swarm(args.blind.glob("shard*.jsonl")) if args.blind else {}
    print(json.dumps(run(release, args.seed, read_json(args.quarantine), candidates, args.out,
                         swarm_inputs={item: row for item, (row, _) in inputs.items()},
                         drafts=drafts, blinds=blind, single_pass=args.single_pass), indent=2))


if __name__ == "__main__":
    main()

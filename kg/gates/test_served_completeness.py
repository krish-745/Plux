"""Check the public seeded question pool after applying the loader's serving flags."""
from unittest.mock import MagicMock

from kg import load_pg, release


def test_every_displayable_seed_question_has_key_hints_solution_and_needed_figure(record_property):
    graphs = sorted(folder.name for folder in release.SEED.iterdir() if folder.is_dir())
    conn = MagicMock()
    load_pg.stamp(conn, graphs)
    updates = conn.cursor.return_value.__enter__.return_value.executemany.call_args.args[1]
    flags = {item: needs_figure for _, needs_figure, _, _, item in updates}
    failures = {}
    serving_count = 0
    receipt_only_count = 0
    for graph in graphs:
        answers = {row["question_id"]: row for row in release.read(graph, "kg_answers")}
        hints = {row["question_id"]: row for row in release.read(graph, "kg_hints")}
        for question, checks, code_key, agreed, _ in release.judge(graph):
            item = question["id"]
            if flags[item]:
                continue
            serving_count += 1
            answer = answers.get(item, {})
            hint = hints.get(item, {})
            key = answer.get("answer")
            complete = {
                "key": key is not None and bool(str(key).strip()),
                "nudge": bool((hint.get("nudge") or "").strip()),
                "step": bool((hint.get("step") or "").strip()),
                "solution": bool((answer.get("solution") or "").strip()),
                "figure": "needs_figure" not in checks,
            }
            missing = [part for part, present in complete.items() if not present]
            if missing:
                failures[item] = missing
            elif not (code_key or agreed):
                receipt_only_count += 1
    record_property("displayable_questions_missing_only_key_receipt", receipt_only_count)
    print(f"Displayable questions missing only a key receipt: {receipt_only_count}")
    assert serving_count > 0
    assert not failures, f"{len(failures)} incomplete displayable questions: {list(failures.items())[:10]}"


def test_completeness_quarantine_is_used_for_fresh_and_existing_seeds():
    held = release.completeness_quarantine()
    assert held
    conn = MagicMock()
    load_pg.apply_g3_quarantine(conn)
    update, (legacy_and_completeness,) = conn.execute.call_args_list[0].args
    assert "needs_figure = true" in update
    assert held <= set(legacy_and_completeness)

    load_pg.stamp(conn, load_pg.SEED_ORDER)
    updates = conn.cursor.return_value.__enter__.return_value.executemany.call_args.args[1]
    held_tiers = {item: (tier, flag) for tier, flag, _, _, item in updates if item in held}
    assert held_tiers == dict.fromkeys(held, ("proposed", True))

from kg import package_generated


def test_held_priority_items_are_excluded_from_every_seed_table(monkeypatch):
    held = package_generated.load_pg.held_generated_ids()
    assert held
    assert not any(package_generated.pending_rows(["priority_remaining"]).values())

    monkeypatch.setattr(package_generated.load_pg, "held_generated_ids", set)
    pending = package_generated.pending_rows(["priority_remaining"])
    assert {row["id"] for path, rows in pending.items() if path.stem == "kg_questions" for row in rows} == held

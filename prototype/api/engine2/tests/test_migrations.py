from experiments.prototype_2 import store


def test_migrations_idempotent(shadow_db):
    def tables():
        return shadow_db.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = current_schema() ORDER BY tablename"
        ).fetchall()

    store.migrate(shadow_db)
    first = tables()
    assert set(first) >= {(name,) for name in (
        "p2_evidence_factors", "p2_unit_state", "p2_shadow_verdicts", "p2_trigger_log", "p2_review_shadow",
    )}
    store.migrate(shadow_db)
    assert tables() == first

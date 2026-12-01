"""R-026, R-039: loading the seed stamps trust, needs_figure, raw difficulty and the bank release on every question."""
import json

import pytest

from test_seed import SEED  # also puts kg/ on sys.path


def test_seed_load_stamps_trust(test_dsn):
    psycopg = pytest.importorskip("psycopg")
    from kb.db import migrate
    from load_pg import load_seed
    import release

    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    migrate(c)  # idempotent: applying twice is fine
    load_seed(c, SEED)
    one = lambda q: c.execute(q).fetchone()[0]
    version, path = release.latest()
    machine = release.manifest(version)["tiers"]["machine-checked"]
    assert one("SELECT count(*) FROM kg_questions WHERE trust = 'machine-checked'") == machine
    assert one("SELECT count(*) FROM kg_questions WHERE needs_figure") > 0
    assert one("SELECT count(*) FROM kg_questions WHERE needs_figure AND trust <> 'proposed'") == 0
    assert one("SELECT count(*) FROM kg_questions WHERE raw_difficulty IS NOT NULL") > 0
    sha = release.bank_sha(sorted(p.name for p in SEED.iterdir() if p.is_dir()))
    versions = c.execute("SELECT DISTINCT bank_version FROM kg_questions WHERE kind = 'question'").fetchall()
    releases = c.execute("SELECT version, sha FROM bank_releases").fetchall()
    if sha == json.loads(path.read_text(encoding="utf-8"))["bank_sha"]:
        assert (versions, releases) == ([(version,)], [(version, sha)])
    else:  # a seed newer than the last release claims no version
        assert (versions, releases) == ([(None,)], [])
    load_seed(c, SEED, only=["founder"], reset=True)  # a reload stamps again
    assert one("SELECT count(*) FROM kg_questions WHERE trust = 'machine-checked'") == machine
    c.close()

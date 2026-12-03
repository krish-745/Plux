"""Load the selected Entire KG into local Prototype 2 Postgres in one transaction."""

from __future__ import annotations

import importlib
from pathlib import Path
import sys

import psycopg

from experiments.prototype_2 import minor_catalogue


def refresh(url: str, source: Path, revision: str, *, force: bool = False) -> None:
    with psycopg.connect(url) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('prototype-2:kg-refresh'))")
        conn.execute("""CREATE TABLE IF NOT EXISTS p2_kg_source (
            commit text NOT NULL, loaded_at timestamptz NOT NULL DEFAULT now()
        )""")
        loaded = conn.execute("SELECT commit FROM p2_kg_source ORDER BY loaded_at DESC LIMIT 1").fetchone()
        if loaded and loaded[0] == revision and not force:
            conn.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            minor_catalogue.seed(conn)
            print(f"Postgres already has KG {revision[:12]}")
            return

        seed = source / "seed_data" / "kg"
        if not (seed / "common" / "kg_nodes.json").is_file() or not (seed / "cs" / "kg_nodes.json").is_file():
            raise ValueError("The selected KG ref has no packaged common and CS seed")

        for migration in sorted((source / "kb" / "migrations").glob("*.sql")):
            conn.execute(migration.read_text(encoding="utf-8"))
        if conn.execute("SELECT EXISTS (SELECT 1 FROM kg_uploads)").fetchone()[0]:
            raise ValueError("The local KG has uploaded content. Refresh would remove it.")

        # Import the matching upstream loader and release metadata from the same Git revision.
        sys.path[:0] = [str(source / "kg"), str(source)]
        loader = importlib.import_module("load_pg")
        counts = loader.load_seed(conn, path=seed, reset=True, commit=False)
        if not counts.get("cs", {}).get("kg_courses") or not counts.get("cs", {}).get("kg_programme_slots"):
            raise ValueError("The refreshed KG has no CS courses or programme slots")
        conn.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        minor_catalogue.seed(conn, refresh_weights=True)
        conn.execute("INSERT INTO p2_kg_source (commit) VALUES (%s)", (revision,))
    print(f"Postgres loaded KG {revision[:12]} ({', '.join(counts)})")


if __name__ == "__main__":
    url, directory, revision, *flags = sys.argv[1:]
    refresh(url, Path(directory), revision, force="--refresh" in flags)

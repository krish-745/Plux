"""Command line: python -m app.cli {init|seed|reset|tag}."""

from __future__ import annotations

import argparse
import json

from app.config import get_settings
from app.db import get_engine
from app.graph.store import invalidate


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    parser.add_argument("command", choices=["init", "seed", "reset", "tag"])
    parser.add_argument("--force", action="store_true", help="tag: ignore the cache")
    args = parser.parse_args(argv)
    settings = get_settings()
    engine = get_engine()

    from app import seed

    if args.command in ("init", "seed"):
        counts = seed.init(engine, settings.seed_dir)
        print(json.dumps({"seeded": counts} if counts else {"seeded": "skipped, database not empty"}))
    elif args.command == "reset":
        print(json.dumps({"reset": seed.reset(engine, settings.seed_dir)}, sort_keys=True))
    elif args.command == "tag":
        from app.tagging import run_tagging

        print(json.dumps(run_tagging(engine, force=args.force), sort_keys=True))
    invalidate()


if __name__ == "__main__":
    main()

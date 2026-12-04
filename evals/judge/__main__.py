"""CLI entry point for local judge calibration."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import json
from pathlib import Path
import sys

from evals.judge.gate import judge_status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    template = commands.add_parser("template", help="write a blank 50-slot CSV")
    template.add_argument("output", nargs="?", type=Path, help="new CSV path (default: stdout)")
    for name, help_text in (
        ("kappa", "report Cohen's kappa"),
        ("status", "report judge availability and calibration details"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("labels", type=Path, help="CSV or JSONL labels")

    args = parser.parse_args()
    try:
        if args.command == "template":
            sheet = Path(__file__).with_name("template.csv").read_text(encoding="utf-8")
            if args.output is None:
                sys.stdout.write(sheet)
            else:
                with args.output.open("x", encoding="utf-8", newline="") as file:
                    file.write(sheet)
        else:
            status = judge_status(args.labels)
            print(json.dumps(status.kappa if args.command == "kappa" else asdict(status)))
    except (OSError, ValueError, TypeError, csv.Error) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())

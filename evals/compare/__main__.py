"""Run the comparison grid with python -m evals.compare."""

import argparse
import sys
from pathlib import Path

import yaml

from .budget import Limits, live_provider, require_approval
from .cells import CALL_TYPES, load_mapping, parse_cells
from .report import write_reports
from .run import ScriptedProvider, run_grid

HERE = Path(__file__).resolve().parent
APPROVAL = HERE / "budget.approved.yaml"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fake", action="store_true", help="run the local scripted provider")
    mode.add_argument("--live", action="store_true", help="check tech lead approval and invoke the live-mode stub")
    parser.add_argument("--config", type=Path, default=HERE / "compare.example.yaml")
    parser.add_argument("--labels", type=Path, default=None, help="CSV or JSONL labels file for judge calibration")
    parser.add_argument("--out", type=Path, default=HERE.parent / "out" / "compare", help="report directory")
    args = parser.parse_args(argv)

    try:
        config = load_mapping(args.config)
        call_types = config.get("call_types", list(CALL_TYPES))
        if (not isinstance(call_types, list) or any(not isinstance(kind, str) for kind in call_types)
                or sorted(call_types) != sorted(CALL_TYPES)):
            raise ValueError(f"call_types must list each registered call type once: {', '.join(CALL_TYPES)}")
        cells = parse_cells(config)
        limits = Limits.from_config(config)
        if args.live:
            require_approval(APPROVAL, cells, limits)
            return live_provider()
        report = run_grid(cells, limits, ScriptedProvider(), call_types=call_types, labels=args.labels)
        write_reports(report, args.out)
    except (OSError, ValueError, yaml.YAMLError, NotImplementedError) as exc:
        prefix = "live comparison REFUSED" if args.live else "comparison failed"
        print(f"{prefix}: {exc}", file=sys.stderr)
        return 1

    print(f"{report['status']}: {args.out / 'report.json'} and {args.out / 'report.md'}")
    return int(report["status"] == "STOPPED_CAP")


if __name__ == "__main__":
    raise SystemExit(main())

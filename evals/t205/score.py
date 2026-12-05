"""T205 eval: run the reader on the made-up transcripts and score the fields it gets right.

Fields per expected row: code, term, credits, grade (compared as grade points, so letter and number layouts score
the same). A missing row loses all 4 fields; extra rows are counted separately. Bars: clean PDFs 95%, photos 85%.

    python evals/t205/score.py [--only pdf|photo] [--env prototype/.env]
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
BARS = {"pdf": 0.95, "photo": 0.85}
POINTS = {"AA": 10, "AB": 9, "BB": 8, "BC": 7, "CC": 6, "CD": 5, "DD": 4}


def load_env(path: Path) -> None:
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip())


def score_file(expected: list[dict], rows: list) -> tuple[int, int, int]:
    by_code = {r.course_code: r for r in rows}
    right = 0
    for e in expected:
        r = by_code.get(e["course_code"])
        if r is None:
            continue
        right += 1  # code
        right += r.term == e["term"]
        right += r.credits == e["credits"]
        right += r.grade_points == POINTS[e["grade"]]
    extra = len({r.course_code for r in rows} - {e["course_code"] for e in expected})
    return right, 4 * len(expected), extra


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["pdf", "photo"])
    ap.add_argument("--set", choices=["normal", "hard"], default="normal")
    ap.add_argument("--match", nargs="*", default=[], help="only files whose name contains one of these")
    ap.add_argument("--env", default=str(ROOT / "prototype" / ".env"))
    args = ap.parse_args()
    load_env(Path(args.env))
    import litellm

    litellm.suppress_debug_info = True
    from prototype.api.transcript_read import read_transcript

    totals = {k: [0, 0, 0, 0.0, 0.0] for k in BARS}  # right, fields, extra, cost, seconds
    folder = HERE / "files" / ("hard" if args.set == "hard" else "")
    for exp_path in sorted(folder.glob("*.expected.json")):
        name = exp_path.name.removesuffix(".expected.json")
        kind = name.split("-")[1] if args.set == "hard" else ("pdf" if "-pdf-" in name else "photo")
        if kind not in totals:
            totals[kind] = [0, 0, 0, 0.0, 0.0]
        if args.only and kind != args.only:
            continue
        if args.match and not any(m in name for m in args.match):
            continue
        src = next(p for p in exp_path.parent.glob(name + ".*") if not p.name.endswith(".json"))
        r = read_transcript(src.read_bytes(), mimetypes.guess_type(src.name)[0])
        right, fields, extra = score_file(json.loads(exp_path.read_text()), r.rows)
        t = totals[kind]
        t[0], t[1], t[2], t[3], t[4] = (
            t[0] + right,
            t[1] + fields,
            t[2] + extra,
            t[3] + (r.cost_usd or 0),
            t[4] + r.seconds,
        )
        print(f"{name}: route={r.route} {right}/{fields} extra={extra} cost=${r.cost_usd or 0:.4f} {r.seconds}s")
    ok = True
    for kind, (right, fields, extra, cost, secs) in totals.items():
        if fields:
            acc = right / fields
            bar = BARS.get(kind, BARS["photo"])
            ok &= acc >= bar
            print(
                f"{kind}: {acc:.1%} of fields right (bar {bar:.0%}) extra_rows={extra} "
                f"cost=${cost:.4f} time={secs:.1f}s"
            )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

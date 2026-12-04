"""T205: run the transcript reader over every file in transcripts/ (git-ignored).

Full rows go to transcripts/out/<file>.json, which is also git-ignored. The terminal shows only counts, the
route, tokens and cost, never a code, grade or name, so the output is safe in a shared session.

    python scripts/t205-read-transcripts.py [--semester N] [--dir transcripts]
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(ROOT / "transcripts"))
    ap.add_argument("--semester", type=int, default=None, help="current semester, to list missing terms")
    ap.add_argument("--env", default=str(ROOT / "prototype" / ".env"), help="env file with LLM_MODEL and LLM_API_KEY")
    args = ap.parse_args()
    load_env(Path(args.env))
    import litellm

    litellm.suppress_debug_info = True

    from prototype.api.transcript_read import (
        model_name,
        read_transcript,
        vision_switched_off,
    )

    src = Path(args.dir)
    out_dir = src / "out"
    out_dir.mkdir(exist_ok=True)
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in {".pdf", ".jpg", ".jpeg", ".png", ".webp"})
    vision = "off" if vision_switched_off() else "try first"
    print(f"model set: {bool(model_name())}  vision: {vision}  files: {len(files)}")
    for i, path in enumerate(files, 1):
        mime = mimetypes.guess_type(path.name)[0]
        r = read_transcript(path.read_bytes(), mime, current_semester=args.semester)
        (out_dir / f"file{i}{path.suffix.lower()}.json").write_text(json.dumps(r.to_dict(), indent=2))
        low = sum(row.confidence == "low" for row in r.rows)
        known = sum(row.in_catalogue for row in r.rows)
        cost = "n/a" if r.cost_usd is None else f"${r.cost_usd:.4f}"
        print(
            f"file {i} ({'pdf' if path.suffix.lower() == '.pdf' else 'photo'}): route={r.route} pages={r.pages} "
            f"rows={len(r.rows)} flagged={low} in_catalogue={known} terms_found={len(r.terms_found)} "
            f"missing_terms={len(r.missing_terms)} tokens={r.prompt_tokens}+{r.completion_tokens} "
            f"cost={cost} time={r.seconds}s"
        )
        if r.route == "type":
            print(f"  fallback: {r.message.split('(')[-1].rstrip(')')}")
    print(f"full rows: {out_dir}/ (git-ignored)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

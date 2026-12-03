"""python -m evals.claims [--check]: see run.py."""

import json
import sys

from evals.claims.run import BAR_RECALL, BAR_WRONG_BLOCK, run

out = run()
print(json.dumps(out, indent=1))
if "--check" in sys.argv and not (out["recall"] >= BAR_RECALL and out["wrong_block"] <= BAR_WRONG_BLOCK):
    raise SystemExit(f"claim check below the bar: recall {out['recall']} (need {BAR_RECALL}), wrong-block {out['wrong_block']} (max {BAR_WRONG_BLOCK})")

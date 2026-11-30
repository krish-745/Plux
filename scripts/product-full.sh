#!/usr/bin/env bash
# Prints the whole PRD in its original order (T002). docs/product.md is the index; the
# parts in docs/product/ hold the rest between <!-- prd:NN --> markers.
# Usage: scripts/product-full.sh > /tmp/product-full.md
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python3 - <<'PY'
import glob, re
chunks = {}
for f in ["docs/product.md", *sorted(glob.glob("docs/product/*.md"))]:
    for n, body in re.findall(r"<!-- prd:(\d+) -->\n(.*?)\n<!-- /prd:\1 -->", open(f).read(), re.S):
        assert n not in chunks, f"prd:{n} appears twice ({f})"
        chunks[n] = body
nums = sorted(chunks, key=int)
assert [int(n) for n in nums] == list(range(1, len(nums) + 1)), f"missing prd chunk: {nums}"
print("\n".join(chunks[n] for n in nums), end="")
PY

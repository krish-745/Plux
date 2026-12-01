"""Check one grouping-and-tagging output against its input batch, so the model doesn't certify its own work.

Usage: uv run pipeline/check_groups.py <TAG>/in/notes_X.md <TAG>/out/groups_X.jsonl
Fails unless every chunk is in exactly one group, in order, groups stay inside one file, groups of several chunks
total at most 600 words, skills are known leaves, weights sum to at most 1 and junk groups have no skills.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import leaf_ids  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kb" / "src"))
from kb.ingest.tags import MAX_WORDS, check  # noqa: E402,F401  shared with live uploads (kb/src/kb/ingest/tags.py)


if __name__ == "__main__":
    errs = check(Path(sys.argv[1]).read_text(encoding="utf-8"), Path(sys.argv[2]).read_text(encoding="utf-8"), leaf_ids())
    print("\n".join(errs) or "ok")
    sys.exit(bool(errs))

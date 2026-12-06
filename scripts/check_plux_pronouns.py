"""Fail when Plux is described with she/her in the T235-owned copy files."""

from pathlib import Path
import re
import sys


FILES = (
    "docs/prd_v2/03b-plux.md",
    "docs/prd_v2/research/05b_copy_voice.md",
    "docs/prd_v2/research/04_voice_tech_genui.md",
)
PATTERN = re.compile(r"\bPlux\b.{0,100}\b(?:she|her)\b|\b(?:she|her)\b.{0,100}\bPlux\b", re.I | re.S)


def main() -> int:
    failures = []
    for name in FILES:
        text = re.sub(r"\s+", " ", Path(name).read_text(encoding="utf-8"))
        if PATTERN.search(text):
            failures.append(name)
    if failures:
        print("Gendered Plux pronoun found:", *failures, sep="\n  ", file=sys.stderr)
        return 1
    print("No she/her reference near Plux in the T235 copy files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

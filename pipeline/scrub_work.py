"""Apply clean.py's email and roll-number rules to the live working copies, without re-running the whole pipeline.

Usage: uv run pipeline/scrub_work.py
Use it after tightening a rule in clean.py: re-running clean.py would rewrite work/03_clean but not the chunk,
batch and text copies made from it, and re-chunking would undo the merged chunks. Backups (work/backup_*) are not touched.
JSON files are scrubbed on their parsed string values: a regex over the raw JSON text would eat the 'n' of an escaped
newline that sits in front of an email and break the file.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from clean import EMAIL, ROLL  # noqa: E402
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py


FOLDERS = ["03_clean", "04_chunks", "04_chunks_pilot", "04_chunks_grp", "05_tag/in", "05_tag_pilot/in", "05_tag_grp/in", "06_text"]
NO_ASCII_ESCAPE = {"06_text"}  # link.py writes these with ensure_ascii=False


def scrub(s):
    return EMAIL.sub("[email]", ROLL.sub("[roll]", s))


def walk(x):
    if isinstance(x, str):
        return scrub(x)
    if isinstance(x, list):
        return [walk(v) for v in x]
    if isinstance(x, dict):
        return {k: walk(v) for k, v in x.items()}
    return x


def main():
    changed = 0
    for folder in FOLDERS:
        for f in sorted((WORK / folder).glob("*")) if (WORK / folder).exists() else []:
            if f.suffix not in (".md", ".json"):
                continue
            t = f.read_text(encoding="utf-8")
            if f.suffix == ".json":
                u = json.dumps(walk(json.loads(t)), indent=1, ensure_ascii=folder not in NO_ASCII_ESCAPE)
                if json.loads(u) == json.loads(t):
                    continue
            else:
                u = scrub(t)
                if u == t:
                    continue
            f.write_text(u, encoding="utf-8")
            changed += 1
            print("scrubbed", folder, f.name[:12])
    print("files changed:", changed)


if __name__ == "__main__":
    main()

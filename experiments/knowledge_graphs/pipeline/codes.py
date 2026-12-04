"""The institute's course codes and their invented aliases: kg/ holds only aliases.

Everything the pipeline reads from the raw scraped data (folder names, papers, the work/ files made from them)
carries real codes. kg/ and the ids in work/06_text carry aliases (two letters, X, two digits, e.g. CSX07). The
table is pipeline/course_aliases.json: internal, never shipped, and never regenerated, because every id in kg/ and
every output in work/ depends on it. New codes are only appended.

- to_alias(s): rewrite every real code in a string (upper case CS2101 and the lower case cs2101 inside ids).
  Idempotent, so it is safe on strings that are already aliased. Call it wherever pipeline data meets kg/.
- to_real(s): the inverse, only for tools that compare kg/ with the raw data (inventory catalogues).

CLI, for a whole submission copy of the repo (pipeline/ and kb/ still hold real codes):
  uv run pipeline/codes.py <SUBMISSION_DIR>
It rewrites that copy in place (text and file names), deletes the alias table from it, and fails if a real code is left.
It refuses the working repo and any folder without kg/.
"""
import functools, json, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ALIASES = REPO / "pipeline" / "course_aliases.json"
SCAN = ("kg", "pipeline", "kb")
TEXT = {".json", ".md", ".py", ".sql", ".txt", ".yaml", ".yml", ".csv", ".sh", ".toml"}
CODE = re.compile(r"(?<![0-9A-Za-z])([A-Z]{2})(\d{3,4})(?![0-9A-Za-z])")  # 3 digits: old-scheme codes


def text_files(root):
    return [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in TEXT and ".git" not in p.parts
            and ".venv" not in p.parts]


@functools.cache
def table():
    return json.loads(ALIASES.read_text(encoding="utf-8"))


def rewrite(s, tab):
    # one regex over all codes, so an alias is never itself rewritten; keeps the case of what it replaces
    alt = "|".join(sorted(tab, key=len, reverse=True))
    pat = re.compile(rf"(?<![0-9A-Za-z])({alt})(?![0-9A-Za-z])", re.I)
    return pat.sub(lambda m: tab[m.group(1).upper()] if m.group(1).isupper() else tab[m.group(1).upper()].lower(), s)


def to_alias(s):
    return rewrite(s, table())


def to_real(s):
    return rewrite(s, {v: k for k, v in table().items()})


def extend():
    """Append an alias for any code seen in kg/, pipeline/ or kb/ that has none yet; old aliases never move."""
    depts = {k[:2] for k in table()}
    seen = set()
    for d in SCAN:
        for p in text_files(REPO / d):
            if p != ALIASES:
                seen |= {a + b for a, b in CODE.findall(p.read_text(encoding="utf-8", errors="ignore")) if a in depts}
    return append(seen)


def append(codes):
    """Append an alias for each code that has none yet (next free <dept>X<nn>); old aliases never move."""
    tab = dict(table())
    used = set(tab.values())
    for code in sorted(set(codes) - set(tab)):
        n = 1
        while f"{code[:2]}X{n:02}" in used:
            n += 1
        tab[code] = used_alias = f"{code[:2]}X{n:02}"
        used.add(used_alias)
    ALIASES.write_text(json.dumps(tab, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    table.cache_clear()
    return tab


def leftovers(root, tab):
    alt = "|".join(tab)
    pat = re.compile(rf"(?<![0-9A-Za-z])({alt})(?![0-9A-Za-z])", re.I)
    bad = [str(p.relative_to(root)) for p in root.rglob("*") if pat.search(p.name)]
    bad += [str(p.relative_to(root)) for p in text_files(root) if pat.search(p.read_text(encoding="utf-8", errors="ignore"))]
    return bad


def anonymize(target, tab):
    """Rewrite every text file and file name under target. Returns what still holds a real code."""
    for p in text_files(target):
        s = p.read_text(encoding="utf-8")
        t = rewrite(s, tab)
        if t != s:
            p.write_text(t, encoding="utf-8")
    for p in sorted(target.rglob("*"), key=lambda p: len(p.parts), reverse=True):  # deepest first
        n = rewrite(p.name, tab)
        if n != p.name:
            p.rename(p.with_name(n))
    return leftovers(target, tab)


def main(target):
    target = Path(target).resolve()
    if target == REPO or not (target / "kg").is_dir():
        sys.exit("refusing: point this at the submission copy (a folder with kg/ in it), not the working repo")
    tab = extend()
    (target / "pipeline" / "course_aliases.json").unlink(missing_ok=True)
    bad = anonymize(target, tab)
    if bad:
        sys.exit("real course codes still in: " + ", ".join(bad[:20]))
    print(f"{len(tab)} course codes replaced in {target}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

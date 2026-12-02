"""Extend seed_data/kg with rows the build has and the seed lacks, without rewriting any existing row (T103).

    python kg/seed_append.py <fresh_dir> [seed_dir]      fresh_dir: an export_seed run with its content guard off

For every graph/table the output follows the fresh export's order. A row whose key is already in the seed keeps the
seed's bytes (so packaged content the build cannot rebuild, like MCQ options, survives); a row only the build has
is added. Rows only the seed has stay, at the end. Differences in a shared row are counted, never applied."""
import json
import sys
from pathlib import Path

KEYS = {"documents": ("sha256",), "kg_answers": ("question_id",), "kg_courses": ("id",),
        "kg_edges": ("src", "dst", "type"), "kg_hints": ("question_id",), "kg_nodes": ("id",),
        "kg_note_parts": ("note_id", "ord"), "kg_notes": ("id",),
        "kg_question_sources": ("question_id", "sha256"), "kg_questions": ("id",),
        "kg_skills": ("id",), "kg_topics": ("id",), "kg_goals": ("id",), "kg_resources": ("id",)}


def lines(path):
    """Row lines of a seed file (one JSON object per line, as export_seed writes them)."""
    return [l.rstrip(",") for l in path.read_text(encoding="utf-8").splitlines() if l not in ("[", "]", "[]", "")]


def key(table, line):
    row = json.loads(line)
    return tuple(json.dumps(row.get(k), sort_keys=True) for k in KEYS[table]) if table in KEYS else line


def merge(fresh_dir, seed_dir):
    report = {}
    for fpath in sorted(Path(fresh_dir).glob("*/*.json")):
        graph, table = fpath.parent.name, fpath.stem
        spath = Path(seed_dir) / graph / fpath.name
        old = {}
        for l in (lines(spath) if spath.exists() else []):
            old.setdefault(key(table, l), l)
        out, seen, added, differs = [], set(), 0, 0
        for l in lines(fpath):
            k = key(table, l)
            if k in seen:
                continue
            seen.add(k)
            if k in old:
                differs += old[k] != l
                out.append(old[k])
            else:
                out.append(l)
                added += 1
        extra = [l for k, l in old.items() if k not in seen]
        out += extra
        spath.parent.mkdir(parents=True, exist_ok=True)
        spath.write_bytes((("[\n" + ",\n".join(out) + "\n]\n") if out else "[]\n").encode("utf-8"))
        report[f"{graph}/{table}"] = dict(seed=len(old), fresh=len(seen), added=added, seed_only=len(extra), differs=differs)
    return report


if __name__ == "__main__":
    for name, r in merge(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "seed_data/kg").items():
        print(name, r)

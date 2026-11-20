# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Merge the content check (INVENTORY_CHECK.md) into one table, and rename badly named files.

Usage:
  uv run pipeline/inventory_apply.py            # check outputs, write work/inventory_final.csv, rename nothing
  uv run pipeline/inventory_apply.py --apply    # also rename; logs old -> new in work/inventory/renames.csv
  uv run pipeline/inventory_apply.py --undo     # reverse the renames in that log

A file is badly named when its path (folders + name) does not state the course its content shows,
or its file name carries upload noise (13-digit timestamps, WhatsApp, DOC-..., Scan ...) or a person's title.
Only files with a course and confidence high or medium are renamed. They stay in their folder.
"""
import csv, importlib.util, json, re, sys
from collections import Counter
from pathlib import Path
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "Internal Scrapped Data"
W = WORK / "inventory"
FINAL = WORK / "inventory_final.csv"
LOG = W / "renames.csv"
KINDS = {"pyq", "solution", "tutorial", "assignment", "slides", "notes", "book", "syllabus", "lab", "other"}
LEVELS = {"btech", "mtech", "msc", "phd", "unknown"}
PAIRS = [("ME1102", "ME1202"), ("ME1101", "ME1201"), ("CH1101", "CH1201"), ("PH1101", "PH1201"),
         ("CE1101", "CE1201"), ("EE1101", "EE1201")]
NOISE = re.compile(r"^\d{13}-|whatsapp|\bDOC-\d|\bscan\b|\bIMG[-_]\d|\bDr\.|z-lib|1lib", re.I)

spec = importlib.util.spec_from_file_location("inv", REPO / "pipeline/inventory.py")
inv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inv)


def norm(s):
    return re.sub(r"([A-Z]{2})[\s_\-–]*(\d{3,4})", r"\1\2", s.upper())


def aliases(code):
    out = {code}
    for a, b in PAIRS:
        if code in (a, b):
            out |= {a, b}
    return out


def load_outputs():
    batches = sorted((W / "batches").glob("b*.json"))
    got, problems = {}, []
    for b in batches:
        want = {i["id"] for i in json.loads(b.read_text(encoding="utf-8"))}
        out = W / "out" / (b.stem + ".jsonl")
        if not out.exists():
            problems.append(f"{b.stem}: no output")
            continue
        seen = set()
        for n, line in enumerate(out.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"{b.stem}:{n}: bad JSON")
                continue
            if r.get("id") not in want:
                problems.append(f"{b.stem}:{n}: unknown id {r.get('id')}")
                continue
            if r.get("kind") not in KINDS or r.get("level") not in LEVELS or r.get("confidence") not in ("high", "medium", "low"):
                problems.append(f"{b.stem}:{n}: bad field value")
            seen.add(r["id"])
            got[r["id"]] = r
        if want - seen:
            problems.append(f"{b.stem}: {len(want - seen)} items missing")
    return got, problems


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:n].strip("-")


def new_name(r, ext):
    code = r["course"].replace("old:", "")
    parts = [code, r["kind"], r.get("exam", ""), r.get("year", ""), slug(r.get("topic", ""))]
    return "_".join(p for p in parts if p) + ext


def badly_named(path, code):
    if not code:
        return False
    n = norm(path)
    stated = any(a in n for a in aliases(code.replace("old:", "")))
    return not stated or bool(NOISE.search(Path(path).name))


CAT_KIND = {"pyq": "pyq", "solutions": "solution", "tutorials": "tutorial", "assignments": "assignment",
            "slides": "slides", "notes": "notes", "books": "book", "labs": "lab"}


def from_catalogue(c):
    """A file whose own text confirms its folder (inventory.agrees): course, kind, exam and year from the cleaned
    catalogue, as if a model had checked it. Old 3-digit codes keep the old: prefix, like the model's answers."""
    code = c["course_code"]
    return {"course": ("old:" + code) if len(code) == 5 else code,
            "kind": CAT_KIND.get(c["ocr_kind"] if c["type"] == "ocr" else c["type"], "other"),
            "exam": c.get("exam", ""), "year": c.get("year", ""), "level": "btech", "topic": "",
            "confidence": "high", "evidence": "text names the folder's course; course and kind from catalog.csv"}


def keep(row):
    """Carry the catalogue's hash through (plan() joins on it); inventories made before it existed have none.
    It is empty for files not in catalog.csv (the catalogue itself, _reports/), which plan() never looks up."""
    return {"catalog_sha12": row["catalog_sha12"]} if "catalog_sha12" in row else {}


def build():
    got, problems = load_outputs()
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems))
    cat = inv.catalogue()
    rows = list(csv.DictReader((WORK / "inventory.csv").open(encoding="utf-8")))
    cat_rows = {c["sha256_12"]: c for c in csv.DictReader((RAW / "catalog.csv").open(encoding="utf-8"))}
    out = []
    for row in rows:
        r = got.get(row["sha256"][:12])
        if not r and row.get("catalog_sha12") in cat_rows and inv.agrees(row):
            r = from_catalogue(cat_rows[row["catalog_sha12"]])
        if not r:
            out.append({"path": row["path"], "sha256": row["sha256"], **keep(row), "status": "unchecked"})
            continue
        code = r.get("course", "")
        if not code and row["path_codes"]:  # course outside the catalogue (other departments): take the name's code, never rename
            code, r["confidence"] = row["path_codes"].split()[0], "low"
        plain = code.replace("old:", "")
        branch = inv.branch_of(plain, cat) if plain else ""
        if r.get("level") in ("mtech", "msc", "phd"):
            branch = "pg"
        bad = badly_named(row["path"], code)
        rename = bad and code and r["confidence"] in ("high", "medium")
        out.append({
            "path": row["path"], "sha256": row["sha256"], **keep(row), "status": "checked", "course": code, "branch": branch,
            "kind": r["kind"], "exam": r.get("exam", ""), "year": r.get("year", ""), "level": r["level"],
            "topic": r.get("topic", ""), "confidence": r["confidence"], "evidence": r.get("evidence", ""),
            "badly_named": "yes" if bad else "", "new_name": new_name(r, Path(row["path"]).suffix.lower()) if rename else "",
        })
    # same name in the same folder: number them
    taken = Counter()
    for o in out:
        if o.get("new_name"):
            key = (str(Path(o["path"]).parent), o["new_name"])
            taken[key] += 1
            if taken[key] > 1:
                stem, ext = o["new_name"].rsplit(".", 1)
                o["new_name"] = f"{stem}_{taken[key]}.{ext}"
    fields = ["path", "sha256", *(["catalog_sha12"] if "catalog_sha12" in rows[0] else []), "status", "course", "branch", "kind", "exam", "year", "level", "topic",
              "confidence", "evidence", "badly_named", "new_name"]
    with FINAL.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    print("branch:", Counter(o.get("branch", "?") for o in out).most_common())
    print("confidence:", Counter(o.get("confidence", "?") for o in out).most_common())
    print("badly named:", sum(1 for o in out if o.get("badly_named")), "| to rename:", sum(1 for o in out if o.get("new_name")))
    return out, problems


def apply(out):
    if LOG.exists():
        sys.exit(f"{LOG} exists: run --undo first, or move it away")
    done = []
    for o in out:
        if not o.get("new_name"):
            continue
        src = RAW / o["path"]
        dst = src.with_name(o["new_name"])
        if dst.exists() or not src.exists():
            print("skip", o["path"])
            continue
        src.rename(dst)
        done.append((o["path"], dst.relative_to(RAW).as_posix()))
        o["path"], o["badly_named"], o["new_name"] = done[-1][1], "", ""
    with LOG.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("old", "new"), *done])
    with FINAL.open("w", newline="", encoding="utf-8") as f:  # keep the table pointing at the new names
        w = csv.DictWriter(f, fieldnames=list(out[0]) if "course" in out[0] else list(next(o for o in out if "course" in o)))
        w.writeheader()
        w.writerows(out)
    print(f"renamed {len(done)}; log {LOG}")


def undo():
    rows = list(csv.reader(LOG.open(encoding="utf-8")))[1:]
    for old, new in reversed(rows):
        (RAW / new).rename(RAW / old)
    LOG.rename(LOG.with_suffix(".undone.csv"))
    print(f"restored {len(rows)}")


if __name__ == "__main__":
    if "--undo" in sys.argv:
        undo()
    else:
        out, problems = build()
        if "--apply" in sys.argv:
            if problems:
                sys.exit("not renaming while outputs have problems")
            apply(out)

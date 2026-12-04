"""Build core_syllabus.jsonl: the course pages of every core course, read the same way as the electives.

    uvx --with pdfplumber python seed/rules/core_syllabus.py <folder of curriculum PDFs>

Reuses syllabus_extract.build() with the core rows of course_columns.jsonl in place of the elective list.
Same fields and statuses as elective_syllabus.jsonl; `elective_ids` lists the programmes instead.
"""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import syllabus_extract as sx  # noqa: E402

OUT = HERE / "core_syllabus.jsonl"


def core_rows():
    rows = [json.loads(x) for x in (HERE / "course_columns.jsonl").read_text().splitlines() if x.strip()]
    return [{"course_code": r["course_code"], "title": r["title"], "elective_id": r["programme"],
             "source": r["source"]} for r in rows if r["course_type"] == "Core"]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    sources = {r["source_key"]: r for r in csv.DictReader((HERE / "sources.csv").open())}
    rows, review = sx.build(Path(sys.argv[1]), sources, core_rows())
    for row in rows:
        row["programmes"] = row.pop("elective_ids")
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    pub = sum(r["status"] == "published" for r in rows)
    print(f"wrote {OUT.name}: {len(rows)} core codes, {pub} with a course page; {len(review)} rows for a person")
    return 0


if __name__ == "__main__":
    sys.exit(main())

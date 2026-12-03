"""Per-semester SPI and CPI for the frozen students (S001-S060, N01-N03), as a side file. Their files stay untouched.

Run: python evals/students/v1_cpi.py  ->  evals/students/derived/v1_semester_cpi.yaml

Only students whose shared transcript covers every earlier semester and grades every course are included; the rest
are listed with the reason. Same rules as the transcript cohort (F counts 0, 13.7). v1 has no repeats.
"""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def wmean(rows):
    cr = sum(r["credits"] for r in rows)
    return round(sum(r["grade_point"] * r["credits"] for r in rows) / cr, 2) if cr else None


def main():
    out, skipped = {}, {}
    for sub in ("profiles", "named"):
        for f in sorted((HERE / sub).glob("*.yaml")):
            p = yaml.safe_load(f.read_text(encoding="utf-8"))
            rows, sem = p["courses_completed"], p["semester"]
            if sem == 1:
                skipped[p["id"]] = "semester 1: no grades yet"
            elif not p["transcript_shared"] or not rows:
                skipped[p["id"]] = "transcript not shared"
            elif any(r["grade_point"] is None for r in rows):
                skipped[p["id"]] = "grades not disclosed"
            elif {r["semester"] for r in rows} != set(range(1, sem)):
                skipped[p["id"]] = "earlier semesters missing from the transcript"
            else:
                out[p["id"]] = [{"semester": s, "spi": wmean([r for r in rows if r["semester"] == s]),
                                 "cpi": wmean([r for r in rows if r["semester"] <= s])} for s in range(1, sem)]
    doc = {"generated_by": "evals/students/v1_cpi.py", "rule": "F counts 0 in SPI and CPI (13.7)",
           "students": out, "not_included": skipped}
    path = HERE / "derived" / "v1_semester_cpi.yaml"
    path.parent.mkdir(exist_ok=True)
    path.write_text("# SYNTHETIC: derived from the frozen v1 students, not real students\n"
                    + yaml.safe_dump(doc, sort_keys=False, width=120), encoding="utf-8", newline="\n")
    print(f"{len(out)} students with per-semester CPI, {len(skipped)} not included")


if __name__ == "__main__":
    main()

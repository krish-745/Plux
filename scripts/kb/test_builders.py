import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import catalogue  # noqa: E402
import courses  # noqa: E402
import finalize  # noqa: E402
import internal_ocr  # noqa: E402
import rules  # noqa: E402
from scrub import Scrubber  # noqa: E402

MD = """# Title

Intro line.

## Revised curriculum

| Four-year programme | Degree credits including first year |
|---|---:|
| Chemical Engineering | 166 |

**One minor per student.** At most one.

| Minor | Course requirements | Credits |
|---|---|---:|
| Thermal | MEX12 [S3] (4), MEX18 [S4] (5) | 9 |

## Ordinance rules

| Area | Rule |
|---|---|
| Standard semester | Normal registration is 16-28 credits. |

### Semester load

Ceilings apply.

| Scheduled work | Credit cap | Contact-hour cap |
|---|---|---|
| Approved minor addition | Exempt | Exempt |
"""


def test_rules_parse_kinds_and_values():
    rows = rules.parse(MD)
    kinds = [r["kind"] for r in rows]
    assert kinds.count("programme_credits") == 1 and kinds.count("minor") == 1
    assert kinds.count("ordinance") == 1 and kinds.count("load_cap") == 1
    assert "policy" in kinds and "load_note" in kinds
    minor = next(r for r in rows if r["kind"] == "minor")
    assert json.loads(minor["values_json"])["courses"][1] == {"code": "MEX18", "semester": 4, "credits": 5.0}
    assert all("\n" not in r["text"] and r["text"] for r in rows)
    assert [r["rule_id"] for r in rows][:2] == ["AR001", "AR002"]


def test_rules_cli_copies_md_exactly(tmp_path):
    src = tmp_path / "r.md"
    src.write_bytes(MD.encode())
    import subprocess
    subprocess.run([sys.executable, str(Path(rules.__file__)), "--rules-md", str(src), "--out", str(tmp_path / "o")], check=True)
    assert (tmp_path / "o" / "academic_rules.md").read_bytes() == MD.encode()
    assert not (tmp_path / "o" / "rules.csv").exists()


def test_courses_short_and_check():
    assert courses.short("a b", "not published") == "a b"
    long = courses.short("word " * 200)
    assert len(long) <= 404 and long.endswith("...")
    sc = Scrubber(internal=True, code_map={})
    courses.check([{"code": "CSX08", "title": "Algorithms"}], sc)
    with pytest.raises(SystemExit):
        courses.check([{"code": "CSX08", "title": "see CS2101"}], sc)
    with pytest.raises(SystemExit):
        courses.check([{"code": "CSX08", "title": "mail a" + "@b.com"}], sc)


def test_internal_ocr_rules(tmp_path, monkeypatch):
    d = tmp_path / "int"
    (d / "x").mkdir(parents=True)
    cols = ["path", "dept", "course_code", "course_name", "type", "ocr_kind", "original_path", "sha256_12"]
    rows = [
        ("x/a.md", "CS", "CS2101", "Algo", "ocr", "notes", "o/a", "aaaaaaaaaaaa"),
        ("x/b.md", "CS", "CS2101", "Algo", "ocr", "pyq", "o/b", "bbbbbbbbbbbb"),
        ("x/c.md", "CS", "CS9999", "Nope", "ocr", "notes", "o/c", "cccccccccccc"),
        ("x/student-work_1.md", "CS", "CS2101", "Algo", "ocr", "notes", "o/d", "dddddddddddd"),
        ("x/e.md", "ZZ", "ZZ1000", "Other", "ocr", "notes", "o/e", "eeeeeeeeeeee"),
        ("x/f.md", "CS", "CS2101", "Algo", "pdf", "", "o/f", "ffffffffffff"),
    ]
    with (d / "catalog.csv").open("w", encoding="utf8", newline="") as fh:
        w = csv.writer(fh); w.writerow(cols); w.writerows(rows)
    body = "Contact me" + "@x.com. See CS2101 for the Algorithm notes and more text here to pass the minimum length rule easily."
    for n in "abcde":
        (d / "x" / f"{n}.md").write_text(body, encoding="utf8")
    (d / "x" / "student-work_1.md").write_text(body, encoding="utf8")
    monkeypatch.setattr(internal_ocr, "load_code_map", lambda: {"CS2101": "CSX06"})
    monkeypatch.setattr(internal_ocr, "git_json", lambda ref, p: [{"course_code": "CSX06"}])
    st = internal_ocr.run(d, "ref", tmp_path / "out", tmp_path / "held")
    assert st["kept_notes"] == 1 and st["held_pyq"] == 1
    assert st["skip_unmapped"] >= 1 and st["skip_student"] == 1 and st["skip_dept"] == 1
    out = next((tmp_path / "out").glob("*.jsonl")).read_text(encoding="utf8")
    r = json.loads(out.splitlines()[0])
    assert "me" + "@x.com" not in out and "CS2101" not in out and "CSX06" in r["text"]
    assert "path" not in r and r["course_code"] == "CSX06"
    assert list((tmp_path / "held").glob("*.jsonl"))


def test_catalogue_notes_and_catalogue(tmp_path, monkeypatch):
    data = {
        "kg_resources.json": [{"id": "r1", "name": "N", "role": "teach", "url": "https://a.org/x", "sha256": "s1",
                               "licence": "MIT", "nc": False, "attribution": None},
                              {"id": "r2", "name": "M", "role": "teach", "url": "https://b.org/y", "sha256": "s2",
                               "licence": "MIT", "nc": True, "attribution": None}],
        "kg_notes.json": [{"id": "n1", "name": "Note", "sha256": "h", "pages": [1], "note_text": "x" * 80},
                          {"id": "n2", "name": "Short", "sha256": "h2", "pages": [1], "note_text": "tiny"}],
    }
    monkeypatch.setattr(catalogue, "git_json", lambda ref, p: data.get(p.rsplit("/", 1)[1]) or (_ for _ in ()).throw(KeyError(p)))
    ext = tmp_path / "ext"
    (ext / "links").mkdir(parents=True)
    (ext / "manifest.jsonl").write_text(json.dumps({"sha256": "s1", "status": "ship", "url": None}) + "\n", encoding="utf8")
    out = tmp_path / "out"
    out.mkdir()
    st = catalogue.notes("ref", out)
    assert st["common_note"] == 1 and st["skip_short"] >= 1
    cs = catalogue.catalogue(ext, "ref", out)
    rows = list(csv.DictReader((out / "resources_catalogue.csv").open(encoding="utf8")))
    by = {r["resource_id"]: r for r in rows if r["graph"] == "common"}
    assert by["r1"]["corpus_status"] == "ship" and by["r2"]["corpus_status"] == "not_in_corpus"
    assert by["r2"]["nc"] == "True"


def test_finalize_is_json_safe():
    line = json.dumps({"text": "line\nmail a.b" + "@c.org at /" + "home/me/x and bad" + chr(0xFFFD) + "char " + "2301" + "AB12"})
    fixed = json.loads(json.dumps(finalize.walk(json.loads(line))))
    t = fixed["text"]
    assert "@" not in t and "/" + "home/" not in t and chr(0xFFFD) not in t and "" + "2301" + "AB12" not in t
    assert t.startswith("line\n")


def test_scrubber_basic():
    sc = Scrubber(internal=True, code_map={"CS2101": "CSX06"}, terms=["Hidden Place"])
    out = sc.scrub("Mail a" + "@b.com, roll " + "2401" + "AI42, phone 98765" + "43210, Hidden Place, CS2101 and ME 999 " + chr(0x928) + chr(0x92e) + "")
    assert "a" + "@b.com" not in out and "" + "2401" + "AI42" not in out and "98765" + "43210" not in out
    assert "Hidden Place" not in out and "CSX06" in out and "[COURSE]" in out
    assert not sc.residual(out)

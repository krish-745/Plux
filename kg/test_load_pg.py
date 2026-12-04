import json

import load_pg


def test_source_rows_use_packaged_extraction_on_a_clean_checkout(tmp_path, monkeypatch):
    seed = tmp_path / "seed"
    common = seed / "common"
    common.mkdir(parents=True)
    work = tmp_path / "work" / "cs"
    monkeypatch.setattr(load_pg, "GRAPH", "cs")
    monkeypatch.setattr(load_pg, "ROOT", tmp_path / "cs")
    monkeypatch.setattr(load_pg, "WORK", work)
    monkeypatch.setattr(load_pg, "TEXT", work / "06_text")
    monkeypatch.setattr(load_pg, "SEED", seed)
    monkeypatch.setattr(load_pg, "bank_notes", lambda: ([], {}, {}))
    monkeypatch.setattr(load_pg, "bank_items", lambda **kwargs: [])
    monkeypatch.setattr(load_pg, "hints", lambda: {})
    monkeypatch.setattr(load_pg, "frozen_ranks", lambda raw, **kwargs: {"q1": 3})

    tables = {
        "kg_questions": [{"id": "q1", "question_text": "What is two plus two?"}],
        "kg_answers": [{"question_id": "q1", "answer": "4", "options": None, "solution": "Add."}],
        "kg_question_sources": [{"question_id": "q1", "sha256": "source-sha", "year": 2024}],
        "kg_notes": [{"id": "n1", "note_text": "Addition notes"}],
        "kg_hints": [{"question_id": "q1", "nudge": "Count up.", "step": "Start at two."}],
    }
    for table, data in tables.items():
        (common / f"{table}.json").write_text(json.dumps(data), encoding="utf-8")

    def source_rows():
        return load_pg.rows(
            [], {"nodes": [], "edges": []}, [], [{"id": "doc", "sha256": "source-sha"}],
            {"source": {"questions": [
                {"id": "q1", "source_kind": "pyq", "format": "numeric", "from_source": "doc", "tests": []},
                {"id": "q2", "source_kind": "derived", "format": "short", "tests": []},
            ]}},
            {"source": [{"id": "n1", "from_source": "doc", "covers": []}]}, [],
        )

    rows = source_rows()
    assert rows["questions"] == [
        ("q1", "question", "pyq", "numeric", "What is two plus two?", 3, None),
        ("q2", "question", "derived", "short", None, None, None),
    ]
    assert rows["answers"] == [("q1", None, "4", "Add.")]
    assert rows["notes"] == [("n1", "n1", "doc", [], "Addition notes")]
    assert rows["qsources"] == [("q1", "doc", None, 2024, None, None, None)]
    assert rows["hints"] == [("q1", "Count up.", "Start at two.")]

    text = work / "06_text"
    text.mkdir(parents=True)
    (text / "questions.json").write_text('{"q1": "Updated extraction"}', encoding="utf-8")
    assert source_rows()["questions"][0][4] == "Updated extraction"


def test_course_columns_mapped_via_to_alias_and_merged(tmp_path, monkeypatch):
    import codes

    # Invented codes only: never put real course codes or URLs inside kg/.
    aliases = {"QQ2101": "QQX01", "ZZ1101": "ZZX01"}
    sources_csv = tmp_path / "sources.csv"
    sources_csv.write_text(
        "source_key,registry_id,title,section_or_pages,retrieved,sha256,locator,notes\n"
        "C-QQ,,Curriculum,p1,2026-12-04,abc,<institute-host>/revised/qq,\n",
        encoding="utf-8",
    )
    cols_jsonl = tmp_path / "course_columns.jsonl"
    entries = [
        {"course_code": "QQ2101", "title": "Intro", "programme": "Prog A", "course_type": "Core",
         "semester_offered": "odd", "mode": "not published", "source": "C-QQ", "as_of": "2026-12-04",
         "verified_by": "tech-3"},
        {"course_code": "QQ2101", "title": "Intro", "programme": "Prog B", "course_type": "Core",
         "semester_offered": "even", "mode": "not published", "source": "C-QQ", "as_of": "2026-12-04",
         "verified_by": "tech-3"},
        {"course_code": "ZZ1101", "title": "Spec", "programme": "Prog A", "course_type": "SPEC",
         "semester_offered": "even", "mode": "not published", "source": "C-QQ", "as_of": "2026-12-04",
         "verified_by": ""},
        {"course_code": "WW9999", "title": "Unaliased", "programme": "Prog A", "course_type": "HSS",
         "semester_offered": "odd", "mode": "not published", "source": "C-QQ", "as_of": "2026-12-04",
         "verified_by": ""},
    ]
    cols_jsonl.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")

    monkeypatch.setattr(codes, "table", lambda: aliases)
    meta, unmapped = load_pg.course_columns_by_alias(cols_jsonl, sources_csv, alias_fn=codes.to_alias)
    assert unmapped == ["WW9999"]
    assert meta["QQX01"] == {
        "mode": "not published",
        "semester_offered": "both",
        "source_locator": "<institute-host>/revised/qq",
        "as_of": "2026-12-04",
        "verified_by": "tech-3",
        "course_type": "Core",
    }
    assert meta["ZZX01"]["verified_by"] == "proposed"
    assert meta["ZZX01"]["course_type"] == "DE"
    assert load_pg.map_course_type("HSS") == "IDE"
    assert load_pg.map_course_type("minor") == "IDE"


def test_rows_attach_course_columns_and_kg_stays_anonymous(tmp_path, monkeypatch):
    import build
    import codes

    aliases = {"QQ2101": "QQX01"}
    sources_csv = tmp_path / "sources.csv"
    sources_csv.write_text(
        "source_key,registry_id,title,section_or_pages,retrieved,sha256,locator,notes\n"
        "C-QQ,,Curriculum,p1,2026-12-04,abc,<institute-host>/revised/qq,\n",
        encoding="utf-8",
    )
    cols_jsonl = tmp_path / "course_columns.jsonl"
    cols_jsonl.write_text(
        json.dumps({"course_code": "QQ2101", "title": "Intro", "programme": "Prog A", "course_type": "Core",
                    "semester_offered": "odd", "mode": "not published", "source": "C-QQ",
                    "as_of": "2026-12-04", "verified_by": "tech-3"}) + "\n",
        encoding="utf-8",
    )
    seed = tmp_path / "seed"
    (seed / "common").mkdir(parents=True)
    work = tmp_path / "work" / "cs"
    monkeypatch.setattr(load_pg, "GRAPH", "cs")
    monkeypatch.setattr(load_pg, "ROOT", tmp_path / "cs")
    monkeypatch.setattr(load_pg, "WORK", work)
    monkeypatch.setattr(load_pg, "TEXT", work / "06_text")
    monkeypatch.setattr(load_pg, "SEED", seed)
    monkeypatch.setattr(load_pg, "COURSE_COLUMNS", cols_jsonl)
    monkeypatch.setattr(load_pg, "RULES_SOURCES", sources_csv)
    monkeypatch.setattr(load_pg, "_default_alias_fn", lambda: (lambda s: codes.rewrite(s, aliases)))
    monkeypatch.setattr(load_pg, "bank_notes", lambda: ([], {}, {}))
    monkeypatch.setattr(load_pg, "bank_items", lambda **kwargs: [])
    monkeypatch.setattr(load_pg, "hints", lambda: {})
    monkeypatch.setattr(load_pg, "frozen_ranks", lambda raw, **kwargs: {})

    course = {
        "course_id": "QQX01", "course_name": "Intro", "course_type": "Core",
        "semester": 3, "ltpc": "3-0-0-3", "credits": 3, "topics": [],
    }
    data = load_pg.rows([course], {"nodes": [], "edges": []}, [], [], {}, {}, [])
    assert data["courses"] == [(
        "QQX01", "Intro", "QQX01", [], 3, "Core", 3, False, None, None, "3-0-0-3", False,
        "not published", "odd", "<institute-host>/revised/qq", "2026-12-04", "tech-3",
    )]
    assert build.real_course_codes(load_pg.HERE) == []


def test_real_seed_course_columns_populated_for_aliased_courses():
    meta, unmapped = load_pg.course_columns_by_alias()
    assert meta  # packaged alias map matches courses in seed/rules/course_columns.jsonl
    assert isinstance(unmapped, list)
    for g in ("common", "cs", "me", "econ"):
        rows = json.loads((load_pg.SEED / g / "kg_courses.json").read_text(encoding="utf-8"))
        for row in rows:
            if row["id"] in meta:
                for field in ("mode", "semester_offered", "source_locator", "as_of", "verified_by"):
                    assert row[field] == meta[row["id"]][field], (g, row["id"], field)

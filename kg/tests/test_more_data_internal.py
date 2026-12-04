from collections import Counter
import json
from pathlib import Path
from zipfile import ZipFile

from pipeline.more_data_internal import Candidate, classify, office_pages, select, stage, tier1_inputs


def manifest_row(kind, digest, *, review="no", filename="topic.pdf"):
    return {
        "sha256": digest * 64,
        "resource_type": kind,
        "review": review,
        "dest_path": f"CS/Example/{kind}/{filename}",
        "dup_check": "",
    }


def test_admission_keeps_books_and_assessments_out_of_teaching():
    assert classify(manifest_row("Notes", "a", review="yes")) == ("review", "")
    assert classify(manifest_row("Books", "b")) == ("internal_only", "internal_only")
    for kind in ("PYQ", "Tutorials", "Assignments"):
        assert classify(manifest_row(kind, "c")) == ("assessment", "")
    assert classify(manifest_row("Lecture_Slides", "d", filename="midterm.pdf")) == ("assessment", "")
    assert classify(manifest_row("Lab", "e")) == ("non_teaching", "")
    assert classify(manifest_row("Lecture_Slides", "f")) == ("candidate", "")


def test_notes_rise_for_every_eligible_course_and_prefer_best_source():
    candidates = [
        Candidate("a" * 64, "cs", "CSX01", "Lecture_Slides", {1: ("cs_gap",)}, {1: "Topic slides"}),
        Candidate("b" * 64, "cs", "CSX01", "Notes", {2: ("cs_gap",)}, {2: "Topic notes"}),
        Candidate("c" * 64, "me", "MEX01", "Notes", {3: ("me_gap",)}, {3: "More topic notes"}),
        Candidate("d" * 64, "me", "MEX02", "Notes", {1: ("full",)}, {1: "Already covered"}),
    ]
    selected = select(candidates, Counter(full=3))
    assert [candidate.sha256 for candidate in selected] == ["b" * 64, "c" * 64]
    before = Counter(CSX01=1, MEX01=0, MEX02=3)
    after = before + Counter(candidate.course for candidate in selected)
    assert all(after[c] > before[c] for c in {"CSX01", "MEX01"})
    assert after["MEX02"] == before["MEX02"]


def test_tier1_hook_only_admits_review_clear_assessments_with_existing_result(tmp_path):
    assessments = [manifest_row("PYQ", "a"), manifest_row("Tutorials", "b", review="yes"),
                   manifest_row("Notes", "c"), manifest_row("Assignments", "d")]
    for row in assessments[:-1]:
        source = Path(row["dest_path"])
        result = tmp_path / source.parent / source.stem / source.with_suffix(".md").name
        result.parent.mkdir(parents=True)
        result.write_text("fixture", encoding="utf-8")
    assert tier1_inputs(assessments, tmp_path) == [
        (assessments[0]["sha256"], Path("CS/Example/PYQ/topic/topic.md"))
    ]


def test_staging_preserves_existing_notes_and_creates_cover_edges(tmp_path):
    seed = tmp_path / "seed_data/kg/cs"
    seed.mkdir(parents=True)
    existing = {"id": "n_existing", "note_text": "Existing contents"}
    (seed / "kg_notes.json").write_text(json.dumps([existing]), encoding="utf-8")
    candidate = Candidate("a" * 64, "cs", "CSX01", "Notes",
                          {2: ("skill_topic",)}, {2: "A topic in the course"})
    stage(tmp_path, [candidate], [])
    stage(tmp_path, [candidate], [])
    notes = json.loads((seed / "kg_notes.json").read_text(encoding="utf-8"))
    assert len(notes) == 2 and notes[0] == existing
    assert notes[1]["sha256"] == candidate.sha256 and notes[1]["pages"] == [2]
    edges = json.loads((seed / "kg_edges.json").read_text(encoding="utf-8"))
    assert edges == [{"src": notes[1]["id"], "dst": "skill_topic", "type": "covers", "w": 0.99}]
    assert not (seed / "kg_questions.json").exists()


def test_office_extraction_recovers_slide_text_in_numeric_order(tmp_path):
    archive = tmp_path / "teaching.pptx"
    with ZipFile(archive, "w") as package:
        package.writestr("ppt/slides/slide10.xml", '<p xmlns="urn:fixture"><t>Second</t></p>')
        package.writestr("ppt/slides/slide1.xml", '<p xmlns="urn:fixture"><t>First</t></p>')
    assert list(office_pages(archive.read_bytes(), ".pptx")) == [(1, "First"), (2, "Second")]

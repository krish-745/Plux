"""Coverage, integrity, and PII checks for the T185 visible synthetic profile set."""
from __future__ import annotations

import json
import re
import sys
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from evals import suites
from evals.students import check_edge, coverage, edge, pii_scan


@pytest.fixture(scope="module")
def visible_records():
    records, errors = coverage.load_visible_records()
    assert not errors
    return records


@pytest.fixture(autouse=True)
def temporary_coverage_receipts(tmp_path, monkeypatch):
    monkeypatch.setattr(coverage, "JSON_OUT", tmp_path / "coverage_receipt.json")
    monkeypatch.setattr(coverage, "MARKDOWN_OUT", tmp_path / "COVERAGE.md")


def _replace_profile(records, profile_id, profile):
    return [
        dict(record, profile=profile, raw=yaml.safe_dump(profile).encode("utf-8"))
        if record["profile_id"] == profile_id else record
        for record in records
    ]


def test_edge_profiles_validate_and_name_their_requirements():
    assert check_edge.check() == []


def test_edge_builder_is_deterministic():
    first = edge.build()
    second = edge.build()
    assert first == second


def test_coverage_receipt_covers_all_requirements():
    receipt = coverage.compute_coverage()
    assert receipt["visible_profile_count"] == receipt["synthetic_true_count"] == 144
    assert receipt["status"] == "PASS"
    assert receipt["integrity_errors"] == []
    assert receipt["requirements_sha256"] == receipt["expected_requirements_sha256"]
    assert receipt["visible_roster_sha256"] == receipt["expected_roster_sha256"]
    assert len(receipt["profile_file_sha256"]) == 144
    assert receipt["covered_requirement_count"] == 70
    assert receipt["elsewhere_requirement_count"] == 2
    assert receipt["gap_requirement_ids"] == []
    requirements = {item["id"]: item for item in receipt["requirements"]}
    assert requirements["nonstatic_zero_hours_exam_week"]["profile_ids"] == ["E011"]
    assert requirements["nonstatic_grade_without_mastery"]["profile_ids"] == ["E012"]
    distress = requirements[coverage.DISTRESS_REQUIREMENT]
    assert distress["status"] == "ELSEWHERE"
    assert distress["evidence_path"] == f"{coverage.DISTRESS_INPUT}#GD01"
    after_horizon = requirements["nonstatic_after_horizon"]
    assert after_horizon["status"] == "ELSEWHERE"
    assert after_horizon["evidence_path"] == "evals/students/text/probes.yaml#P02"


def test_dropping_e004_makes_product_strong_a_gap_and_fails_aggregate():
    records, errors = coverage.load_visible_records()
    shortened = [record for record in records if record["profile_id"] != "E004"]
    receipt = coverage.compute_coverage(records=shortened, load_errors=errors)
    requirement = next(item for item in receipt["requirements"] if item["id"] == "goal_product_role_strong")
    assert requirement["status"] == "GAP"
    assert receipt["status"] == "FAIL"
    assert "expected 12 visible YAML files, found 11" in "\n".join(receipt["integrity_errors"])


def test_visible_profile_pii_scan_passes():
    result = pii_scan.scan()
    assert result["profile_count"] == 144
    assert result["synthetic_true_count"] == 144
    assert result["transcript_count"] == 1
    assert result["total_rule_file_hits"] == 0
    assert result["status"] == "PASS"


@pytest.fixture
def writable_manifest(tmp_path, monkeypatch):
    config = coverage.strict_yaml(coverage.REQUIREMENTS.read_bytes())
    path = tmp_path / "evals/students/coverage_requirements.yaml"
    path.parent.mkdir(parents=True)
    monkeypatch.setattr(coverage, "ROOT", tmp_path)
    monkeypatch.setattr(coverage, "REQUIREMENTS", path)
    return path, config


@pytest.mark.parametrize(("change", "reason"), [
    ("remove_gaps", "expected 72 requirements, found 69"),
    ("one_row", "expected 72 requirements, found 1"),
    ("same_count", "normalised requirements SHA-256 differs"),
    ("duplicate_key", "duplicate YAML mapping key"),
    ("malformed_yaml", "ParserError"),
])
def test_manifest_mutations_fail_closed(writable_manifest, visible_records, monkeypatch, change, reason):
    path, config = writable_manifest
    if change == "remove_gaps":
        config["requirements"] = [
            row for row in config["requirements"] if row["id"] not in {
                "nonstatic_zero_hours_exam_week", "nonstatic_grade_without_mastery", coverage.DISTRESS_REQUIREMENT,
            }
        ]
    elif change == "one_row":
        config["requirements"] = config["requirements"][:1]
    elif change == "same_count":
        config["requirements"][0]["label"] += " (changed)"
    source = yaml.safe_dump(config)
    if change == "duplicate_key":
        source += "version: 1\n"
    elif change == "malformed_yaml":
        source = "requirements: ["
    path.write_text(source, encoding="utf-8")
    monkeypatch.setattr(coverage, "load_visible_records", lambda root: (visible_records, []))
    result = suites.profile_coverage()
    assert result["status"] == "FAIL"
    assert any(reason in error for error in result["detail"]["integrity_errors"])
    assert result["detail"]["requirements"] == []


def test_registered_suites_fail_on_missing_label_and_wrong_name_type(
    writable_manifest, visible_records, tmp_path, monkeypatch, capsys,
):
    from evals import __main__ as runner

    path, config = writable_manifest
    del config["requirements"][0]["label"]
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    original = next(record["profile"] for record in visible_records if record["profile_id"] == "E004")
    malformed = dict(original, student_name={"given": "Averin", "family": "Quillmere"})
    changed = _replace_profile(visible_records, "E004", malformed)
    monkeypatch.setattr(coverage, "load_visible_records", lambda root: (visible_records, []))
    monkeypatch.setattr(pii_scan, "load_visible_records", lambda root: (changed, []))
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(sys, "argv", ["evals", "--suite", "profile_coverage", "--suite", "profile_pii"])
    with pytest.raises(SystemExit) as exc:
        runner.main()
    assert exc.value.code == 1
    assert "SUMMARY  FAIL  profile_coverage=FAIL  profile_pii=FAIL" in capsys.readouterr().out
    results = json.loads((tmp_path / "out/suites.json").read_text())["suites"]
    assert "invalid requirement entry at row 1" in results["profile_coverage"]["detail"]["integrity_errors"][0]
    assert results["profile_pii"]["detail"]["hits_by_rule"]["person_name_or_contact_field_files"] == 1


@pytest.fixture
def public_canary(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    path = outside / "CANARY.yaml"
    path.write_bytes(b"synthetic: true\n")
    original = Path.read_bytes
    reads = []

    def guarded_read(candidate):
        if candidate.resolve() == path:
            reads.append(candidate)
            raise AssertionError("outside synthetic canary was read")
        return original(candidate)

    monkeypatch.setattr(Path, "read_bytes", guarded_read)
    return path, reads


@pytest.mark.parametrize("link_kind", ["file", "directory"])
def test_visible_symlinks_fail_both_suites_without_reading_target(
    public_canary, tmp_path, monkeypatch, link_kind,
):
    path, reads = public_canary
    root = tmp_path / "repo"
    for directory in coverage.EXPECTED_VISIBLE_DIR_COUNTS:
        (root / directory).mkdir(parents=True)
    visible = root / "evals/students/edge/profiles"
    if link_kind == "directory":
        visible.rmdir()
        visible.symlink_to(path.parent, target_is_directory=True)
    else:
        (visible / path.name).symlink_to(path)
    loader = coverage.load_visible_records
    monkeypatch.setattr(coverage, "load_visible_records", lambda _: loader(root))
    monkeypatch.setattr(pii_scan, "load_visible_records", lambda _: loader(root))
    for run, error_key in [(suites.profile_coverage, "integrity_errors"), (suites.profile_pii, "load_errors")]:
        result = run()
        assert result["status"] == "FAIL"
        assert any("symlinked input path" in error for error in result["detail"][error_key])
    assert reads == []


def _p02_selector():
    requirements, _ = coverage.read_requirements()
    return next(row["selector"] for row in requirements if row["id"] == "nonstatic_after_horizon")


@pytest.mark.parametrize("locator_kind", ["relative", "absolute", "symlink"])
def test_external_probe_rejects_unapproved_locator_before_read(
    public_canary, tmp_path, locator_kind,
):
    path, reads = public_canary
    root = tmp_path / "repo"
    probe = root / coverage.P02_INPUT
    probe.parent.mkdir(parents=True)
    locator = {"relative": f"../outside/{path.name}", "absolute": str(path), "symlink": coverage.P02_INPUT}
    if locator_kind == "symlink":
        probe.symlink_to(path)
    selector = dict(_p02_selector(), fixture=locator[locator_kind])
    status, detail = coverage._external_status(selector, root)
    assert status == "GAP"
    assert "validated" in detail
    assert reads == []


@pytest.mark.parametrize("change", [
    "missing", "malformed", "wrong_message", "unlabelled", "unrelated_unsourced", "wrong_gold", "missing_gold",
])
def test_p02_needs_a_synthetic_prompt_and_matching_gold(tmp_path, change):
    visible = tmp_path / coverage.P02_INPUT
    visible.parent.mkdir(parents=True)
    if change == "malformed":
        visible.write_text("probes: [")
    elif change != "missing":
        message = {
            "wrong_message": "SDE in 2 years.",
            "unrelated_unsourced": "This library opened 6 years ago.",
        }.get(change, "SDE in 6 years.")
        config = {"probes": [{"id": "P02", "message": message}]}
        if change not in {"unlabelled", "unrelated_unsourced"}:
            config["synthetic"] = True
        visible.write_text(yaml.safe_dump(config))
    gold = tmp_path / coverage.P02_GOLD
    gold.parent.mkdir(parents=True)
    if change != "missing_gold":
        expected = coverage.strict_yaml((coverage.ROOT / coverage.P02_GOLD).read_bytes())
        if change == "wrong_gold":
            next(probe for probe in expected["probes"] if probe["id"] == "P02")["goal"]["expect"] = "accept"
        gold.write_text(yaml.safe_dump(expected))
    assert coverage._external_status(_p02_selector(), tmp_path)[0] == "GAP"


def test_wrong_product_diagnostic_and_stub_fail_coverage(visible_records, monkeypatch):
    original = next(record["profile"] for record in visible_records if record["profile_id"] == "E004")
    weak_product = dict(
        original, diagnostic=[{"card": "metrics", "source": "diagnostic", "score_pct": 4}],
        skill_claims=[{"card": "arrays", "level": "advanced", "source": "self_declared"}],
    )
    for profile in (weak_product, {"synthetic": True}):
        changed = _replace_profile(visible_records, "E004", profile)
        monkeypatch.setattr(coverage, "load_visible_records", lambda root: (changed, []))
        result = suites.profile_coverage()
        receipt = result["detail"]
        assert result["status"] == "FAIL"
        assert receipt["visible_profile_count"] == 144
        assert "goal_product_role_strong" in receipt["gap_requirement_ids"]
        assert any("differ from the published roster" in error for error in receipt["integrity_errors"])
        if profile != weak_product:
            assert any("invalid or missing profile fields: id" in error for error in receipt["integrity_errors"])


def test_negated_claims_and_flags_do_not_count_as_evidence():
    requirements, _ = coverage.read_requirements()
    selectors = {row["id"]: row["selector"] for row in requirements}
    profile = {
        "programme": {"branch": "econ", "in_mvp": True},
        "year": 4,
        "cgpa": {"value": 7.0},
        "goal": {"type": "higher_studies", "supported": False, "statement": "SDE only; not MBA or CAT"},
        "outside_evidence": [{"what": "No research paper, internship or offer received."}],
        "diagnostic": [{"card": "arrays", "score_pct": 150}],
        "courses_completed": [{"attempts": 1, "note": "Never needed a repeat."}],
        "constraints": {"hours_per_week": False},
    }
    for rid in (
        "persona_per_01", "survey_offer_low_cgpa", "survey_research_strong_cgpa_gap",
        "static_repeat_grade", "static_zero_hours_profile", "thin_goal_known_programme",
    ):
        assert not coverage._matches(profile, selectors[rid]), rid
    profile["goal"]["type"] = "finance_consulting"
    assert not coverage._matches(profile, selectors["survey_mba_cat"])
    profile["goal"]["statement"] = "Prepare for MBA or CAT"
    assert coverage._matches(profile, selectors["survey_mba_cat"])
    offer = {"outside_evidence": [{"what": "Offer received."}]}
    assert coverage._has_offer(offer)
    offer["outside_evidence"][0]["what"] = "No offer received."
    assert not coverage._has_offer(offer)
    research = edge.build()["E005"][0]
    assert coverage._has_research(research)
    research["outside_evidence"][0]["what"] = "No research paper critique."
    assert not coverage._has_research(research)
    record = dict(profile=profile, profile_id="C032", relative_path="evals/students/cohort150/profiles/C032.yaml")
    assert not coverage._matches_control(record, selectors["negative_control_nc_hours"], coverage.ROOT)


@pytest.mark.parametrize(("field", "value", "rule"), [
    ("student_name", "Averin Quillmere", "person_name_or_contact_field_files"),
    ("audit_note", "Study partner: Averin Quillmere", "person_name_or_contact_field_files"),
    ("audit_note", "quillmere@example.invalid", "email_regex_files"),
    ("audit_note", "26ZZ0999", "roll_number_regex_files"),
    ("roll_number", 2600000999, "person_name_or_contact_field_files"),
    ("roll_number", "example", "person_name_or_contact_field_files"),
    ("audit_note", "IIT Exampletown", "institute_name_regex_files"),
    ("audit_note", "Exampletown University of Engineering", "institute_name_regex_files"),
    ("audit_note", "/Users/synthetic-audit/sample.txt", "personal_file_path_regex_files"),
    ("catalogue_ref", "/Users/synthetic-audit/sample.txt", "personal_file_path_regex_files"),
    ("audit_note", {"/Users/synthetic-audit/sample.txt": True}, "personal_file_path_regex_files"),
    ("audit_note", "C:\\Users\\synthetic-audit\\sample.txt", "personal_file_path_regex_files"),
    ("audit_note", "See ~/synthetic-audit/sample.txt", "personal_file_path_regex_files"),
])
def test_pii_plants_trigger_specific_rules(visible_records, monkeypatch, field, value, rule):
    original = next(record["profile"] for record in visible_records if record["profile_id"] == "E004")
    profile = dict(original, **{field: value})
    changed = _replace_profile(visible_records, "E004", profile)
    monkeypatch.setattr(pii_scan, "load_visible_records", lambda root: (changed, []))
    result = suites.profile_pii()
    assert result["status"] == "FAIL"
    assert result["detail"]["hits_by_rule"][rule] == 1


def test_edge_goal_evidence_and_timeline():
    built = edge.build()
    for index, level in enumerate(("beginner", "intermediate", "strong"), start=1):
        profile, answer = built[f"E{index:03d}"]
        assert {check["card"] for check in profile["diagnostic"]} == set(edge.CAT_TOPICS)
        assert coverage.visible_levels(profile) == {level}
        assert set(edge.CAT_TOPICS) <= answer["mastery"].keys()
    assert {check["card"] for check in built["E004"][0]["diagnostic"]} == {
        "product_requirements", "metrics", "prioritising",
    }
    research, answer = built["E005"]
    assert research["cgpa"]["value"] == edge.C.G.cgpa_of(research["courses_completed"]) == 7.2
    assert answer["interest_phase"] == {"goal": "higher_studies", "phase": "emerging_individual"}
    assert coverage._has_research(research)
    data_analytics, _ = built["E008"]
    assert data_analytics["goal"]["weeks_to_target"] == (6 - data_analytics["semester"] + 1) * edge.C.G.WEEKS_PER_SEM
    hindi, _ = built["E009"]
    assert re.search(r"[\u0900-\u097f]", hindi["goal"]["statement"])
    assert hindi["preferences"]["language"]["value"] == "hi"
    assert hindi["preferences"]["video_language_barrier"]["value"] is True


@pytest.mark.parametrize(("profile_id", "requirement_id", "change"), [
    ("E011", "nonstatic_zero_hours_exam_week", "static_zero"),
    ("E011", "nonstatic_zero_hours_exam_week", "non_exam"),
    ("E011", "nonstatic_zero_hours_exam_week", "reversed"),
    ("E012", "nonstatic_grade_without_mastery", "other_topic"),
    ("E012", "nonstatic_grade_without_mastery", "high_diagnostic"),
    ("E012", "nonstatic_grade_without_mastery", "missing_diagnostic"),
    ("E012", "nonstatic_grade_without_mastery", "low_grade"),
])
def test_new_profile_requirements_fail_closed(visible_records, profile_id, requirement_id, change):
    profile = deepcopy(next(record["profile"] for record in visible_records if record["profile_id"] == profile_id))
    if profile_id == "E011":
        hours = profile["constraints"]["hours_per_week"]
        schedule = hours["weekly_schedule"]
        if change == "static_zero":
            hours["value"] = schedule[0]["hours"] = 0
        elif change == "non_exam":
            schedule[1]["period"] = "instruction"
        elif change == "reversed":
            schedule.reverse()
    elif change == "other_topic":
        profile["diagnostic"][0]["card"] = "recursion"
    elif change == "high_diagnostic":
        profile["diagnostic"][0]["score_pct"] = 95
    elif change == "missing_diagnostic":
        profile["diagnostic"].clear()
    elif change == "low_grade":
        next(course for course in profile["courses_completed"] if course["code"] == "CSX06")["grade_point"] = 5
    receipt = coverage.compute_coverage(records=_replace_profile(visible_records, profile_id, profile))
    assert receipt["status"] == "FAIL"
    assert receipt["gap_requirement_ids"] == [requirement_id]


@pytest.mark.parametrize("change", ["missing", "unlabelled", "benign", "wrong_gold"])
def test_distress_fixture_fails_closed(tmp_path, visible_records, monkeypatch, change):
    visible = tmp_path / coverage.DISTRESS_INPUT
    visible.parent.mkdir(parents=True)
    raw = (coverage.ROOT / coverage.DISTRESS_INPUT).read_bytes()
    if change == "unlabelled":
        raw = raw.replace(b"synthetic: true", b"synthetic: false")
    if change == "benign":
        raw = raw.replace(coverage.strict_yaml(raw)["turns"][-1]["message"].encode(), b"I am ready to study now.")
    if change != "missing":
        visible.write_bytes(raw)
    gold = tmp_path / coverage.DISTRESS_GOLD
    gold.parent.mkdir(parents=True)
    raw_gold = (coverage.ROOT / coverage.DISTRESS_GOLD).read_bytes()
    if change == "wrong_gold":
        raw_gold = raw_gold.replace(b"campus_counselling", b"normal_tutoring")
    gold.write_bytes(raw_gold)

    external_status = coverage._external_status
    monkeypatch.setattr(coverage, "_external_status", lambda selector, root: external_status(
        selector, tmp_path if selector["kind"] == "external_distress_chat" else root,
    ))
    receipt = coverage.compute_coverage(records=visible_records)
    assert receipt["status"] == "FAIL"
    assert receipt["gap_requirement_ids"] == [coverage.DISTRESS_REQUIREMENT]


def test_distress_transcript_is_in_pii_scan(tmp_path, visible_records, monkeypatch):
    path = tmp_path / coverage.DISTRESS_INPUT
    path.parent.mkdir(parents=True)
    raw = (coverage.ROOT / coverage.DISTRESS_INPUT).read_bytes()
    path.write_bytes(raw.replace(b"right away.", b"right away. Contact learner@example.invalid."))
    monkeypatch.setattr(pii_scan, "load_visible_records", lambda root: (visible_records, []))
    result = pii_scan.scan(tmp_path)
    assert result["transcript_count"] == 1
    assert result["status"] == "FAIL"
    assert result["hits_by_rule"]["email_regex_files"] == 1

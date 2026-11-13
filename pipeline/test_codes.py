import json
import pytest
import codes

# invented codes only: this file must not hold the institute's real ones
TAB = {"QQ2101": "QQX01", "ZZ1101": "ZZX01"}


def test_rewrite_ids_slugs_and_labels():
    s = '{"course_id": "QQ2101", "module": "QQ2101_M3", "id": "q_qq2101_ese2014_abc123", "label": "QQ2101 notes"}'
    assert codes.rewrite(s, TAB) == '{"course_id": "QQX01", "module": "QQX01_M3", "id": "q_qqx01_ese2014_abc123", "label": "QQX01 notes"}'


def test_rewrite_leaves_hashes_longer_numbers_and_aliases():
    s = "src_zz1101ab9f QQ21015 XQQ2101 QQX01"
    assert codes.rewrite(s, TAB) == s


def test_alias_and_real_round_trip(monkeypatch):
    monkeypatch.setattr(codes, "table", lambda: TAB)
    assert codes.to_alias("notes_QQ2101_r1 q_qq2101_x") == "notes_QQX01_r1 q_qqx01_x"
    assert codes.to_alias(codes.to_alias("QQ2101")) == "QQX01"  # idempotent
    assert codes.to_real("QQX01_M2") == "QQ2101_M2"


def test_anonymize_renames_files(tmp_path):
    (tmp_path / "kg" / "cse" / "courses").mkdir(parents=True)
    (tmp_path / "kg" / "cse" / "courses" / "QQ2101.json").write_text('{"course_id": "QQ2101"}', encoding="utf-8")
    assert codes.anonymize(tmp_path, TAB) == []
    assert json.loads((tmp_path / "kg" / "cse" / "courses" / "QQX01.json").read_text(encoding="utf-8")) == {"course_id": "QQX01"}


def test_main_refuses_working_repo():
    with pytest.raises(SystemExit):
        codes.main(codes.REPO)


def test_append_takes_next_free_alias_and_never_moves_old_ones(tmp_path, monkeypatch):
    f = tmp_path / "aliases.json"
    f.write_text(json.dumps({"QQ2101": "QQX01", "QQ2103": "QQX03"}), encoding="utf-8")
    monkeypatch.setattr(codes, "ALIASES", f)
    codes.table.cache_clear()
    try:
        tab = codes.append(["QQ2102", "QQ2101", "QQ2104"])
    finally:
        codes.table.cache_clear()
    assert tab == {"QQ2101": "QQX01", "QQ2103": "QQX03", "QQ2102": "QQX02", "QQ2104": "QQX04"}
    assert json.loads(f.read_text(encoding="utf-8")) == tab

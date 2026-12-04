import pytest

from kg import course_facts
from kg.course_guard import unknown_codes


def test_known_catalogue_codes_are_allowed():
    assert unknown_codes("Consider CSX06, CSX39_AIDS, and x_react_native_docs_react_native_website.") == []


@pytest.mark.parametrize("code", ["ZZ999", "ZZX99_AIDS", "des_x_test_unlisted_course"])
def test_unlisted_course_like_codes_are_reported(code):
    assert unknown_codes(f"Consider CSX06 and ({code}).") == [code]


def test_synthetic_alias_is_allowed(monkeypatch):
    assert unknown_codes("Consider ZZ999.") == ["ZZ999"]
    monkeypatch.setattr(course_facts, "_local_aliases", lambda: {"ZZ999": "CSX06"})
    assert unknown_codes("Consider ZZ999.") == []


def test_plain_words_and_numbers_are_not_courses():
    assert unknown_codes("Take 12 credits in term 3. CPI is 7.5.") == []

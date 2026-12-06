"""To-do titles read like a person wrote them: a verb and the resource's real title or topic, no trailing dot, no
file-ish name."""

from __future__ import annotations

import os
import re

import psycopg
import pytest

from prototype.api.source_material import human_title

FILEISH = re.compile(r"(\.(pdf|pptx?|docx?|mp4|ipynb|html?|txt|md)\b|_|^[a-z]+[A-Z]\w*$)")


def test_human_title_cleans_names_and_adds_the_topic_when_needed():
    assert human_title("Lecture 6.", "Matrix multiplication") == "Lecture 6, Matrix multiplication"
    assert human_title("Class Five.", "Picking a segment") == "Class Five, Picking a segment"
    assert human_title("UserOnboarding.pdf", "Onboarding") == "User Onboarding"
    assert human_title("intro_to_sql.ipynb", "Joins") == "Intro to sql"
    assert human_title("keyboard", "Keyboard navigation") == "Keyboard navigation"
    assert human_title("README", "Design tokens") == "README, Design tokens"
    assert human_title("Making your service accessible: an introduction", "Alt text") == \
        "Making your service accessible: an introduction"


@pytest.fixture(scope="module")
def steps():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as c:
            if not c.execute("SELECT to_regclass('kg_courses')").fetchone()[0]:
                pytest.skip("the test database has no graph yet")
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    from prototype.api import source_material

    skills = sorted(source_material._skill_resources())[:600]
    out = [s for sk in skills for s in source_material.outside_steps(sk, ("short_video",))]
    out += [s for sk in skills for s in source_material.outside_steps(sk, ("reading",))]
    assert out
    return out


def test_no_todo_title_ends_in_a_dot_or_looks_like_a_file(steps):
    for s in steps:
        for text in (s["title"], s["action"]):
            assert not text.endswith("."), text
            assert not FILEISH.search(s["title"]), s["title"]
        assert re.match(r"(Watch|Read|Practise): ", s["action"]), s["action"]

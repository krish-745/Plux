"""Read-only admin views behind the Catalogue, question bank and Eval lab tabs."""

import pytest


@pytest.fixture(scope="module")
def base(client):
    return client


def test_catalogue_summary_counts(base):
    body = base.get("/api/admin/lab/catalogue/summary").json()
    assert body["courses"] >= 0
    assert body["questions"] == sum(body["by_trust"].values())
    assert body["needs_figure"] <= body["questions"]


def test_catalogue_courses_are_paged(base):
    body = base.get("/api/admin/lab/catalogue/courses", params={"limit": 5}).json()
    assert len(body["rows"]) <= 5 and body["total"] >= len(body["rows"])
    codes = [r["code"] for r in body["rows"]]
    assert codes == sorted(codes)


def test_catalogue_questions_filter_by_trust(base):
    body = base.get("/api/admin/lab/catalogue/questions", params={"trust": "proposed", "limit": 10}).json()
    assert all(r["trust"] == "proposed" for r in body["rows"])
    assert base.get("/api/admin/lab/catalogue/questions", params={"trust": "nope"}).status_code == 422
    figs = base.get("/api/admin/lab/catalogue/questions", params={"figures_only": True, "limit": 10}).json()
    assert all(r["needs_figure"] for r in figs["rows"])


def test_eval_bars_read_the_recorded_runs(base):
    body = base.get("/api/admin/lab/eval-bars").json()
    ids = {b["id"] for b in body["bars"]}
    assert "lever:fewer_hours" in ids
    assert all(b["status"] for b in body["bars"])

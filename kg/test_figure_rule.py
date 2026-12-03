"""R-039 figure rule (T105, T203 section 2): a figure-dependent question serves only with a person-checked image."""
import json
from unittest.mock import MagicMock

import load_pg


def _evidence(tmp_path, rows, files=()):
    folder = tmp_path / "figures"
    folder.mkdir()
    for name in files:
        (folder / name).write_bytes(b"png")
    path = tmp_path / "figure_images.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path, folder


def test_shipped_evidence_file_is_empty_until_a_person_checks_images():
    assert json.loads(load_pg.FIGURE_IMAGES.read_text(encoding="utf-8")) == {}
    assert load_pg.checked_figures() == {}


def test_only_a_named_checker_and_an_existing_image_count(tmp_path):
    path, folder = _evidence(tmp_path, {
        "ok": {"image": "a.png", "checked_by": "tech-pm"},
        "no_checker": {"image": "a.png", "checked_by": " "},
        "no_file": {"image": "missing.png", "checked_by": "tech-pm"},
        "description_only": {"description": "Figure: a beam", "checked_by": "tech-pm"},
        "escape": {"image": "../figure_images.json", "checked_by": "tech-pm"},
    }, files=["a.png"])
    assert load_pg.checked_figures(path, folder) == {"ok": "a.png"}


def test_stamp_hides_every_figure_question_until_its_image_is_checked(monkeypatch):
    import release

    figure = next(q["id"] for g in load_pg.SEED_ORDER for q, fails, *_ in release.judge(g)
                  if "needs_figure" in fails and q["id"] not in release.serving_quarantine())

    def hidden(checked):
        monkeypatch.setattr(load_pg, "checked_figures", lambda: checked)
        conn = MagicMock()
        load_pg.stamp(conn, load_pg.SEED_ORDER)
        rows = conn.cursor.return_value.__enter__.return_value.executemany.call_args.args[1]
        return next(r for r in rows if r[6] == figure)

    row = hidden({})
    assert row[1] is True and row[4] is None and row[5] is False
    row = hidden({figure: "x.png"})
    assert row[1] is False and row[4] == "x.png" and row[5] is True

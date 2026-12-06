"""Review page: blinding, validation, sealed held-out, and a merge that scores. Synthetic data only."""
from __future__ import annotations

import csv
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from evals.labels import agreement
from evals.labels.review import server as review
from evals.labels.schema import VERSION, opaque

ROSTER = ["tech-pm", "product-lead"]


def _pack(tmp, split="tune", n=4):
    batch = opaque("lb", ["b", split])
    items = [{"schema_version": VERSION, "set_id": "T145", "type": "side_question", "batch_id": batch, "split": split,
              "rubric_version": "t145-pilot-v1", "item_id": opaque("lp", [split, i]), "shuffle_seed": 1, "pilot": True,
              "blinded_content": {"prompt": f"question {split} {i}", "reply": f"reply {i}"}} for i in range(n)]
    folder = tmp / "packs" / split
    folder.mkdir(parents=True)
    (folder / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in items), encoding="utf-8")
    meta = {k: items[0][k] for k in ("schema_version", "set_id", "type", "batch_id", "split", "rubric_version",
                                     "shuffle_seed", "pilot")}
    (folder / "batches.jsonl").write_text(json.dumps({**meta, "item_ids": [r["item_id"] for r in items],
                                                      "rater_handles": []}) + "\n", encoding="utf-8")
    return items


def _sheet(tmp):
    rows = [{"release_sha": "0" * 40, "programme": "CSE", "from_skill": f"s{i}", "to_skill": f"t{i}",
             "label": "", "label_b": "", "note": ""} for i in range(3)]
    path = tmp / "edges.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


@pytest.fixture
def setup(tmp_path):
    _pack(tmp_path)
    _pack(tmp_path, "held-out", 2)
    _sheet(tmp_path)
    choices = [{"value": "pass", "text": "Pass", "key": "1"}, {"value": "fail", "text": "Fail", "key": "2"}]
    config = {"roster": ROSTER, "sets": [
        {"id": "pilot", "title": "p", "task": "T145", "kind": "pack", "set_id": "T145", "items": "packs/tune/items.jsonl",
         "batches": "packs/tune/batches.jsonl", "ratings_out": "packs/tune/ratings.jsonl", "question": "q", "choices": choices},
        {"id": "sealed", "title": "s", "task": "T145", "kind": "pack", "split": "held-out", "set_id": "T145",
         "items": "packs/held-out/items.jsonl", "batches": "packs/held-out/batches.jsonl",
         "ratings_out": "packs/sealed/held-out.ratings.jsonl", "store": "packs/sealed/review", "question": "q",
         "choices": choices},
        {"id": "edges", "title": "e", "task": "T123", "kind": "edge", "sheet": "edges.csv", "question": "q",
         "choices": [{"value": "y", "text": "Y", "key": "1"}, {"value": "n", "text": "N", "key": "2"}]}]}
    return tmp_path, config


def test_each_rater_sees_only_their_own_labels(setup):
    repo, config = setup
    a, b = review.App(config, "tech-pm", repo), review.App(config, "product-lead", repo)
    key = a.listing("pilot")["items"][0]["key"]
    a.rate({"set": "pilot", "key": key, "label": "pass", "note": "clear"})
    assert a.listing("pilot")["items"][0]["label"] == "pass"
    assert b.listing("pilot")["items"][0] == {**b.listing("pilot")["items"][0], "label": "", "note": ""}
    assert (repo / "evals/labels/ratings/pilot/tech-pm.jsonl").exists()
    assert not (repo / "evals/labels/ratings/pilot/product-lead.jsonl").exists()


def test_bad_labels_notes_and_raters_are_refused(setup):
    repo, config = setup
    app = review.App(config, "tech-pm", repo)
    key = app.listing("pilot")["items"][0]["key"]
    with pytest.raises(ValueError):
        app.rate({"set": "pilot", "key": key, "label": "maybe"})
    with pytest.raises(ValueError):
        app.rate({"set": "pilot", "key": key, "label": "pass", "note": "mail me at someone@example.com"})
    with pytest.raises(ValueError):
        app.rate({"set": "pilot", "key": "lp-unknown", "label": "pass"})
    with pytest.raises(ValueError):
        review.App(config, "tech-3", repo)


def test_undo_clears_and_held_out_stays_sealed(setup):
    repo, config = setup
    app = review.App(config, "tech-pm", repo)
    key = app.listing("sealed")["items"][0]["key"]
    app.rate({"set": "sealed", "key": key, "label": "fail"})
    assert (repo / "packs/sealed/review/sealed/tech-pm.jsonl").exists()
    assert not (repo / "evals/labels/ratings/sealed").exists()
    app.rate({"set": "sealed", "key": key, "label": ""})
    assert app.listing("sealed")["items"][0]["label"] == ""


def test_merge_scores_and_keeps_sheet_rows(setup):
    repo, config = setup
    a, b = review.App(config, "tech-pm", repo), review.App(config, "product-lead", repo)
    for n, item in enumerate(a.listing("pilot")["items"]):
        a.rate({"set": "pilot", "key": item["key"], "label": "pass" if n % 2 else "fail"})
        b.rate({"set": "pilot", "key": item["key"], "label": "pass" if n % 2 else "fail"})
    edges = a.listing("edges")["items"]
    a.rate({"set": "edges", "key": edges[0]["key"], "label": "y", "note": "core idea"})
    b.rate({"set": "edges", "key": edges[0]["key"], "label": "n"})
    before = list(csv.DictReader((repo / "edges.csv").open(encoding="utf-8")))
    review.merge(config, repo)
    after = list(csv.DictReader((repo / "edges.csv").open(encoding="utf-8")))
    fixed = ("release_sha", "programme", "from_skill", "to_skill")
    assert [[r[k] for k in fixed] for r in before] == [[r[k] for k in fixed] for r in after]
    assert (after[0]["label"], after[0]["label_b"], after[0]["note"]) == ("y", "n", "tech-pm: core idea")
    batches = [json.loads(line) for line in (repo / "packs/tune/batches.jsonl").read_text().splitlines()]
    assert batches[0]["rater_handles"] == ROSTER
    ratings = [json.loads(line) for line in (repo / "packs/tune/ratings.jsonl").read_text().splitlines()]
    result = agreement.score_rows(ratings, batches=batches, minimum_items=4)
    assert "SCORED" in json.dumps(result)


def test_server_is_local_and_needs_the_page_token(setup):
    repo, config = setup
    app = review.App(config, "tech-pm", repo)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), review.handler(app))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_port}"
    try:
        page = urllib.request.urlopen(base + "/").read().decode()
        assert app.token in page and "https://" not in page and "http://" not in page
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/api/session")
        req = urllib.request.Request(base + "/api/session", headers={"X-Review-Token": app.token})
        assert json.loads(urllib.request.urlopen(req).read())["rater"] == "tech-pm"
    finally:
        httpd.shutdown()


def test_image_route_only_serves_crops_from_the_set_folder(tmp_path):
    from evals.labels.review.sources import image_bytes
    entry = {"id": "fig", "kind": "figures", "ref": "HEAD", "images_dir": "figures/crops"}
    for bad in ("../secrets.png", "figures/crops/../../.env", "seed/course.csv", "figures/crops/x.txt"):
        with pytest.raises(ValueError):
            image_bytes(tmp_path, entry, bad)
    with pytest.raises(ValueError):
        image_bytes(tmp_path, {**entry, "ref": None}, "figures/crops/a.png")


def test_t303_set_counts_orders_and_exports(tmp_path):
    import subprocess, json
    from evals.t303 import export
    bank = {"seed_data/kg/me/kg_questions.json": [
        {"id": "s", "kind": "stem", "source": None, "format": None, "question_text": "stem", "stem_id": None},
        {"id": "q1", "kind": "question", "source": "pyq", "format": "numeric", "question_text": "See the figure. Find x.", "stem_id": "s"},
        {"id": "q2", "kind": "question", "source": "generated", "format": "numeric", "question_text": "y?", "stem_id": None}],
        "seed_data/kg/me/kg_answers.json": [{"question_id": "q2", "answer": "4", "solution": "4"}],
        "seed_data/kg/me/kg_answer_grading.json": [{"question_id": "q2", "checked_by": "code"}],
        "seed_data/kg/me/kg_courses.json": [{"id": "C1", "name": "Course", "course_code": "C1", "course_type": "Core", "programmes": ["me"]}],
        "seed_data/kg/me/kg_skills.json": [{"id": "sk", "course_id": "C1"}],
        "seed_data/kg/me/kg_edges.json": [{"src": "q1", "dst": "sk", "type": "tests", "w": 1}, {"src": "q2", "dst": "sk", "type": "tests", "w": 1}]}
    for path, rows in bank.items():
        f = tmp_path / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(rows), encoding="utf-8")
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    git("init", "-q"); git("add", "."); git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"); git("branch", "-M", "v2")
    entry = {"id": "t303-keys", "kind": "t303", "ref": "v2", "correction": True,
             "choices": [{"value": v, "text": v, "key": v} for v in "123"]}
    items = review.load_items(entry, tmp_path)
    assert [i["key"] for i in items] == ["q1"]            # only the unchecked question, not the stem or checked one
    view = items[0]["view"]
    assert view["flagged"] and view["needs_fix"] and view["group"] == "me/C1"
    assert any(f[0] == "Figure or table?" for f in view["fields"])
    review.save_label(entry, "tech-pm", items[0], "2", "wrong", tmp_path, fix="x = 3")
    row = review.read_store(review.store_path(entry, "tech-pm", tmp_path))["q1"]
    assert row["corrected_key"] == "x = 3"
    with pytest.raises(ValueError):
        review.save_label(entry, "tech-pm", items[0], "2", "see me at a@b.com", tmp_path)
    out = export.read_verdicts(review.store_path(entry, "tech-pm", tmp_path))
    assert out == [{"question_id": "q1", "verdict": "wrong", "checked_by": "tech-pm (human)", "note": "wrong", "corrected_key": "x = 3"}]

"""Live uploads, phase B without a database (docs/architecture/live-ingest-test-plan.md): readers, gates, vote, list,
tag checks, model-call rules. The provider is faked at its boundary (litellm.completion / litellm.embedding)."""
import io
import json
import threading
import types

import numpy as np
import pytest

from kb.ingest import locate, model, read, tag, text, write
from kb.ingest.tags import grams


# ---------- a fake provider at the litellm boundary ----------

class HTTPError(Exception):
    def __init__(self, status, retry_after=None):
        super().__init__(f"HTTP {status}")
        self.status_code = status
        self.response = types.SimpleNamespace(headers={"retry-after": retry_after} if retry_after is not None else {})


def chat_response(text):
    return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))],
                                 usage=types.SimpleNamespace(prompt_tokens=10, completion_tokens=5))


@pytest.fixture
def provider(monkeypatch):
    """calls: kwargs of every chat call; answers: a list of texts or exceptions, used in order (the last repeats)."""
    import litellm
    state = {"calls": [], "answers": ["ok"], "sleeps": []}

    def completion(**kw):
        state["calls"].append(kw)
        a = state["answers"][min(len(state["calls"]) - 1, len(state["answers"]) - 1)]
        if isinstance(a, Exception):
            raise a
        return chat_response(a(kw) if callable(a) else a)
    monkeypatch.setattr(litellm, "completion", completion)
    monkeypatch.setattr(model, "sleep", lambda s: state["sleeps"].append(s))
    monkeypatch.setenv("LLM_MODEL", "fake/model")
    return state


# ---------- B4: model calls ----------

def test_every_chat_call_is_bounded_by_us(provider):
    model.complete([{"role": "user", "content": "x"}])
    kw = provider["calls"][0]
    assert kw["max_retries"] == 0 and kw["timeout"] == 300 and kw["temperature"] == 0


@pytest.mark.parametrize("answers, calls, sleeps", [
    ([HTTPError(503), HTTPError(503), "ok"], 3, [2, 4]),
    ([HTTPError(408), "ok"], 2, [2]),
    ([HTTPError(429, "2"), "ok"], 2, [2.0]),
    ([HTTPError(429), "ok"], 2, [2]),            # missing Retry-After: backoff
    ([HTTPError(429, "soon"), "ok"], 2, [2]),    # malformed: backoff
    ([HTTPError(429, "0"), "ok"], 2, [0.0]),     # 0 means now, not "missing"
    ([HTTPError(429, "300"), "ok"], 2, [60.0]),  # capped
])
def test_retries_and_waits(provider, answers, calls, sleeps):
    provider["answers"] = answers
    assert model.complete([{"role": "user", "content": "x"}])["text"] == "ok"
    assert len(provider["calls"]) == calls and provider["sleeps"] == sleeps


def test_three_failures_raise_and_a_400_is_not_retried(provider):
    provider["answers"] = [HTTPError(503)]
    with pytest.raises(HTTPError):
        model.complete([{"role": "user", "content": "x"}])
    assert len(provider["calls"]) == 3
    provider["calls"].clear()
    provider["answers"] = [HTTPError(400)]
    with pytest.raises(HTTPError):
        model.complete([{"role": "user", "content": "x"}])
    assert len(provider["calls"]) == 1


@pytest.mark.parametrize("status", [401, 403])
def test_auth_errors_are_config_errors_not_retried(provider, status):
    provider["answers"] = [HTTPError(status)]
    with pytest.raises(model.ConfigError):
        model.complete([{"role": "user", "content": "x"}])
    assert len(provider["calls"]) == 1


def test_no_model_set_is_a_config_error(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    with pytest.raises(model.ConfigError):
        model.complete([{"role": "user", "content": "x"}])


def test_embedder_is_bounded_and_retried(monkeypatch):
    import litellm
    calls = []

    def embedding(**kw):
        calls.append(kw)
        if len(calls) == 1:
            raise HTTPError(503)
        return types.SimpleNamespace(data=[{"embedding": [1.0, 0.0]} for _ in kw["input"]], usage=None)
    monkeypatch.setattr(litellm, "embedding", embedding)
    monkeypatch.setattr(model, "sleep", lambda s: None)
    monkeypatch.setenv("EMBEDDING_MODEL", "fake/emb")
    assert model.embedder()(["a", "b"]) == [[1.0, 0.0], [1.0, 0.0]]
    assert len(calls) == 2 and all(c["max_retries"] == 0 and c["timeout"] == 300 for c in calls)


def test_cache_without_a_database_calls_each_time(provider):
    assert model.cached(None, "k", "v1", "p", lambda: {"text": "a"}) == {"text": "a"}


def test_cached_many_keeps_order_runs_identical_inputs_once_and_raises_after_all(monkeypatch):
    seen, lock = [], threading.Lock()

    def call(p):
        with lock:
            seen.append(p)
        if p == "bad":
            raise HTTPError(503)
        return {"text": p.upper()}
    assert model.cached_many(None, "k", "v", ["a", "b", "a", "c"], call) == [{"text": t} for t in "ABAC"]
    assert sorted(seen) == ["a", "b", "c"]
    seen.clear()
    with pytest.raises(HTTPError):
        model.cached_many(None, "k", "v", ["a", "bad", "c", "d"], call)
    assert sorted(seen) == ["a", "bad", "c", "d"]  # every other call still ran


# ---------- B2: read ----------

def _pdf(pages, size=(612, 792)):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument.new()
    for _ in range(pages):
        doc.new_page(*size)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _png(w, h):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), "white").save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def ocr(monkeypatch):
    """The vision call faked: records the size of every page image sent, answers 'page text'."""
    sent = []

    def fake(conn, pngs, workers=4):
        from PIL import Image
        sent.extend(Image.open(io.BytesIO(p)).size for p in pngs)
        return [{"text": f"# Page\npage text {i}", "secs": 1, "in": 1, "out": 1} for i, _ in enumerate(pngs)]
    monkeypatch.setattr(read, "ocr_pages", fake)
    return sent


def test_pdf_40_pages_read_41_refused_without_calls(ocr):
    md, n, stats = read.read(None, _pdf(40), "a.PDF")
    assert n == 40 and stats["pages_read_by_model"] == 40 and len(ocr) == 40
    ocr.clear()
    with pytest.raises(read.Unreadable, match="41 pages"):
        read.read(None, _pdf(41), "b.pdf")
    assert ocr == []


def test_huge_pages_and_images_are_scaled_to_4000px(ocr):
    read.read(None, _pdf(1, (14400, 14400)), "big.pdf")  # 200 x 200 inches
    read.read(None, _png(6000, 3000), "big.png")
    assert max(ocr[0]) <= 4000 and max(ocr[1]) == 4000


def test_an_image_over_the_pixel_limit_is_refused_undecoded(ocr):
    with pytest.raises(read.Unreadable, match="pixels"):
        read.read(None, _png(9000, 9000), "bomb.png")
    assert ocr == []


@pytest.mark.parametrize("data, name, match", [
    (b"", "e.pdf", "could not be opened"),
    (b"%PDF-1.4 broken", "c.pdf", "could not be opened"),
    (b"\x89PNG broken", "c.png", "could not be opened"),
    (_pdf(1), "renamed.docx", "could not be opened"),
    (b"x", "noext", "can't read this"),
    (b"x", "old.doc", "can't read .doc"),
])
def test_damaged_and_unsupported_files_fail_with_the_readers_message(ocr, data, name, match):
    with pytest.raises(read.Unreadable, match=match):
        read.read(None, data, name)
    assert ocr == []


def test_trailing_spaces_and_double_dots_in_names():
    assert read.extension("notes.pdf ") == ".pdf" and read.extension("a..md") == ".md" and read.extension("x.") == ""


def test_markdown_pages_count_distinct_markers_and_reject_page_zero():
    md, n, _ = read.read(None, b"preamble\n<!-- page 9 -->\n# T\nbody text", "a.md")
    assert n == 1 and "preamble" not in md
    assert [p["pages"] for p in text.split_notes(text.pages_of(text.clean(md)))] == [[9]]
    _, n, _ = read.read(None, b"<!-- page 1 -->\na\n<!-- page 1 -->\nb\n<!-- page 3 -->\nc", "r.md")
    assert n == 2
    with pytest.raises(read.Unreadable, match="start at 1"):
        read.read(None, b"<!-- page 0 -->\na", "z.md")
    many = "".join(f"<!-- page {i} -->\nx\n" for i in range(1, 42)).encode()
    with pytest.raises(read.Unreadable, match="41 pages"):
        read.read(None, many, "m.md")


def test_text_size_cap_and_nul_and_encodings():
    with pytest.raises(read.Unreadable, match="characters"):
        read.read(None, b"a" * (read.MAX_CHARS + 1), "big.txt")
    md, _, _ = read.read(None, b"# T\nab\x00cd", "nul.md")
    assert "\x00" not in md and "abcd" in md
    md, _, _ = read.read(None, "café".encode("latin-1"), "l1.txt")
    assert "caf" in md  # decoded with a replacement character, not refused
    md, _, _ = read.read(None, "naïve".encode("utf-16"), "u16.txt")
    assert "\x00" not in md


def test_pptx_and_docx_are_read_locally_with_tables():
    from docx import Document
    from pptx import Presentation
    from pptx.util import Inches
    p = Presentation()
    for i in range(3):
        s = p.slides.add_slide(p.slide_layouts[5])
        s.shapes.title.text = f"Slide {i}"
    p.slides[0].shapes.add_table(1, 2, Inches(1), Inches(2), Inches(4), Inches(1)).table.cell(0, 1).text = "cell text"
    buf = io.BytesIO()
    p.save(buf)
    md, n, stats = read.read(None, buf.getvalue(), "deck.pptx")
    assert n == 3 and "cell text" in md and stats["pages_read_by_model"] == 0
    d = Document()
    d.add_heading("Heading one", 1)
    d.add_paragraph("para")
    d.add_table(1, 1).cell(0, 0).text = "doc cell"
    buf = io.BytesIO()
    d.save(buf)
    md, n, _ = read.read(None, buf.getvalue(), "doc.docx")
    assert n == 1 and "Heading one" in md and "doc cell" in md


def test_pptx_41_slides_refused():
    from pptx import Presentation
    p = Presentation()
    for _ in range(41):
        p.slides.add_slide(p.slide_layouts[6])
    buf = io.BytesIO()
    p.save(buf)
    with pytest.raises(read.Unreadable, match="41 slides"):
        read.read(None, buf.getvalue(), "big.pptx")


def test_a_long_docx_is_refused_by_the_character_cap():
    from docx import Document
    d = Document()
    for _ in range(read.MAX_CHARS // 1000 + 2):
        d.add_paragraph("x" * 1000)
    buf = io.BytesIO()
    d.save(buf)
    with pytest.raises(read.Unreadable, match="characters"):
        read.read(None, buf.getvalue(), "long.docx")


def test_chunking_stays_the_offline_chunking():
    """Accepted behaviour, shared with pipeline/chunk.py: a heading-free page over 600 words stays one piece; a page
    with a new heading after more than 40 words starts a new piece."""
    big = " ".join(["word"] * 601)
    assert len(text.split_notes([(1, big)])) == 1
    a = "# A\n" + " ".join(["w"] * 41)
    assert len(text.split_notes([(1, a), (2, "# B\nnext")])) == 2
    short = "# A\n" + " ".join(["w"] * 30)
    assert len(text.split_notes([(1, short), (2, "# B\nnext")])) == 1


# ---------- B3: clean ----------

def test_planted_personal_details_go_and_the_teaching_text_stays():
    md = ("{0}" + "-" * 48 + "\nName: Fakename Fakesurname\nRoll No: 2201CS99\nWrite to fake.person@example.com.\n"
          "Dr. Fakename Fakesurname explains it.\nA binary heap keeps the smallest key at the root.\n")
    out = text.clean(md)
    for planted in ("Fakename", "2201CS99", "fake.person@example.com"):
        assert planted not in out
    assert "A binary heap keeps the smallest key at the root." in out


# ---------- B5: gates, vote, list ----------

def _words(n):
    return " ".join(f"w{i}" for i in range(n))


def test_containment_judges_pieces_by_alphanumeric_tokens():
    assert grams(_words(24))[1] == 24 and grams("a-b c_d")[1] == 4  # tokens, not split() words


def test_off_topic_boundary_with_python_floats():
    assert not locate.off_topic([(["s"], [0.45])])
    assert locate.off_topic([(["s"], [0.4499])])
    assert locate.off_topic([])


def _index(ids, vecs, courses=None):
    m = np.array(vecs, dtype=np.float32)
    return {"ids": ids, "mat": m / np.linalg.norm(m, axis=1, keepdims=True), "courses": courses or {}}


@pytest.mark.parametrize("n", [1, 19, 20, 21])
def test_nearest_on_small_indexes(n):
    ids = [f"s{i:02d}" for i in range(n)]
    index = _index(ids, [[1.0, 0.0]] * n)  # all tied
    out = locate.nearest(index, np.array([[1.0, 0.0]], dtype=np.float32))
    assert out[0][0] == ids[:min(n, 20)]  # exactly m results, ties by id


def test_vote_10th_voter_counts_11th_not_ties_by_id_and_two_courses():
    near = [([f"s{i}" for i in range(11)], [1.0] * 11)]
    courses = {f"s{i}": {"A"} for i in range(10)}
    courses["s10"] = {"B"}
    assert [c for c, _ in locate.vote({"courses": courses}, near)] == ["A"]
    tie = {"x": {"B", "A"}}
    assert [c for c, _ in locate.vote({"courses": tie}, [(["x"], [1.0])])] == ["A", "B"]


def test_shortlist_order_each_skill_once_real_topics_and_others_last():
    index = {"of_course": {"C1": ["a", "b"], "C2": ["b", "c"]}, "topic": {"a": "t1", "b": "t1", "c": "t2"},
             "topic_name": {"t1": "Topic one", "t2": "Topic two"}, "course_name": {"C1": "Course one", "C2": "Course two"},
             "name": {"a": "A", "b": "B", "c": "C", "z": "Z"}}
    lst, leaves = locate.shortlist(index, ["C2", "C1"], [(["z", "a"], [0.9, 0.8])])
    lines = lst.splitlines()
    assert lines[0] == "## Course two" and lines.index("## Course one") > lines.index("c | C")
    assert sum(line.startswith("b |") for line in lines) == 1
    assert lines[-2:] == ["## Other close skills (from any course)", "z | Z"]
    assert leaves == {"a", "b", "c", "z"}


# ---------- B6: tag ----------

PIECES = [{"pid": f"n{i}", "words": 100, "pages": [i], "title": f"t{i}", "text": f"text {i}"} for i in (1, 2, 3)]


def _line(pids, covers=None, **kw):
    return json.dumps({"sha": "abc", "pids": pids, "title": "T", "covers": covers if covers is not None
                       else [{"skill": "x", "w": 0.8}], "junk": False, "missing": None, **kw})


GOOD = "\n".join(_line([f"n{i}"]) for i in (1, 2, 3))


@pytest.mark.parametrize("bad", [
    "\n".join(_line([f"n{i}"]) for i in (1, 2)),                                   # missing pid
    "\n".join(_line([f"n{i}"]) for i in (2, 1, 3)),                                # out of order
    "\n".join(_line([p]) for p in ("n1", "n1", "n2", "n3")),                       # duplicate
    _line(["n1", "n3"]) + "\n" + _line(["n2"]),                                    # a gap
    "\n".join(_line([f"n{i}"], sha="other") for i in (1, 2, 3)),                   # wrong sha
    "\n".join(_line([f"n{i}"], title="") for i in (1, 2, 3)),                      # blank title
    "\n".join(_line([f"n{i}"], title=5) for i in (1, 2, 3)),                       # non-string title
    "\n".join(_line([f"n{i}"], [{"skill": "nope", "w": 0.5}]) for i in (1, 2, 3)),  # unknown skill
    "\n".join(_line([f"n{i}"], [{"skill": "x", "w": 0.7}, {"skill": "y", "w": 0.7}]) for i in (1, 2, 3)),  # sum 1.4
    "\n".join(_line([f"n{i}"], junk=True) for i in (1, 2, 3)),                     # junk with skills
    "",                                                                             # empty
    GOOD[:-20],                                                                     # cut off
    "\n".join(_line([f"n{i}"], [{"skill": "x", "w": "high"}]) for i in (1, 2, 3)),  # A8 shapes
    "\n".join(_line([f"n{i}"], "x") for i in (1, 2, 3)),
    "\n".join(_line([f"n{i}"], ["x"]) for i in (1, 2, 3)),
    "\n".join(json.dumps({"sha": "abc", "pids": [[f"n{i}"]], "title": "T", "covers": []}) for i in (1, 2, 3)),
    "\n".join(json.dumps({"sha": "abc", "pids": f"n{i}", "title": "T", "covers": []}) for i in (1, 2, 3)),
])
def test_each_bad_answer_gets_one_retry_then_the_batch_goes_on(provider, bad):
    provider["answers"] = [bad, GOOD]
    groups, stats = tag.tag(None, "abc", PIECES, "x | X\ny | Y", {"x", "y"})
    assert [g["pids"] for g in groups] == [["n1"], ["n2"], ["n3"]] and stats["retried"] == 1 and stats["calls"] == 2
    retry = provider["calls"][1]["messages"]
    assert retry[2] == {"role": "assistant", "content": bad} and "checker found" in retry[3]["content"]


def test_prose_and_fences_are_ignored(provider):
    provider["answers"] = ["Here you go:\n```json\n" + GOOD + "\n```\nDone."]
    groups, stats = tag.tag(None, "abc", PIECES, "", {"x"})
    assert len(groups) == 3 and stats["calls"] == 1 and not stats.get("retried")


def test_a_batch_bad_twice_is_dropped_alone(provider):
    pieces = [{"pid": f"n{i}", "words": 10, "pages": [i], "title": "t", "text": "x"} for i in range(1, 96)]

    def answer(kw):
        import re
        pids = re.findall(r"pid=(n\d+) ", kw["messages"][1]["content"])
        if "n41" in pids:  # the second batch: always wrong
            return _line(["nope"])
        return "\n".join(_line([p]) for p in dict.fromkeys(pids))
    provider["answers"] = [answer]
    groups, stats = tag.tag(None, "abc", pieces, "", {"x"})
    assert len(groups) == 55 and stats["dropped_batches"] == 1 and stats["dropped_pieces"] == 40 and stats["calls"] == 4


def test_oversized_groups_are_split_in_code_without_a_retry(provider):
    pieces = [{"pid": f"n{i}", "words": 300, "pages": [i], "title": "t", "text": "x"} for i in (1, 2, 3)]
    provider["answers"] = [_line(["n1", "n2", "n3"])]
    groups, stats = tag.tag(None, "abc", pieces, "", {"x"})
    assert [g["pids"] for g in groups] == [["n1", "n2"], ["n3"]] and stats["calls"] == 1
    assert groups[1]["title"] == "T (part 2)"
    one = [{"pid": "n1", "words": 900, "pages": [1], "title": "t", "text": "x"}]
    provider["answers"] = [_line(["n1"])]
    assert tag.tag(None, "abc", one, "", {"x"})[0][0]["pids"] == ["n1"]


@pytest.mark.parametrize("covers, kept", [
    ([{"skill": "x", "w": 0.2}, {"skill": "y", "w": 0.8}], [("x", 0.2), ("y", 0.8)]),
    ([{"skill": "x", "w": 0.19}, {"skill": "y", "w": 0.8}], [("y", 0.8)]),
    ([{"skill": "x", "w": 0.2}, {"skill": "y", "w": 0.81}], [("y", 0.802)]),  # sum 1.01: rescaled, 0.198 dropped
    ([{"skill": "x", "w": 0.5}, {"skill": "x", "w": 0.3}], [("x", 0.5)]),     # duplicate: the first is kept
    ([{"skill": c, "w": 0.25} for c in "xyzq"], [("x", 0.25), ("y", 0.25), ("z", 0.25), ("q", 0.25)]),  # four: kept
])
def test_weights(provider, covers, kept):
    provider["answers"] = ["\n".join(_line([f"n{i}"], covers) for i in (1, 2, 3))]
    groups, _ = tag.tag(None, "abc", PIECES, "", {"x", "y", "z", "q"})
    assert [(c["skill"], c["w"]) for c in groups[0]["covers"]] == kept


def test_duplicate_skills_over_the_limit_fail_the_check(provider):
    provider["answers"] = ["\n".join(_line([f"n{i}"], [{"skill": "x", "w": 0.8}, {"skill": "x", "w": 0.8}])
                                     for i in (1, 2, 3)), GOOD]
    _, stats = tag.tag(None, "abc", PIECES, "", {"x"})
    assert stats["retried"] == 1


# ---------- B7: decide (no database: containment patched) ----------

def test_decide_outcomes(monkeypatch):
    monkeypatch.setattr(write, "contained", lambda conn, t: (1.0, "n") if "dup" in t else (0.0, None))
    graph = {"x": "cs"}
    ps = [{"pid": f"n{i}", "pages": [i], "title": "t", "text": t} for i, t in enumerate(["a", "dup", "c"], 1)]
    g = lambda pid, covers=(), **kw: {"pids": [pid], "title": "T", "covers": list(covers), **kw}  # noqa: E731
    x = [{"skill": "x", "w": 0.8}]
    cases = [
        ([g("n1", junk=True)], 0, ("rejected", "no_content")),
        ([g("n1", missing="tomatoes")], 0, ("rejected", "no_match")),
        ([g("n2", x)], 0, ("rejected", "already_have")),
        ([g("n2", x), g("n3", missing="m")], 0, ("rejected", "no_match")),        # A18
        ([g("n1", x), g("n3", junk=True)], 0, ("done", None)),
        ([g("n1", x), g("n3")], 0, ("partial", None)),
        ([g("n1", x, missing="also this")], 0, ("done", None)),
        ([g("n1", x)], 40, ("partial", None)),                                    # A6
        ([g("n1", junk=True)], 40, ("failed", "failed")),                          # A6
    ]
    for groups, dropped, want in cases:
        d = write.decide(None, groups, ps, graph, dropped)
        assert (d["status"], d["reason"]) == want, (groups, d)


def test_missing_topic_pages_are_merged(monkeypatch):
    monkeypatch.setattr(write, "contained", lambda conn, t: None)
    ps = [{"pid": f"n{i}", "pages": [i], "title": "t", "text": "a"} for i in (1, 2)]
    d = write.decide(None, [{"pids": ["n1"], "missing": "m"}, {"pids": ["n2"], "missing": "m"}], ps, {})
    assert d["missing"] == [("m", [1, 2])]


def test_home_graph_rules():
    g = {"c1": "common", "c2": "common", "cs1": "cs", "me1": "me", "f1": "founder"}
    cov = lambda *s: [{"skill": k, "w": w} for k, w in s]  # noqa: E731
    assert write.home_graph(cov(("c1", 0.5), ("c2", 0.3)), g)[0] == "common"
    assert write.home_graph(cov(("c1", 0.6), ("cs1", 0.3)), g)[:3:2] == ("cs", 0)
    home, ok, dropped = write.home_graph(cov(("me1", 0.3), ("cs1", 0.6)), g)
    assert (home, [c["skill"] for c in ok], dropped) == ("cs", ["cs1"], 1)
    home, ok, dropped = write.home_graph(cov(("f1", 0.5), ("c1", 0.4)), g)
    assert (home, [c["skill"] for c in ok], dropped) == ("founder", ["f1"], 1)

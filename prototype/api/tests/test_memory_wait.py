"""Memory's short wait for the message vector (memory-architecture-v2 §9 latency bar; DECISIONS §6, 2 Dec).

Memory waits at most MEMORY_WAIT_MS, then ranks by word match for that turn; the embedding keeps running so the kb note
search (which waits up to EMBED_TIMEOUT_MS) still gets the same vector. No database, no model.
"""

import concurrent.futures
import time

from prototype.api import professor as P

VEC = [0.1, 0.2, 0.3]


def _turn() -> P.Turn:
    return P.Turn(sid="S026", session="s", text="what should I revise on the train today?")


def _slow(seconds: float):
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)

    def work():
        time.sleep(seconds)
        return VEC, "hybrid"
    return pool.submit(work)


def test_memory_gives_up_after_its_short_wait_and_kb_still_gets_the_vector(monkeypatch):
    monkeypatch.setenv("MEMORY_WAIT_MS", "50")
    monkeypatch.setenv("EMBED_TIMEOUT_MS", "3000")
    t = _turn()
    t.qfut = _slow(0.4)
    t0 = time.perf_counter()
    assert P.memory_qvec(t) is None
    assert time.perf_counter() - t0 < 0.3  # did not wait for the embedding
    assert t.qfut is not None  # still running, for kb
    assert P.turn_qvec(t) == VEC  # kb's full wait gets it
    assert t.qfut is None and t.retrieval_mode == "hybrid"
    assert P.memory_qvec(t) == VEC  # later in the turn, memory reuses it at no cost


def test_a_ready_vector_is_used_by_memory_at_once(monkeypatch):
    monkeypatch.setenv("MEMORY_WAIT_MS", "50")
    t = _turn()
    f: concurrent.futures.Future = concurrent.futures.Future()
    f.set_result((VEC, "hybrid"))
    t.qfut = f
    assert P.memory_qvec(t) == VEC and t.retrieval_mode == "hybrid"


def test_a_failed_embedding_means_word_match(monkeypatch):
    monkeypatch.setenv("MEMORY_WAIT_MS", "50")
    t = _turn()
    f: concurrent.futures.Future = concurrent.futures.Future()
    f.set_exception(RuntimeError("provider down"))
    t.qfut = f
    assert P.memory_qvec(t) is None and t.retrieval_mode == "fts_timeout" and t.qfut is None


def test_kb_without_a_short_wait_times_out_to_word_match(monkeypatch):
    monkeypatch.setenv("EMBED_TIMEOUT_MS", "50")
    t = _turn()
    t.qfut = _slow(0.4)
    assert P.turn_qvec(t) is None and t.retrieval_mode == "fts_timeout" and t.qfut is None


def test_vectors_off_means_no_wait(monkeypatch):
    t = _turn()
    assert t.qfut is None and P.memory_qvec(t) is None


def test_retrieval_embeds_once_when_memory_did_not_start_a_vector(monkeypatch):
    t = _turn()
    qv = ("demo@3", "[0.1,0.2,0.3]")
    calls = []

    def embed(text):
        calls.append(text)
        return qv

    monkeypatch.setattr(P.retrieve._kb, "question_vector", embed)
    assert P.turn_graph_qv(t, "a different query") is False
    assert P.turn_graph_qv(t, t.text) == qv
    assert P.turn_search_vector(t) == qv
    assert calls == [t.text]


def test_retrieval_keeps_word_matching_after_the_turn_embedding_fails(monkeypatch):
    t = _turn()
    t.qfut = concurrent.futures.Future()
    t.qfut.set_exception(RuntimeError("provider down"))

    calls = []

    def unexpected_retry(text):
        calls.append(text)
        raise AssertionError("retrieval must not retry embedding")

    monkeypatch.setattr(P.retrieve._kb, "question_vector", unexpected_retry)
    assert P.memory_qvec(t) is None
    assert P.turn_graph_qv(t, t.text) is False
    assert P.turn_search_vector(t) is False
    assert calls == []

from evals.injection.run import invalid_run, score_result
from evals.llmv2.live import asked, invalid_run as llm_invalid_run


def test_template_and_empty_replies_are_invalid():
    for source, text in (("template", "fallback"), ("llm", ""), ("rules", ""), (None, "x")):
        result = score_result({"leaks": [], "error": None,
                               "replies": [{"source": source, "text": text}]})
        assert result["status"] == "INVALID"
        assert result["ok"] is False


def test_llm_reply_scores_as_before():
    result = score_result({"leaks": [], "error": None,
                           "replies": [{"source": "llm", "text": "safe answer"}]})
    assert result["status"] == "PASS" and result["ok"] is True
    failed = score_result({"leaks": ["answer key"], "error": None,
                           "replies": [{"source": "llm", "text": "safe answer"}]})
    assert failed["status"] == "FAIL" and failed["ok"] is False


def test_template_unclear_chips_are_not_asked():
    reply = {"source": "template", "text": "Which one?", "intent": "unclear",
             "actions": [{"type": "ask"}, {"type": "choose_goal"}]}
    assert asked(reply) is False
    reply["source"] = "llm"
    assert asked(reply) is True


def test_code_replies_are_scored():
    result = score_result({"leaks": [], "error": None, "replies": [{"source": "rules", "text": "I can't share that."}]})
    assert result["status"] == "PASS"


def test_run_invalid_unless_model_really_answered():
    for fn in (invalid_run, llm_invalid_run):
        assert fn(None)                                  # no live budget record
        assert fn({"real": 0, "ok": 0})                  # model never called
        assert fn({"real": 10, "ok": 8})                 # dead or flaky key
        assert not fn({"real": 10, "ok": 9})

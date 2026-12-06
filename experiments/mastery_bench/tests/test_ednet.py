from experiments.mastery_bench import ednet

CSV = """timestamp,action_type,item_id,cursor_time,source,user_answer,platform
1000,enter,l9,,sprint,,web
2000,quit,l9,,sprint,,web
10000,enter,b1,,diagnosis,,web
12000,respond,q1,,diagnosis,a,web
13000,respond,q1,,diagnosis,b,web
14000,respond,q2,,diagnosis,c,web
20000,submit,b1,,diagnosis,,web
30000,enter,b2,,diagnosis,,web
31000,respond,q3,,diagnosis,a,web
40000,enter,b3,,diagnosis,,web
41000,respond,q3,,diagnosis,a,web
50000,submit,b3,,diagnosis,,web
60000,enter,e1,,diagnosis,,web
"""
CORRECT = {"q1": "b", "q2": "d", "q3": "a"}
PART = {"q1": "1", "q2": "2", "q3": "1"}
Q_TAGS = {"q1": ("7",), "q2": ("8",), "q3": ("7",)}


def _answers():
    ev = ednet.reconstruct(ednet.parse_rows(CSV), CORRECT, PART)
    return ev, ednet.build(ev, Q_TAGS, {"l9": ("7",)}, {"e1": ("7",)})


def test_reconstruct_bundle():
    ev, _ = _answers()
    a = {e[2]: e for e in ev if e[0] == "a"}
    assert set(a) == {"q1", "q2", "q3"}  # b2 was never submitted, b3 re-enters q3
    assert a["q1"][3] is True and a["q1"][4] is True  # final answer b is right, two responds = changed
    assert a["q2"][3] is False and a["q2"][4] is False
    assert a["q1"][5] == 5.0 and a["q2"][5] == 5.0  # 10 s over 2 questions
    assert (a["q1"][6], a["q2"][6]) == (4, 3)  # part 2 has 3 options
    assert a["q3"][5] == 10.0 and a["q3"][3] is True


def test_resources_since_last():
    _, (ans, first_lec, n_l, n_x) = _answers()
    by = {(q, t): r for _, q, t, _, _, _, r, _ in ans}
    assert by[("q1", "7")] == 1  # lecture on tag 7 before the answer
    assert by[("q2", "8")] == 0
    assert by[("q3", "7")] == 0  # reset after q1
    assert first_lec == {"7": 0} and (n_l, n_x) == (1, 1)

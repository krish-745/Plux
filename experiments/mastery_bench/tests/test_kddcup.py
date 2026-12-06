from experiments.mastery_bench import kddcup as K


def tsv(**kw):
    d = dict(row="1", sid="stu_x", hier="Unit A", prob="P1", view="1", step="S1", start="2009-02-03 14:11:58.0",
             first="2009-02-03 14:14:19.0", cor_t="", end="", dur="141", cdur="", edur="", cfa="1", inc="0",
             hints="0", cor="1", kc="Identify operator", opp="1", kt="", ktopp="")
    d.update(kw)
    return "\t".join(d.values()) + "\n"


def test_two_kcs_one_ev_each():
    evs = K.row_to_evs(tsv(kc="Identify operator~~Add ints"))
    assert [e.topic for e in evs] == ["Identify operator", "Add ints"]
    e = evs[0]
    assert (e.student, e.item, e.first_correct, e.final, e.attempts, e.n_hints) == ("stu_x", "P1|S1", True, True, 1, 0)
    assert e.seconds == 141.0 and e.n_options is None and not e.revealed and e.at.year == 2009


def test_hints_and_incorrects():
    e = K.row_to_evs(tsv(cfa="0", inc="2", hints="3", cor="1", dur="9000"))[0]
    assert not e.first_correct and e.final and e.attempts == 3 and e.n_hints == 3 and e.seconds == 3600.0
    e = K.row_to_evs(tsv(cfa="0", inc="2", cor="0", dur=""))[0]
    assert not e.final and e.attempts == 2 and e.seconds is None


def test_empty_kc_and_no_time_skipped():
    assert K.row_to_evs(tsv(kc="")) == []
    assert K.row_to_evs(tsv(first="", start="")) == []
    assert K.row_to_evs(tsv(first=""))[0].at.hour == 14

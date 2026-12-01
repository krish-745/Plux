from g_tag import BAR, N, read, sample, status


def test_sample_is_reproducible_and_matches_the_sheet():
    rows = sample()
    assert rows == sample() and len({r["question_id"] for r in rows}) == N
    assert sum(";" in r["skills"] for r in rows) >= N // 2
    assert [r["question_id"] for r in read()] == [r["question_id"] for r in rows]


def test_bar():
    def rows(y, n):
        return [{"verdict": v} for v in ["y"] * y + ["n"] * n + [""] * (N - y - n)]

    assert status(rows(BAR, 2))[3] == "pass"
    assert status(rows(17, 3))[3] == "fail"
    assert status(rows(0, 0))[3] == "open"

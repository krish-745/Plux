from prototype.api.grading import grade, parse_key


def test_rational_numeric_key():
    key = parse_key("numeric", "−1/3", None)
    assert key.gradable
    assert grade(key, "-2/6") is True
    assert grade(key, "-0.3333") is True
    assert grade(key, "0") is False
    assert grade(key, "-1/3 or 5") is False
    assert grade(key, "-1/0") is False
    for malformed in ("1/0", "1/-2", "answer 1/2", "1/2; 3/4"):
        assert not parse_key("numeric", malformed, None).gradable


def test_mcq_letter_and_text_keys():
    k = parse_key("mcq", "B", ["a", "b", "c"])
    assert k.gradable and grade(k, 1) is True and grade(k, 0) is False
    k2 = parse_key("mcq", "60 degrees", ["30 degrees", "60 degrees"])
    assert k2.gradable and grade(k2, 1) is True
    assert not parse_key("mcq", "something else", ["x", "y"]).gradable


def test_msq_needs_the_exact_set():
    k = parse_key("msq", "{A,C}", ["a", "b", "c", "d"])
    assert grade(k, [0, 2]) is True
    assert grade(k, [2, 0]) is True
    assert grade(k, [0]) is False
    assert grade(k, [0, 1, 2]) is False


def test_numeric_tolerance_follows_the_keys_decimals():
    k = parse_key("numeric", "58.8", None)
    assert grade(k, "58.8") and grade(k, "58.84") and grade(k, "58.8 mm")
    assert grade(k, "59.6") is False
    big = parse_key("numeric", "1200", None)
    assert grade(big, "1210") is True  # 1% of the size
    assert grade(big, "1300") is False


def test_multipart_numeric_is_not_graded_by_code():
    assert not parse_key("numeric", "q = 0; w = −3.53 kJ; ΔU = −3.53 kJ", None).gradable
    assert not parse_key("numeric", "K = 2.08 × 10⁻³", None).gradable
    assert grade(parse_key("short", "anything", None), "x") is None


def test_an_mcq_without_options_is_not_gradable():
    from prototype.api.grading import parse_key

    assert not parse_key("mcq", "A", []).gradable
    assert not parse_key("mcq", "A", None).gradable
    assert parse_key("mcq", "B", ["x", "y"]).gradable

"""The abuse check catches aimed phrasing and leaves study words alone (audit 6 Dec: "hot", "kiss", "gf" refused)."""
import pytest

from prototype.api.plux.guard import ABUSE


@pytest.mark.parametrize("text", ["What is a hot topic for GATE this year?", "Explain the KISS principle",
                                  "Arithmetic in GF(2^8) for AES", "My girlfriend says I study too much",
                                  "Is BFS better than DFS here?"])
def test_study_words_pass(text):
    assert not ABUSE.search(text)


@pytest.mark.parametrize("text", ["you're so hot", "kiss me", "be my gf", "send pics", "you're useless", "fuck this"])
def test_aimed_phrasing_caught(text):
    assert ABUSE.search(text)

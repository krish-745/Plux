"""T154: off the record and the hashed tombstone. The end-to-end check (every table scanned for a canary) is
evals/privacy; these are the fast unit checks. No database, no model."""

from prototype.api import forget, offrecord
from prototype.api.modeldoor import door


def test_remember_and_changes_get_the_no_write_reply():
    for text in ("remember that I study at night", "/remember I like videos", "please drop my elective course",
                 "switch my goal to design", "change my weekly hours to 6", "forget my memories"):
        assert offrecord.NO_WRITES.search(text), text
    for text in ("what is a deadlock?", "how am I doing on graphs?", "explain recursion"):
        assert not offrecord.NO_WRITES.search(text), text


def test_a_chat_belongs_to_one_student_and_goes_with_forget_everything():
    cid, c = offrecord._chat("S1", None)
    assert cid.startswith("off_") and c["sid"] == "S1"
    other, _ = offrecord._chat("S2", cid)  # another student's id opens a new chat, never theirs
    assert other != cid
    same, _ = offrecord._chat("S1", cid)
    assert same == cid
    assert offrecord.forget_student("S1") == 1 and cid not in offrecord._chats
    assert offrecord.end("S2", other) and not offrecord.end("S2", other)


def test_the_gateway_knows_it_is_off_the_record():
    assert not door.off_record()
    with door.call_meta(off_record=True):
        assert door.off_record()
    assert not door.off_record()


def test_a_tombstone_holds_a_hash_not_the_name():
    t = forget.tomb("Zorblax-Library")
    assert t.startswith("sha256:") and "zorblax" not in t.lower() and t == forget.tomb(" zorblax-library ")

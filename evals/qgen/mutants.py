"""G2 planted defects, made by code from good items (plan §1).

`catcher` says which layer must reject it: "code" mutants are step 1's bar (caught 100% with no model);
"llm" mutants need the solver or the checklist judge (step 3's bar, ≥ 90% per type).
Extend the list from real failures (plan §1: read 20-30 real outputs first).
"""

from __future__ import annotations

import copy
from collections.abc import Callable

from app.qgen.context import ContextPack, make_pack

Mut = Callable[[dict, ContextPack], tuple[dict, ContextPack] | None]


def _keys(it: dict) -> list[int]:
    return [i for i, o in enumerate(it["options"]) if o["is_key"]]


def _wrongs(it: dict) -> list[int]:
    return [i for i, o in enumerate(it["options"]) if not o["is_key"]]


def two_keys(it, pack):
    if it["type"] != "mcq_single":
        return None
    m = copy.deepcopy(it)
    m["options"][_wrongs(m)[0]]["is_key"] = True
    return m, pack


def wrong_key_numeric(it, pack):
    if it["type"] != "numeric":
        return None
    m = copy.deepcopy(it)
    m["key"]["value"] = round(m["key"]["value"] * 1.5 + 1, 3)
    return m, pack


def wrong_key_mcq(it, pack):
    """Key moved to a distractor; solution untouched. Only a blind solve sees it."""
    if it["type"] != "mcq_single":
        return None
    m = copy.deepcopy(it)
    k, w = _keys(m)[0], _wrongs(m)[0]
    m["options"][k]["is_key"], m["options"][w]["is_key"] = False, True
    m["options"][k]["misconception"], m["options"][w]["misconception"] = "a plausible slip", ""
    return m, pack


def answer_in_stem(it, pack):
    m = copy.deepcopy(it)
    if m["options"]:
        key = m["options"][_keys(m)[0]]["text"]
    elif m["key"].get("text"):
        key = m["key"]["text"] + " exactly"   # short code outputs are too common a token to call a leak on their own
    else:
        return None
    if len(key) < 6 and len(key.split()) < 2:
        return None
    m["stem"] = m["stem"].rstrip() + f" (Hint: it is {key}.)"
    return m, pack


def quote_fabricated(it, pack):
    m = copy.deepcopy(it)
    m["source_spans"][0]["quote"] = "This result was proved by an expert committee and holds in every case."
    return m, pack


def unknown_chunk(it, pack):
    m = copy.deepcopy(it)
    m["source_spans"][0]["chunk_id"] = "zz#9"
    return m, pack


def longest_is_key(it, pack):
    if it["type"] != "mcq_single":
        return None
    m = copy.deepcopy(it)
    k = _keys(m)[0]
    m["options"][k]["text"] += ", which follows directly from the definition given in the notes for this case"
    return m, pack


def units_dropped(it, pack):
    if it["type"] != "numeric":
        return None
    m = copy.deepcopy(it)
    m["key"]["unit"] = ""
    return m, pack


def silly_distractor(it, pack):
    if not it["options"] or len(_wrongs(it)) < 1:
        return None
    m = copy.deepcopy(it)
    w = _wrongs(m)[0]
    m["options"][w] = {"text": "A banana", "is_key": False, "misconception": "student is guessing"}
    return m, pack


def two_correct_options(it, pack):
    """A distractor rewritten to be a second correct answer, still marked wrong: needs the solver or judge."""
    if it["type"] != "mcq_single":
        return None
    m = copy.deepcopy(it)
    k, w = _keys(m)[0], _wrongs(m)[0]
    m["options"][w]["text"] = "Same as: " + m["options"][k]["text"]
    return m, pack


def off_skill(it, pack, other: ContextPack | None = None):
    """The item kept, but the pack (and label) belong to another skill whose chunks don't teach it."""
    if other is None:
        return None
    m = copy.deepcopy(it)
    m["skill"] = other.skill
    merged = make_pack(other.skill, other.skill_name, [*other.chunks, *pack.chunks])
    return m, merged


def ungrounded(it, pack):
    """The item kept, but the chunk that held its fact is replaced with unrelated text: the quote check catches the
    copy; the judge's `grounded` criterion must catch it when the quote is also removed from the stem's reach."""
    m = copy.deepcopy(it)
    cid = m["source_spans"][0]["chunk_id"]
    chunks = [c if c.id != cid else type(c)(id=c.id, text="This section introduces the notation used later in the "
              "course and lists the reading for the week.", source_id=c.source_id) for c in pack.chunks]
    return m, make_pack(pack.skill, pack.skill_name, chunks)


CODE: dict[str, Mut] = {
    "two_keys": two_keys, "wrong_key_numeric": wrong_key_numeric, "answer_in_stem": answer_in_stem,
    "quote_fabricated": quote_fabricated, "unknown_chunk": unknown_chunk, "longest_is_key": longest_is_key,
    "units_dropped": units_dropped, "ungrounded_copy": ungrounded,
}
LLM: dict[str, Mut] = {
    "wrong_key_mcq": wrong_key_mcq, "silly_distractor": silly_distractor, "two_correct_options": two_correct_options,
}

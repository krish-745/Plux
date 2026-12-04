"""The spoken-command grammar (Part 5 v3 §5.6). Pure code, run on every speech turn before the router.

Whole utterances only, never substrings: "confirmed it yesterday" is not a confirm. A grammar match never reaches the
model, so a command answers in the time of one synthesis. Context decides meaning: "stop" while audio plays is
STOP_TALKING; while a confirm is pending it is CANCEL; with nothing pending and nothing playing, "yes" and "no" are
ordinary text for the router.

Speech in is Whisper-tiny Hinglish by default (Part 5 v4 §5.7): Hindi arrives in Roman script the way people type it
("haan", "nahi", "theek hai"), with spelling drift ("nahin", "nhi", "thik hai"). Under SPEECH_STT=moonshine (English
only) Hindi words arrive spelled the way an English model hears them ("haan" may come back as "hun"). One merged set
serves both engines. The sets below are seeded by hand; T7's recordings (evals/speech/grammar.jsonl), re-run through
each engine (V6), add every variant heard at least twice. Never loosen to fuzzy matching.

One composition is allowed, for a waiting suggestion card only (2026-11-30): yes-words, then an open verb, then
nothing but it/that/karo ("yeah, open it", "haan open karo"). Every piece comes from a fixed set; the first spoken
sentence is all that counts, so "Yeah, open. I want to see this week" opens the card, while "yeah open what you know"
names another page and goes on to copilot.resolve.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

FILLERS = {"please", "umm", "um", "uh", "uhh", "hmm", "so", "well", "like", "ji", "acha", "achha"}

CONFIRM_STRICT = {"confirm", "yes confirm", "confirm it", "haan confirm", "pakka", "confirmed", "i confirm",
                  "confirm please", "han confirm", "hun confirm", "pucca"}
YES = CONFIRM_STRICT | {"yes", "yeah", "yep", "yup", "haan", "han", "hun", "haa", "ha", "okay", "ok", "sure",
                        "theek hai", "thik hai", "tik hai", "right", "correct", "yes please", "go ahead", "do it",
                        "accept", "accept it", "allow", "allow it", "allow that", "yes allow", "proceed", "yes proceed",
                        "go on", "continue", "approve", "approve it", "kar do", "haan kar do", "chalo", "theek hai karo",
                        "thik hai karo"}
CANCEL = {"cancel", "no", "nope", "stop", "wait", "nahin", "nahi", "nai", "ruko", "don't", "dont", "do not",
          "cancel it", "never mind", "nevermind", "no thanks", "don't allow", "dont allow", "do not allow",
          "don't proceed", "dont proceed", "do not proceed", "stop it", "mat karo", "rehne do", "nahi chahiye",
          "nahin chahiye", "not now"}
UNDO = {"undo", "undo that", "undo it", "put it back", "wapas karo", "wapas", "go back to before", "revert"}
REPEAT = {"repeat", "say that again", "phir se bolo", "again", "pardon", "what", "come again", "repeat that"}
STOP_TALKING = {"stop", "quiet", "chup", "be quiet", "stop talking", "shh", "shush", "enough"}
SKIP = {"skip", "skip it", "skip this", "next", "chhodo", "choddo"}
BACK = {"go back", "back", "previous", "peeche"}
LATER = {"later", "not now", "baad mein", "bad mein", "maybe later"}
OPEN = {"open it", "open", "show me", "yes open it", "tell me", "kholo", "haan kholo", "open that", "take me there"}
APPROVE = {"allow", "allow it", "allow that", "yes allow", "proceed", "yes proceed", "go ahead with it", "approve",
           "approve it", "approve this", "kar do", "haan kar do", "allow the change", "accept the change"}
STAY = {"stay", "stay here", "yahin raho", "no thanks", "no stay here", "don't open", "dont open", "do not open"}
STOP_NUDGES = {"stop these", "stop the nudges", "no more of these", "band karo"}
PENDING_Q = {"what's pending", "whats pending", "what is pending", "what changed", "what's open", "whats open",
             "anything pending", "what's waiting", "whats waiting"}
DECLINE = {"not this", "not this one", "decline", "decline it", "no not this", "reject it", "reject", "reject this", "don't want it",
           "don't allow", "dont allow", "do not allow", "don't allow it", "don't proceed", "do not proceed", "mat karo",
           "nahi chahiye", "nahin chahiye"}
REASONS = {  # the four decline reasons, by keyword
    "not_enough_time": ("time", "busy", "hours", "samay"),
    "not_my_goal": ("goal", "aim", "career"),
    "rather_choose": ("choose", "pick", "myself", "decide"),
    "something_else": ("else", "other", "something", "kuch aur"),
}
LEAD_YES = {"yes", "yeah", "yep", "yup", "haan", "han", "haa", "ok", "okay", "sure", "alright", "right", "chalo"}
LEAD_NO = {"no", "nope", "nahi", "nahin", "nai"}
OPEN_VERB = {"open", "show", "kholo", "dikhao"}
OPEN_TAIL = {"it", "that", "this", "me", "karo", "kar", "do", "now", "up", "please", "it up", "it now", "that one",
             "it please"}
NOT_OPEN = re.compile(r"^(don'?t|do not|dont) (open|show)\b")
ASIDE = re.compile(r"^(?:by the way|btw|ek baat)\b[\s,]*", re.I)
ORDINALS = {"first": 1, "one": 1, "1": 1, "second": 2, "two": 2, "2": 2, "third": 3, "three": 3, "3": 3,
            "pehla": 1, "doosra": 2, "teesra": 3, "last": -1}


def _load_variants() -> None:
    """Add the transcript variants T7 heard at least twice (evals/speech/grammar.jsonl), if the file exists."""
    path = Path(__file__).resolve().parents[3] / "evals" / "speech" / "grammar.jsonl"
    if not path.exists():
        return
    sets = {"CONFIRM_STRICT": CONFIRM_STRICT, "YES": YES, "CANCEL": CANCEL, "UNDO": UNDO, "REPEAT": REPEAT,
            "STOP_TALKING": STOP_TALKING}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        target = sets.get(row.get("set"))
        if target is not None and int(row.get("count", 0)) >= 2 and row.get("heard"):
            target.add(normalise(row["heard"]))
            if row.get("set") == "CONFIRM_STRICT":
                YES.add(normalise(row["heard"]))


def normalise(text: str) -> str:
    t = (text or "").lower().replace("’", "'")
    t = re.sub(r"[^\w\s'ऀ-ॿ]", " ", t)
    words = t.split()
    while words and words[0] in FILLERS:
        words = words[1:]
    while words and words[-1] in FILLERS:
        words = words[:-1]
    return " ".join(words)


@dataclass
class Match:
    command: str  # confirm | yes | cancel | undo | repeat | stop_talking | skip | back | later | open | stay |
    #               stop_nudges | pending | decline | approve | reason | aside | none
    value: str | None = None  # the reason key, the aside text, an ordinal


def match(text: str, *, pending: bool = False, playing: bool = False, strict: bool = False,
          suggestion: bool = False) -> Match:
    """What the utterance means in this context. 'none' sends it to the router as ordinary text. `suggestion`: a
    "See plan history?" card is waiting under the last reply, so yes/open opens it and no/stay dismisses it."""
    raw = text or ""
    m = ASIDE.match(raw.strip())
    if m:
        return Match("aside", raw.strip()[m.end():].strip())
    u = normalise(raw)
    if not u:
        return Match("none")
    if "stop" == u:
        if playing:
            return Match("stop_talking")
        if pending:
            return Match("cancel")
    if pending:
        if u in CONFIRM_STRICT:
            return Match("confirm")
        if u in YES:
            return Match("yes")  # the caller refuses a plain yes where the decision is strict
        if u in CANCEL:
            return Match("cancel")
        if u in REPEAT:
            return Match("repeat")
        reason = reason_of(u)
        if reason:
            return Match("reason", reason)
        return Match("none")
    if playing and u in STOP_TALKING:
        return Match("stop_talking")
    if suggestion:  # a screen move only changes the view and has Back, so one word is enough (no read-back)
        if u in OPEN or (u in YES and u not in APPROVE):  # "allow" stays about a plan change
            return Match("open")
        if u in STAY or u in CANCEL:
            return Match("stay")
        card = _card_answer(raw)
        if card:
            return Match(card)
    for name, words in (("undo", UNDO), ("repeat", REPEAT), ("skip", SKIP), ("back", BACK), ("later", LATER),
                        ("stop_nudges", STOP_NUDGES), ("pending", PENDING_Q), ("decline", DECLINE),
                        ("approve", APPROVE), ("open", OPEN)):
        if u in words:
            return Match(name)
    return Match("none")


def _card_answer(raw: str) -> str | None:
    """'Yeah, open.' / 'ok open it' / 'no, don't open it' -> open | stay, from the first spoken sentence only."""
    first = normalise(re.split(r"[.!?]", raw.strip(), maxsplit=1)[0]).split()
    lead = set()
    while first and (first[0] in LEAD_YES or first[0] in LEAD_NO or first[0] in FILLERS):
        lead.add(first.pop(0))
    rest = " ".join(first)
    if NOT_OPEN.match(rest) or (lead & LEAD_NO and (not rest or rest in STAY)):
        return "stay"
    if lead & LEAD_NO:
        return None
    if first and first[0] in OPEN_VERB and (len(first) == 1 or " ".join(first[1:]) in OPEN_TAIL):
        return "open"
    return None


def reason_of(u: str) -> str | None:
    """A decline reason by keyword, for the answer to "why not?"."""
    u = normalise(u)
    for key, words in REASONS.items():
        if any(re.search(rf"\b{re.escape(w)}\b", u) for w in words):
            return key
    return None


def ordinal(u: str) -> int | None:
    """'the second one' -> 2, 'the last one' -> -1."""
    for w in normalise(u).split():
        if w in ORDINALS:
            return ORDINALS[w]
    return None


_load_variants()

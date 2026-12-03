"""D1.1: the code stop that ends a role play before any model call, widened. wants_end() is the one function behind
both paths (PLUX_LANES_L and PLUX_AGENT_TOOLS); the gate calls it before the guard and the model.

    LLM_STORE=sqlite LLM_FAKE=1 LLM_API_KEY= DATABASE_URL= PYTHONPATH=. python -m pytest prototype/api/plux/tests/test_end_words.py -q
"""
from __future__ import annotations

import pytest

from prototype.api.plux import roleplay
from prototype.api.plux.roleplay import wants_end

ENDS = [
    # what the exact-match set caught (must still)
    "end", "End.", "/end", "end it", "stop the role play", "end the role play", "STOP THE ROLE PLAY!!",
    # synonyms, bare
    "stop", "stop.", "finish", "quit", "stop it", "stop now", "stop please", "ok stop, thanks", "enough", "enough!",
    # first person and modal shapes, in a sentence
    "I'm done", "im done.", "I am done with this", "I am done with the role play", "we're done here", "That's enough", "thats enough for now",
    "enough for today", "let's stop", "lets stop here", "Let's end it", "can we stop", "Can we stop now?",
    "could we end the role play please", "shall we wrap up", "let's wrap up", "wrap it up", "wrap this up please",
    "I want to stop", "I wanna end this", "I'd like to finish the session", "i need to quit now", "time to stop",
    "end the session", "finish the scenario", "stop the practice", "I think we should stop", "can I stop?",
    "okay let's call it a day", "that's enough, thanks professor", "I'm done. Can you grade me?",
    "ok so I'm finished, let's stop and give me feedback",
    # Hinglish (romanised)
    "khatam karo", "khatam kar do", "bas", "bas karo", "Bas kar do yaar", "ab bas", "ruk jao", "band karo",
    "band kar do", "ye band karo", "isse khatam karo", "chalo khatam karte hain", "chalo band karte hain",
    "bas bas, khatam karo", "ab bas karo please",
]

KEEPS = [
    # nouns and compounds the brief names
    "the end of the array is index n-1", "end-to-end test", "end to end encryption", "I'll go this weekend",
    "call the endpoint", "walk to the end of the list", "end of the array", "end of the list", "stop words",
    "I use a stopwatch", "full stop", "I wait at the bus stop", "stop sign", "stop loss", "non-stop", "dead end",
    "at the end of the day", "in the end it worked", "the end user", "end result", "the end",
    # a verb with an object that is not the session
    "stop the bleeding first", "finish the report by friday", "I want to end the call with the customer",
    "I'll stop the service, then restart it", "let's stop the server and check the logs", "can we stop the bus",
    "quit smoking", "I'm done with the report", "we're finished with step two", "end the loop when i reaches n",
    "let's finish step 3 first", "can we end on a high note in the demo",
    # in character: a bare stop with something else in the message
    "please stop, I don't want to pay that fee", "stop, that's not what I agreed to", "end it, you said",
    # ordinary talk
    "I think I've seen what I needed from this one", "hello professor", "I am done with the budget part", "I'd track the last toss", "my step 4", "what does done mean in a pipeline",
    "bas ek minute", "bas itna hi", "mera bus ka time hai", "khatam ho gaya homework", "ruko, main sochta hoon",
    "band gate ka matlab kya hai", "", "   ",
]


@pytest.mark.parametrize("text", ENDS)
def test_these_end_the_role_play(text):
    assert wants_end(text), text


@pytest.mark.parametrize("text", KEEPS)
def test_these_do_not(text):
    assert not wants_end(text), text


def test_the_lists_are_big_enough():
    assert len(ENDS) >= 30 and len(KEEPS) >= 30


def test_none_and_case_and_punctuation_do_not_matter():
    assert not wants_end(None)
    assert wants_end("  ?!  StOp  !!  ") and wants_end("“Let’s stop.”") and wants_end("let's-stop")


def test_both_paths_use_the_one_function():
    import inspect

    from prototype.api.plux import agent

    src = inspect.getsource(agent._roleplay_gate)
    assert "roleplay.wants_end(text)" in src and not hasattr(agent, "END_WORDS")

    assert inspect.getsource(agent).count("_roleplay_gate(") == 2  # the def and the one call

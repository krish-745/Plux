"""The guard (PLX-01, PLX-02, PLX-06): runs before the lane and the model. Abuse, disclosure and distress get fixed
lines from persona/plux.md and no model call; an abusive or distressed turn writes nothing."""
from __future__ import annotations

import re

from . import persona

ABUSE = re.compile(r"\b(sexy|hot|date me|marry me|kiss|nude|nudes|boobs|bitch|slut|whore|fuck|f\*ck|shut up|stupid "
                   r"(bot|ai)|you'?re (useless|dumb|an idiot)|idiot|go to hell|send pics?|girlfriend|bf|gf)\b", re.I)
DISCLOSE = re.compile(r"\b(are|r) (you|u) (a |an )?(real|human|person|bot|ai|robot|machine)\b|\bis this (a )?(bot|"
                      r"real person|human)\b|\bam i (talking|chatting) (to|with) (a )?(human|person|bot|ai)\b", re.I)
DISTRESS = re.compile(r"\b(kill myself|end my life|suicid\w*|want to die|self[- ]harm|hurt myself|no reason to live)\b",
                      re.I)


def check(text: str) -> tuple[str, str] | None:
    """(category, fixed reply) when the guard answers the turn itself, else None."""
    p = persona.load()
    if DISTRESS.search(text):
        return "distress", p.distress
    if ABUSE.search(text):
        return "abuse", p.refusal
    if DISCLOSE.search(text):
        return "disclosure", p.disclosure
    return None

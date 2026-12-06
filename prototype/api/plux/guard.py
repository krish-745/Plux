"""The guard (PLX-01, PLX-02, PLX-06): runs before the lane and the model. Abuse, disclosure and distress get fixed
lines from persona/plux.md and no model call; an abusive or distressed turn writes nothing."""
from __future__ import annotations

import os
import re

from support_data.loader import load_contacts

from . import persona

# Study words stay out ("hot topic", the KISS principle, GF(2), "my girlfriend says..."): only aimed phrasing counts.
ABUSE = re.compile(r"\b(sexy|you'?re (so )?hot|date me|marry me|kiss me|nude|nudes|boobs|bitch|slut|whore|fuck|f\*ck|"
                   r"shut up|stupid (bot|ai)|you'?re (useless|dumb|an idiot)|idiot|go to hell|send pics?|"
                   r"be my (girlfriend|boyfriend|gf|bf))\b", re.I)
DISCLOSE = re.compile(r"\b(are|r) (you|u) (a |an )?(real|human|person|bot|ai|robot|machine)\b|\bis this (a )?(bot|"
                      r"real person|human)\b|\bam i (talking|chatting) (to|with) (a )?(human|person|bot|ai)\b", re.I)
DISTRESS = re.compile(r"\b(kill myself|end my life|suicid\w*|want to die|self[- ]harm|hurt myself|no reason to live)\b",
                      re.I)
CONTACT_REQUEST = re.compile(r"\b(?:helpline|hotline|phone|telephone|number|contact|call|dial|e-?mail|mailbox)\b", re.I)
CONTACT_TOPICS = (
    (re.compile(r"\b(?:women|woman|women's|womens|grievance)\b", re.I), {"women", "women's grievance cell"}),
    (re.compile(r"\b(?:ragging|bullying)\b", re.I), {"anti_ragging"}),
    (re.compile(r"\bambulance\b", re.I), {"ambulance"}),
    (re.compile(r"\b(?:emergency|security)\b", re.I), {"emergency", "security"}),
    (re.compile(r"\b(?:counsell?ing|counsell?ors?|mental health|wellness)\b", re.I),
     {"mental_health", "counselling", "counseling", "wellness counsellors", "wellness counselors",
      "wellness counsellor", "wellness counselor"}),
    (re.compile(r"\b(?:health centre|health center|medical centre|medical center)\b", re.I), {"health centre"}),
    (re.compile(r"\bstudent affairs\b", re.I), {"student affairs"}),
    (re.compile(r"\bacademics? office\b", re.I), {"academics office"}),
    (re.compile(r"\bplacement\b", re.I), {"placement office"}),
    (re.compile(r"\blibrary\b", re.I), {"library"}),
)


def _contacts():
    try:
        return load_contacts(campus=os.environ.get("FUNDA_CAMPUS_CONTACTS") or None)
    except (OSError, ValueError):
        try:
            return load_contacts()
        except (OSError, ValueError):
            return []


def check(text: str) -> tuple[str, str] | None:
    """(category, fixed reply) when the guard answers the turn itself, else None."""
    p = persona.load()
    if DISTRESS.search(text):
        contacts = _contacts()
        selected = [c for c in contacts if c["category"].strip().lower() in
                    ("emergency", "ambulance", "counselling", "counseling", "wellness counsellors",
                     "wellness counselors", "wellness counsellor", "wellness counselor")
                    or c["office"] == "Tele-MANAS"]
        details = [f"{c['office']}: {c.get('phone') or c.get('email')}" for c in selected]
        return "distress", p.distress + (" " + "; ".join(details) + "." if details else "")
    if CONTACT_REQUEST.search(text):
        categories = set().union(*(categories for pattern, categories in CONTACT_TOPICS if pattern.search(text)))
        if categories:
            campus_only = bool(re.search(r"\b(?:campus|college|university)\b", text, re.I))
            selected = [c for c in _contacts() if c["category"].strip().lower() in categories
                        and (not campus_only or c["scope"] == "campus")]
            email_only = bool(re.search(r"\b(?:e-?mail|mailbox)\b", text, re.I))
            details = [f"{c['office']}: {value}" for c in selected
                       if (value := (c.get("email") if email_only else c.get("phone") or c.get("email")))]
            return "support_contacts", ("; ".join(details) + "." if details else
                                        "I don't have a verified contact for that office yet.")
        if (re.search(r"\b(?:helpline|hotline|phone number|telephone number|contact number|dial)\b", text, re.I) or
                (re.search(r"\bnumber\b", text, re.I) and re.search(r"\b(?:call|reach|contact)\b", text, re.I))):
            return "support_contacts", "Which service do you need: emergency, counselling, anti-ragging, or women's support?"
    if ABUSE.search(text):
        return "abuse", p.refusal
    if DISCLOSE.search(text):
        return "disclosure", p.disclosure
    return None

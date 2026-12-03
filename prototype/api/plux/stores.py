"""What a Plux turn reads and does outside the model, behind one small interface (N2: the base's modules as libraries).

- `SeedStores`: in process, from the seed graph (`kgdata`). Evals, tests and fake mode; no database.
- `BaseStores`: the app. The engine's `World`, `proposals`, `views`, `planlog` and `retrieval_port` (which T120 turns
  into a wrapper over `ground()`).

Path A answers a change card in code (0 model calls). Path B gets the engine's answer as facts plus a template, so a
failed model call still gives the student the real answer. Path C gets cited passages before the model is called.
"""
from __future__ import annotations

import re
from typing import Any, Protocol

from . import kgdata

APPROVED = "Done. It's in your plan now."
DECLINED = "Okay, your plan stays as it is."
CARD_GONE = "That change card has closed, so nothing changed. Ask me again if you still want it."
CARD_FRESH = "Your plan moved since that card was made, so I've made a fresh one. Have a look before you say yes."
YES = re.compile(r"^\s*(yes|yeah|yep|yup|ok(ay)?|sure|do it|go ahead|haan|ha|han|theek hai)\b", re.I)

# Path B's four kinds (ARCHITECTURE §4.1 rule 3)
KINDS = (("changed", re.compile(r"\bchange|\balag\b", re.I)),
         ("why_here", re.compile(r"\bwhy\b", re.I)),
         ("next", re.compile(r"\bnext\b|\bwhat now\b|\bab kya\b|\bwhat can i do\b", re.I)),
         ("plan", re.compile(r".", re.S)))


def fixed_kind(text: str) -> str:
    return next(k for k, pat in KINDS if pat.search(text or ""))


def is_yes(text: str, tap: dict | None = None) -> bool:
    if tap:
        return (tap.get("action") or "").lower() in ("approve", "yes", "keep")
    return bool(YES.match(text or ""))


class Stores(Protocol):
    def open_card(self, sid: str) -> Any: ...
    def answer_card(self, sid: str, proposal_id: Any, yes: bool) -> dict: ...
    def fixed(self, sid: str, text: str, page: dict) -> dict: ...
    def ground(self, sid: str, text: str, topic: str | None, k: int = 5) -> list[dict]: ...


class SeedStores:
    """In process. Card answers are recorded here (no engine to apply them on)."""

    def __init__(self) -> None:
        self.answers: list[dict] = []

    def open_card(self, sid: str) -> Any:
        return None  # no proposals table here: only the page can say a card is open

    def answer_card(self, sid: str, proposal_id: Any, yes: bool) -> dict:
        status = "approved" if yes else "declined"
        self.answers.append({"student_id": sid, "proposal_id": proposal_id, "status": status})
        return {"status": status, "line": APPROVED if yes else DECLINED}

    def fixed(self, sid: str, text: str, page: dict) -> dict:
        kind, card = fixed_kind(text), page.get("card")
        name = kgdata.graph().names.get(card, card) if card else None
        if kind in ("next", "plan") and name:
            return {"kind": kind, "facts": {"next_step": {"topic": card, "name": name}},
                    "template": f"Next up: {name}."}
        if kind == "why_here" and card:
            needs, leads = kgdata.prereqs(card), kgdata.dependents(card)
            return {"kind": kind, "facts": {"card": card, "needs": needs, "leads_to": leads},
                    "template": f"{name} is here because it leads to {', '.join(leads[:2])}." if leads else
                    f"{name} is in your plan for your goal."}
        return {"kind": kind, "facts": {}, "template": "Your plan is on the Plan tab. I don't have more on file here."}

    def ground(self, sid: str, text: str, topic: str | None, k: int = 5) -> list[dict]:
        name = kgdata.graph().names.get(topic, "") if topic else ""
        return kgdata.search_notes(f"{text} {name}".strip(), None, k)


class BaseStores:
    """The app's stores. `w` is the engine's World (`engine.world()`)."""

    def __init__(self, w: Any = None) -> None:
        self._w = w

    @property
    def w(self) -> Any:  # loaded on first use, so a path D turn never touches the engine here
        if self._w is None:
            from prototype.api.engine import world
            self._w = world()
        return self._w

    def open_card(self, sid: str) -> Any:
        """The newest open change card, for a typed yes or no (rule 2)."""
        from prototype.api import proposals
        cards = proposals.open_for(self.w, sid)
        return cards[-1]["id"] if cards else None

    def answer_card(self, sid: str, proposal_id: Any, yes: bool) -> dict:
        from prototype.api import proposals
        try:
            pid = int(proposal_id)
        except (TypeError, ValueError):
            return {"status": "not_found", "line": CARD_GONE}
        row = proposals.get(pid)
        if not row or row.get("student_id") != sid or row.get("status") != "proposed":
            return {"status": "not_found", "line": CARD_GONE}
        reason = proposals.card(row)["reason"].rstrip(". ")
        r = proposals.approve(self.w, sid, pid) if yes else proposals.decline(self.w, sid, pid)
        got = r.get("status")
        if yes and r.get("stale"):  # the plan moved on: proposals made a fresh card from the new version
            return {"status": "stale", "line": CARD_FRESH, "result": r}
        if yes and got != "applied":  # invalid or refused now
            return {"status": got or "not_found", "line": CARD_GONE, "result": r}
        line = f"Done: {reason}. You can undo it." if yes and reason else APPROVED if yes else DECLINED
        return {"status": "approved" if yes else "declined", "line": line, "result": r}

    def fixed(self, sid: str, text: str, page: dict) -> dict:
        from prototype.api import planlog, views
        w, kind = self.w, fixed_kind(text)
        td = views.today(w, sid, 30)
        s = td.get("step")
        if kind == "changed":
            hist = views.history(w, sid)[:3]
            last = hist[0] if hist else None
            facts = {"changes": [{"version": h["version"], "why": h["trigger_words"], "added": h["added"],
                                  "removed": h["removed"]} for h in hist],
                     "log": [{k: e[k] for k in ("version", "who", "what", "status")}
                             for e in planlog.view(w, sid, limit=3)["entries"]]}
            tmpl = (f"Your plan is on v{last['version']}. The last change happened because {last['trigger_words']}."
                    if last else "Your plan hasn't changed yet.")
            return {"kind": kind, "facts": facts, "template": tmpl}
        if kind == "plan":
            wk = views.week(w, sid)
            blocks = [{"topic": b["topic"], "name": b["topic_name"], "minutes": b["minutes"]} for b in wk["blocks"]][:8]
            names = [b["name"] for b in blocks]
            tmpl = (f"This week you have {len(blocks)} topics, about {wk['minutes']} minutes: {', '.join(names[:4])}"
                    + (" and more" if len(names) > 4 else "") + ".") if blocks else "Your week has nothing in it yet."
            return {"kind": kind, "facts": {"this_week": blocks, "week_minutes": wk["minutes"]}, "template": tmpl}
        step = {"topic": s["topic"], "name": s["topic_name"], "minutes": s["minutes"], "why": s["reason_words"]} if s else None
        if kind == "why_here" and step:
            return {"kind": kind, "facts": {"next_step": step},
                    "template": f"{step['name']} is here because it's {step['why']}."}
        return {"kind": "next", "facts": {"next_step": step},
                "template": (f"Next: {step['name']}, about {step['minutes']} minutes, because it's {step['why']}."
                             if step else "You've done this week's checks.")}

    def ground(self, sid: str, text: str, topic: str | None, k: int = 5) -> list[dict]:
        from prototype.api import retrieval_port
        out = []
        for p in retrieval_port.passages(self.w.profile(sid), text, k):
            pid = p.get("id") or p.get("node_id")
            if pid:
                out.append({"id": str(pid), "title": p.get("title") or p.get("name") or "",
                            "text": (p.get("text") or "")[:600], "sources": p.get("sources") or []})
        return out

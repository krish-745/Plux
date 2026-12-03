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


# propose_change kinds the base's proposals.py can run, and the payload each takes from the tool's args. 04h's
# card-level kinds (add_review, pin_first, defer, set_minutes, set_steps_done, notebook_*) have no engine support on
# the base yet: BaseStores answers them `unsupported` (drift flagged to the tech lead with the T150 receipt).
BASE_KINDS = {"set_hours": lambda a: {"hours_per_week": a.get("hours_per_week")},
              "reject_course": lambda a: {"code": a.get("card")},
              "change_goal": lambda a: {"goal_id": a.get("goal")},
              "choose_option": lambda a: {"choice": a.get("card")}}


class Stores(Protocol):
    def known(self, i: str) -> bool: ...
    def preview(self, sid: str, kind: str, args: dict) -> dict: ...
    def notes(self, sid: str, query: str, card: str | None, k: int = 3) -> list[dict]: ...
    def memories(self, sid: str) -> list[dict] | None: ...
    def recall(self, sid: str, query: str, ids: list[int] | None) -> list[dict] | None: ...
    def open_card(self, sid: str) -> Any: ...
    def on_file(self, sid: str) -> dict: ...
    def check(self, sid: str, kind: str, unit: str | None) -> dict: ...
    def modality(self, sid: str, kind: str, card: str | None) -> dict: ...
    def context(self, sid: str, text: str, page: dict, topic: str | None) -> dict[str, str]: ...
    def answer_card(self, sid: str, proposal_id: Any, yes: bool) -> dict: ...
    def fixed(self, sid: str, text: str, page: dict) -> dict: ...
    def ground(self, sid: str, text: str, topic: str | None, k: int = 5) -> list[dict]: ...


class SeedStores:
    """In process. Card answers are recorded here (no engine to apply them on)."""

    def __init__(self) -> None:
        self.answers: list[dict] = []

    def known(self, i: str) -> bool:
        return kgdata.known(i)

    def preview(self, sid: str, kind: str, args: dict) -> dict:
        return {"valid": True, "payload": dict(args)}  # no engine here: the card is checked when it's made

    def notes(self, sid: str, query: str, card: str | None, k: int = 3) -> list[dict]:
        return kgdata.search_notes(query, card, k)

    def memories(self, sid: str) -> list[dict] | None:
        return None  # the turn's MemoryLedger holds them

    def recall(self, sid: str, query: str, ids: list[int] | None) -> list[dict] | None:
        return None

    def on_file(self, sid: str) -> dict:
        return {}  # no record here: update_profile stages what the student said

    def check(self, sid: str, kind: str, unit: str | None) -> dict:
        return {"staged": True}  # update_profile and start_check keep the skeleton's staged writes in process

    def modality(self, sid: str, kind: str, card: str | None) -> dict:
        return {"staged": True}

    def context(self, sid: str, text: str, page: dict, topic: str | None) -> dict[str, str]:
        return {}  # no record here: blocks 2b, 3b, 6 and 7 come from the base's stores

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

    def known(self, i: str) -> bool:
        return bool(i) and (i in self.w.kg.micro or kgdata.known(i))

    def preview(self, sid: str, kind: str, args: dict) -> dict:
        """The dry run on a copy of the student (engine.preview): nothing is written. {valid, payload, blocked_by?,
        nearest?} or {unsupported}."""
        if kind not in BASE_KINDS:
            return {"unsupported": True, "can": sorted(BASE_KINDS)}
        payload = BASE_KINDS[kind](args)
        lim = self._limits(sid, kind, payload)
        if lim:
            return {"valid": False, "payload": payload, **lim}
        if kind == "change_goal":
            payload = self._goal(kind, payload)
        if any(v is None for v in payload.values()):
            return {"valid": False, "payload": payload, "blocked_by": f"{kind} needs {', '.join(payload)}"}
        try:
            pv = self.w.preview(sid, kind, payload)
        except RuntimeError as e:  # RulesInfeasible, PlanInvalid: no plan exists with that (Adobe case 8)
            from prototype.api.engine import infeasible_groups
            groups = infeasible_groups(e)
            return {"valid": False, "payload": payload, "nearest": None,
                    "blocked_by": f"rules alone are infeasible: {groups!r}" if groups else str(e)[:200]}
        return {"valid": pv["valid"], "payload": payload, "blocked_by": pv.get("blocked_by"),
                "nearest": pv.get("nearest")}

    def notes(self, sid: str, query: str, card: str | None, k: int = 3) -> list[dict]:
        return self.ground(sid, query, card, k)

    def _ns(self, sid: str) -> Any:
        from types import SimpleNamespace
        return SimpleNamespace(w=self.w, sid=sid)

    def _limits(self, sid: str, kind: str, payload: dict) -> dict | None:
        """The base's own checks with their reason and best valid option (prototype/api/tools.py, as a library):
        hours outside 1 to 40, a goal not on file (after the goal's name is turned into its id)."""
        from prototype.api import tools as base_tools
        if kind not in ("set_hours", "change_goal"):
            return None
        return base_tools._limits_check(self._ns(sid), kind, self._goal(kind, payload))

    def _goal(self, kind: str, payload: dict) -> dict:
        from prototype.api import tools as base_tools
        try:
            return base_tools._goal_payload(self._ns(""), kind, payload)
        except Exception:  # noqa: BLE001 - a name that matches nothing stays as sent; the check refuses it
            return payload

    def on_file(self, sid: str) -> dict:
        p = self.w.profile(sid)
        return {"goal": p.goal_id, "programme": (p.programme or "").lower() or None,
                "semesters_done": max(int(p.current_semester or 1) - 1, 0),
                "hours_per_week": p.weekly_hours_available}

    def check(self, sid: str, kind: str, unit: str | None) -> dict:
        """A check is this week's question block for a topic (GET /api/students/{sid}/blocks/{topic}): showing it
        writes nothing; answers go through the block's own route (a tap). Placement is onboarding's, not chat's."""
        from prototype.api import kg_read, views
        if kind == "placement":
            return {"unsupported": True, "why": "placement runs in onboarding"}
        wk = views.week(self.w, sid)
        topics = [b["topic"] for b in wk["blocks"]]
        b = next((b for b in wk["blocks"] if b["topic"] == unit), None) if unit else (wk["blocks"] or [None])[0]
        if b is None:
            return {"blocked": "that topic isn't in this week's plan", "nearest": topics[:3]}
        for it in b["items"]:
            if it["activity"] in views.ASSESSED and (pub := kg_read.item_public(it["id"])):
                return {"topic": b["topic"], "name": b["topic_name"], "question": pub}
        return {"blocked": "that topic has no question to check this week", "nearest": topics[:3]}

    def context(self, sid: str, text: str, page: dict, topic: str | None) -> dict[str, str]:
        """Context blocks from the base's shared code (ARCHITECTURE §4.4; the tech lead's 3 Dec handoff):
        2b skill map (views.semester), 3b session goal (session_goal), 6 recalled past chat and 7 extra context
        (context.recall, context.extra_for). Each is optional; a failing block is left out, never the turn."""
        from prototype.api import context as ctx
        from prototype.api import session_goal, views
        out: dict[str, str] = {}
        try:
            sem = views.semester(self.w, sid)
            now = next((s for s in sem["semesters"] if s["current"]), None)
            lines = []
            if now:
                lines.append(f"Now, semester {now['semester']}: "
                             + "; ".join(f"{c['code']} {c['name']}" for c in now["courses"][:6]))
                skills = [t for c in now["courses"][:6] for t in c["feeds"][:2]]
                if skills:
                    lines.append("Skills these teach: " + ", ".join(list(dict.fromkeys(skills))[:8]))
            done = sem.get("completed_named") or []
            if done:
                lines.append("Done recently: " + "; ".join(f"{c['code']} {c['name']}" for c in done[-3:]))
            if lines:
                out["2b"] = "\n".join(lines)
        except Exception:  # noqa: BLE001
            pass
        try:
            out["3b"] = session_goal.render(session_goal.propose(self.w, sid))
        except Exception:  # noqa: BLE001
            pass
        try:
            got = ctx.recall(sid, None, text)
            if got:
                out["6"] = "\n".join(f"day {r.get('day')}: {r.get('role')}: {r.get('text')}" for r in got)
        except Exception:  # noqa: BLE001
            pass
        try:
            facts = {"intent": "explain_topic", "topic": {"id": topic}} if topic else {}
            extra = ctx.extra_for(self.w, sid, facts, page)
            if extra:
                import json as _json
                out["7"] = _json.dumps(extra, ensure_ascii=False)
        except Exception:  # noqa: BLE001
            pass
        return {k: v for k, v in out.items() if v}

    def modality(self, sid: str, kind: str, card: str | None) -> dict:
        """Mock only (B-2a.5): M4 is the timed mock test across this week's topics (mock.py). Others come in phase L."""
        if kind != "M4":
            return {"unsupported": True, "why": "only the mock test (M4) runs today"}
        from prototype.api import mock
        return {"mock": mock.public(mock.build(self.w, sid))}

    def memories(self, sid: str) -> list[dict] | None:
        from prototype.api import memory_store
        return memory_store.rows(sid)

    def recall(self, sid: str, query: str, ids: list[int] | None) -> list[dict] | None:
        from prototype.api import memory_store
        rows = [r for i in ids if (r := memory_store.get(sid, i))] if ids else memory_store.search(sid, query, 3)
        return [{"id": r["id"], "type": r["type"], "name": r["name"], "body": r.get("body") or ""}
                for r in rows if r.get("status", "active") == "active"][:3]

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

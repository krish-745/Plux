"""The core loop's public API. Callers (an API route, the agent's tools, the simulator) use only this class.

    loop = CoreLoop(PgStore(conn))            # pins item and FSRS versions for its lifetime
    loop.register_items([...])                # once per bank change; seeds difficulty from the authored 1-10
    d = loop.next_question(learner, skill, now)   # Decision(item_id, mode, model, p, reason)
    loop.record_answer(AnswerEvent(...))      # idempotent on event_id; returns the skill view
    loop.due_reviews(learner, now)            # proven skills whose FSRS review is due
    loop.state(learner, skill, now)           # read only

Nightly (nightly.py): item calibration and the FSRS refit. Questions are picked by IRT alone. A new CoreLoop picks up
their new versions; one already running keeps the versions it pinned (so one request never mixes versions).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from copy import deepcopy
from datetime import datetime, timedelta

from . import core
from . import resources as res
from .config import DEFAULT, LoopConfig
from .core import AnswerEvent, Decision, Item, SkillState
from .items import ItemConfig
from .resources import ResourceEvent
from .summary import behaviour_summary

RESOURCE_ACTIONS = ("opened", "completed", "dismissed")  # "shown" is written by recommend() itself


class CoreLoop:
    def __init__(self, store, cfg: LoopConfig = DEFAULT, icfg: ItemConfig = ItemConfig(), *, catalogue=None,
                 prereq_fn=None):
        self.store, self.cfg, self.icfg = store, cfg, icfg
        self.catalogue, self.prereq_fn = catalogue, prereq_fn  # resources: no catalogue means no recommendations
        with store.transaction():
            self.v = store.load_versions(icfg)

    def register_items(self, items: list[Item]) -> int:
        with self.store.transaction():
            return self.store.register_items(items, self.icfg)

    def _skill(self, learner_id: str, skill_id: str) -> SkillState:
        return self.store.load_skill(learner_id, skill_id) or SkillState(learner_id, skill_id)

    def next_question(self, learner_id: str, skill_id: str, now: datetime) -> Decision:
        with self.store.transaction():
            g = self.store.lock_learner(learner_id)
            st = self._skill(learner_id, skill_id)
            items = self.store.items_for_skill(skill_id)
            if not items:
                return Decision(None, core.PRACTICE, "none", None, f"no questions registered for {skill_id}")
            before = (st.stage, st.pending)
            d = core.next_question(st, g, items, self.v, now, self.icfg, self.cfg)
            if (st.stage, st.pending) != before:  # an old row's stage lkt becomes irt; a confirm with no question left
                self.store.save_skill(st, core.card_due(st, self.v, self.cfg))
            return d

    def record_answer(self, e: AnswerEvent) -> dict:
        with self.store.transaction():
            if self.store.event_logged(e.event_id):
                st = self._skill(e.learner_id, e.skill_id)
                return dict(core.view(st, self.v, e.at, self.cfg), duplicate=True,
                            resources=self.recommend(e.learner_id, e.skill_id, e.at))
            item = self.store.get_item(e.item_id)
            if item is None:
                raise KeyError(f"unknown item {e.item_id}")
            g = self.store.lock_learner(e.learner_id)
            st = self._skill(e.learner_id, e.skill_id)
            if e.resources_before is None:
                e = dataclasses.replace(e, resources_before=self._resources_since(st, e))
            row = core.apply_answer(st, g, item, e, self.v, self.icfg, self.cfg,
                                    skill_items=self.store.items_for_skill(e.skill_id))
            self.store.append_log(row)
            self.store.save_learner(e.learner_id, g)
            self.store.save_skill(st, core.card_due(st, self.v, self.cfg) if st.status == "proven" else None)
            return dict(core.view(st, self.v, e.at, self.cfg), certified=row["certified"], duplicate=False,
                        resources=self.recommend(e.learner_id, e.skill_id, e.at))

    def _resources_since(self, st: core.SkillState, e: AnswerEvent) -> int:
        """Lessons opened or completed on this skill after the previous answer and before this one. Resources are
        catalogue material (lessons, worked examples); a revealed solution is the answer's own `revealed` flag."""
        since = datetime.fromisoformat(st.last_at) if st.last_at else None
        return sum(1 for r in self.store.resource_events(e.learner_id, [e.skill_id])
                   if r.action in ("opened", "completed") and r.at <= e.at and (since is None or r.at > since))

    def state(self, learner_id: str, skill_id: str, now: datetime) -> dict:
        with self.store.transaction():
            return core.view(self._skill(learner_id, skill_id), self.v, now, self.cfg)

    def recommend(self, learner_id: str, skill_id: str, now: datetime, *, prerequisites=None,
                  on_request: bool = False) -> list[dict]:
        """Learning resources for this skill now (resources.py decides). Logs a 'shown' event per result, once per
        resource per day. prerequisites: skill ids; None asks prereq_fn; a missing prerequisite state counts as 0."""
        if self.catalogue is None:
            return []
        with self.store.transaction():
            st = self._skill(learner_id, skill_id)
            prereq_ids = list(prerequisites) if prerequisites is not None else (
                list(self.prereq_fn(skill_id)) if self.prereq_fn is not None else [])
            prereq_ids = [p for p in dict.fromkeys(prereq_ids) if p != skill_id]
            prereq_states = [(p, self.store.load_skill(learner_id, p)) for p in prereq_ids]
            ids = [skill_id, *prereq_ids]
            by_skill = self.catalogue.for_skills(ids)
            events = self.store.resource_events(learner_id, ids)
            recs = res.recommend(st, by_skill, events, now, self.cfg, prerequisites=prereq_states,
                                 on_request=on_request)
            for r in recs:
                self.store.log_resource_event(ResourceEvent(
                    event_id=f"{learner_id}:{r.for_skill}:{r.resource.resource_id}:shown:{now.date().isoformat()}",
                    learner_id=learner_id, skill_id=r.for_skill, resource_id=r.resource.resource_id,
                    trigger=r.trigger, action="shown", at=now))
            return [r.to_dict() for r in recs]

    def log_resource_action(self, ev: ResourceEvent) -> bool:
        """Record what the learner did with a resource. Returns False when this event_id was already logged."""
        if ev.action not in RESOURCE_ACTIONS:
            raise ValueError(f"resource action must be one of {', '.join(RESOURCE_ACTIONS)}, not {ev.action!r}")
        with self.store.transaction():
            return self.store.log_resource_event(ev)

    def states(self, learner_id: str, now: datetime) -> list[dict]:
        with self.store.transaction():
            return [core.view(st, self.v, now, self.cfg) for st in self.store.load_skills(learner_id)]

    def behaviour(self, learner_id: str, now: datetime) -> dict:
        with self.store.transaction():
            return behaviour_summary(self.store.answer_rows(learner_id), self.states(learner_id, now), now)

    def preview_question(self, learner_id: str, skill_id: str, now: datetime, *,
                         excluded_item_ids=(), eligible_item_ids=None) -> Decision:
        """Run the real chooser against copies of state; this method never records a shown item."""
        st = deepcopy(self._skill(learner_id, skill_id))
        excluded = set(excluded_item_ids)
        eligible = set(eligible_item_ids) if eligible_item_ids is not None else None
        items = [item for item in self.store.items_for_skill(skill_id)
                 if item.id not in excluded and (eligible is None or item.id in eligible)]
        if not items:
            reason = f"no questions registered for {skill_id}" if not self.store.items_for_skill(skill_id) \
                else "no eligible unseen questions registered"
            return Decision(None, core.PRACTICE, "none", None, reason)
        return core.next_question(st, self.store.read_learner(learner_id), items, self.v, now, self.icfg, self.cfg)

    class LearningAdapter:
        """Read-only view consumed by the Prototype 2 weekly scheduler."""
        def __init__(self, loop):
            self.loop = loop
            self._cache = {}

        def snapshot(self, learner_id: str, skill_ids, at: datetime) -> dict:
            states = {st.skill_id: st for st in self.loop.store.load_skills(learner_id)}
            views = {skill: core.view(st, self.loop.v, at, self.loop.cfg) for skill, st in states.items()}
            ids = set(skill_ids)
            evidence = self.loop.store.skill_evidence_many(learner_id, ids)
            out = {}
            for skill_id in sorted(ids):
                row = views.get(skill_id)
                if row is None:
                    row = core.view(SkillState(learner_id, skill_id), self.loop.v, at, self.loop.cfg)
                out[skill_id] = {**row, **evidence[skill_id],
                                 "seen_items": sorted(states[skill_id].seen) if skill_id in states else []}
            self._cache[(learner_id, at)] = out
            return out

        def due_reviews(self, learner_id: str, at: datetime) -> list[dict]:
            cached = self._cache.get((learner_id, at))
            if cached is not None:
                return [row for row in cached.values() if row["review_due_now"]
                        or row["pending"] == core.REVIEW_CONFIRM]
            return self.loop.due_reviews(learner_id, at)

        def pick(self, learner_id: str, skill_ids, at: datetime, *, excluded_item_ids=(),
                 eligible_item_ids=None) -> dict | None:
            """Use CoreLoop's deterministic chooser to preview one registered question without writing exposure."""
            due = {row["skill_id"] for row in self.loop.due_reviews(learner_id, at)}
            ordered = sorted(set(skill_ids), key=lambda skill: (skill not in due, skill))
            for skill_id in ordered:
                decision = self.loop.preview_question(learner_id, skill_id, at,
                    excluded_item_ids=excluded_item_ids, eligible_item_ids=eligible_item_ids)
                if decision.item_id is not None:
                    return {"skill_id": skill_id, **decision.__dict__}
            return None

    def learning_adapter(self):
        return self.LearningAdapter(self)

    def plan_week(self, onboarding, learner_id: str, at: datetime, *, event_id: str | None = None,
                  event: dict | None = None, week_options=None, spent_minutes=None, today_spent_minutes=None,
                  session_history=None, preset_override=None, planning_options=None) -> dict:
        """Build and atomically persist an availability-aware weekly plan.

        `onboarding` supplies verified Prototype 2 calendar/course facts. CoreLoop evidence is read-only;
        capacity changes and session events are explicit inputs. Reusing an event ID returns its stored response.
        """
        from experiments.core_loop_final.planner import calendar_plan
        from experiments.core_loop_final.planner.weekly import _build, week_start

        event = dict(event or {})
        event_id = event_id or event.get("event_id")
        if not event_id:
            canonical = json.dumps({"learner_id": learner_id, "at": at.isoformat(), "event": event,
                                    "options": _stable(week_options), "spent": spent_minutes,
                                    "today_spent": today_spent_minutes, "session_history": session_history,
                                    "preset": preset_override, "planning": planning_options},
                                   sort_keys=True, default=str)
            event_id = hashlib.sha256(canonical.encode()).hexdigest()
        request_hash = hashlib.sha256(json.dumps({"event": event, "options": _stable(week_options),
            "spent": spent_minutes, "today_spent": today_spent_minutes, "session_history": session_history,
            "preset": preset_override, "planning": planning_options}, sort_keys=True, default=str).encode()).hexdigest()
        start = week_start(at).isoformat()
        with self.store.transaction():
            self.store.lock_week_learner(learner_id)
            previous_event = self.store.get_week_event(learner_id, event_id) if hasattr(self.store, "get_week_event") else None
            if previous_event:
                if previous_event.get("request_hash") != request_hash:
                    raise ValueError("event_id was already used with different weekly planning inputs")
                return previous_event
            previous = self.store.get_week_plan(learner_id, start)
            if previous and at.isoformat() < previous.get("planned_at", ""):
                raise ValueError("cannot replace a newer weekly plan")
            prior_settings = (previous or {}).get("settings", {})
            if preset_override is None:
                preset_override = prior_settings.get("preset_override")
            if planning_options is None:
                planning_options = prior_settings.get("planning_options")
            if week_options is None and prior_settings.get("week_options") is not None:
                from experiments.core_loop_final.planner.weekly import WeekOptions
                week_options = WeekOptions.model_validate(prior_settings["week_options"])
            learning = self.learning_adapter()
            options_data = _stable(week_options) or {}
            latest_availability = self.store.latest_availability(learner_id, at)
            weekly_minutes = latest_availability["weekly_minutes"] if latest_availability else None
            from experiments.core_loop_final.planner import store as p2_store
            from experiments.core_loop_final.planner.weekly import WeekOptions
            active_profile = p2_store.profile_at(onboarding.eng.conn, learner_id, at)
            if week_options is None:
                options_data = dict(active_profile.constraints.get("weekly_plan", {}))
                week_options = WeekOptions.model_validate(options_data)
            def merge_day_overrides(overrides):
                nonlocal week_options, options_data
                week_start_date = week_start(at)
                from datetime import timedelta as _td
                week_end_date = week_start_date + _td(days=6)
                overrides = {day: minutes for day, minutes in (overrides or {}).items()
                             if week_start_date <= (day if hasattr(day, "year") else datetime.fromisoformat(str(day)).date())
                             <= week_end_date}
                if not overrides:
                    return
                options_data = {**options_data,
                    "available_minutes_by_date": {**(options_data.get("available_minutes_by_date") or {}), **overrides}}
                week_options = WeekOptions.model_validate(options_data)
            if event.get("type") == "availability_change":
                day_overrides = event.get("available_minutes_by_date", event.get("day_overrides", {}))
                prior_minutes = weekly_minutes
                if prior_minutes is None:
                    prior_minutes = round(active_profile.hours_per_week * 60) if active_profile.hours_per_week is not None else None
                if "weekly_total_minutes" in event:
                    weekly_minutes = int(event["weekly_total_minutes"])
                elif "weekly_hours" in event:
                    hours = float(event["weekly_hours"])
                    weekly_minutes = round(hours * 60)
                if weekly_minutes is None:
                    raise ValueError("availability change needs weekly_hours, weekly_total_minutes, or a known prior total")
                if weekly_minutes < 0:
                    raise ValueError("weekly availability must be nonnegative")
                event = {**event, "effective_at": at.isoformat(), "previous_weekly_minutes": prior_minutes,
                         "weekly_total_minutes": weekly_minutes, "available_minutes_by_date": day_overrides}
                self.store.save_availability(learner_id, event_id, at, weekly_minutes, day_overrides)
                merge_day_overrides(day_overrides)
            elif latest_availability:
                weekly_minutes = latest_availability["weekly_minutes"]
                day_overrides = latest_availability.get("day_overrides", {})
                merge_day_overrides(day_overrides)
            previous_budget = max(
                prior_settings.get("previous_budget_minutes", 0),
                (previous or {}).get("plan", {}).get("budget_minutes", 0),
                event.get("previous_weekly_minutes") or 0 if event.get("type") == "availability_change" else 0,
            )
            week_end_at = datetime.combine(week_start(at) + timedelta(days=7),
                                           datetime.min.time(), calendar_plan.TIMEZONE)
            week_start_at = datetime.combine(week_start(at), datetime.min.time(), calendar_plan.TIMEZONE)
            manual_sessions = list(self.store.load_week_sessions(learner_id, start))
            observations = list(session_history or [])
            if event.get("type") in ("session_completed", "session_missed", "session_early_stop"):
                observations.append({**event, "event_id": event.get("session_event_id", event_id), "at": event.get("at", at)})
            persisted = []
            answer_ids = self.store.answer_event_ids(learner_id,
                [str(row.get("event_id")) for row in observations if row.get("event_id")])
            for index, observation in enumerate(observations):
                observation = dict(observation)
                kind = observation.get("type") or observation.get("status")
                aliases = {"completed": "session_completed", "missed": "session_missed",
                           "early_stop": "session_early_stop"}
                kind = aliases.get(kind, kind)
                if kind not in ("session_completed", "session_missed", "session_early_stop"):
                    continue
                sid = str(observation.get("event_id") or f"{event_id}:session:{index}")
                observed_at = observation.get("at") or at
                if isinstance(observed_at, str):
                    observed_at = datetime.fromisoformat(observed_at)
                if observed_at.tzinfo is None:
                    raise ValueError("session observation timestamps must be timezone-aware")
                actual = int(observation.get("actual_minutes", observation.get("minutes", 0)) or 0)
                if actual < 0:
                    raise ValueError("session actual minutes must be nonnegative")
                if observed_at > at:
                    raise ValueError("session observations cannot be dated in the future")
                if not (week_start_at <= observed_at.astimezone(calendar_plan.TIMEZONE) < week_end_at):
                    continue
                persisted.append({**observation, "event_id": sid, "type": kind,
                                  "status": observation.get("status", kind.removeprefix("session_")),
                                  "at": observed_at.isoformat(), "actual_minutes": actual,
                                  "spent_minutes": observation.get("spent_minutes", actual),
                                  "actual_focused_minutes": observation.get("actual_focused_minutes", actual),
                                  "week_start": start})
            self.store.save_week_sessions(learner_id, persisted)
            manual_sessions = self.store.load_week_sessions(learner_id, start)
            recent_start = week_start_at - timedelta(days=28)
            recent_manual = self.store.load_recent_week_sessions(learner_id, recent_start, week_end_at)
            answer_sessions = self.store.load_answer_sessions(learner_id, recent_start, week_end_at)
            history_by_id = {row["event_id"]: row for row in answer_sessions}
            history_by_id.update((row["event_id"], row) for row in recent_manual)
            session_history = [history_by_id[key] for key in sorted(history_by_id)]
            answer_ids = {row["event_id"] for row in answer_sessions}
            manual_week_minutes = sum(row.get("actual_minutes", 0) for row in manual_sessions
                                      if row["event_id"] not in answer_ids)
            manual_today_minutes = sum(row.get("actual_minutes", 0) for row in manual_sessions
                if calendar_plan.local(datetime.fromisoformat(row["at"])).date() == calendar_plan.local(at).date())
            if spent_minutes is None:
                since = week_start_at
                end = calendar_plan.local(at) + timedelta(microseconds=1)
                other = options_data.get("other_study_minutes_by_date", {}) or {}
                spent_minutes = self.store.answer_minutes(learner_id, since, end) + manual_week_minutes + sum(
                    int(minutes) for day, minutes in other.items()
                    if week_start(at).isoformat() <= str(day) <= calendar_plan.local(at).date().isoformat())
            else:
                spent_minutes = max(spent_minutes, self.store.answer_minutes(learner_id, week_start_at,
                    calendar_plan.local(at) + timedelta(microseconds=1)) + manual_week_minutes)
            if today_spent_minutes is None:
                local_at = calendar_plan.local(at)
                today_start = datetime.combine(local_at.date(), datetime.min.time(), calendar_plan.TIMEZONE)
                today_end = local_at + timedelta(microseconds=1)
                other = options_data.get("other_study_minutes_by_date", {}) or {}
                today_spent_minutes = self.store.answer_minutes(learner_id, today_start, today_end) + manual_today_minutes + sum(
                    int(minutes) for day, minutes in other.items() if str(day) == local_at.date().isoformat())
            else:
                local_at = calendar_plan.local(at)
                today_start = datetime.combine(local_at.date(), datetime.min.time(), calendar_plan.TIMEZONE)
                today_spent_minutes = max(today_spent_minutes, self.store.answer_minutes(learner_id, today_start,
                    local_at + timedelta(microseconds=1)) + manual_today_minutes)
            plan = _build(onboarding, learner_id, at, learning=learning, week_options=week_options,
                          spent_minutes=spent_minutes, today_spent_minutes=today_spent_minutes,
                          session_history=session_history, preset_override=preset_override,
                          planning_options=planning_options,
                          weekly_budget_minutes=weekly_minutes, previous_budget_minutes=previous_budget)
            scenarios = {}
            for mode in ("PROTECT_CPI", "BALANCED", "GOAL_SPRINT"):
                candidate = _build(onboarding, learner_id, at, plan.get("term_plan"),
                    learning=self.learning_adapter(), week_options=week_options,
                    spent_minutes=spent_minutes, today_spent_minutes=today_spent_minutes,
                    session_history=session_history, preset_override=mode,
                    planning_options=planning_options, weekly_budget_minutes=weekly_minutes,
                    previous_budget_minutes=previous_budget)
                if candidate["budget_minutes"] != plan["budget_minutes"]:
                    raise RuntimeError("scenario previews must use the same weekly budget")
                split = candidate["split"]
                scenarios[mode] = {
                    "requested_mode": mode, "applied_mode": split.get("applied_preset", mode),
                    "locked": mode == "GOAL_SPRINT" and bool(split.get("goal_sprint_lock")),
                    "lock_reason": split.get("goal_sprint_lock") if mode == "GOAL_SPRINT" else None,
                    "budget_minutes": candidate["budget_minutes"],
                    "discretionary_minutes": split.get("discretionary_minutes", 0),
                    "spent_minutes": candidate["spent_minutes"],
                    "academic_minutes": split.get("academic_minutes", 0),
                    "goal_minutes": split.get("goal_minutes", 0),
                    "overlap_minutes": split.get("overlap_minutes", 0),
                    "unallocated_minutes": split.get("unallocated_minutes", 0),
                    "required_shortfall_minutes": candidate.get("required_shortfall_minutes", 0),
                    "blocks": candidate["blocks"], "deferred": candidate.get("deferred", []),
                }
            # Completed minutes survive replans; the scheduler reports remaining blocks and capacity.
            capacity = plan.get("budget_minutes", 0)
            consumed = plan.get("spent_minutes", 0)
            row = {"version": (previous or {}).get("version", 0) + 1, "event_id": event_id,
                   "request_hash": request_hash,
                   "event": event, "planned_at": at.isoformat(), "week_start": start,
                   "versions": {"engine": self.v.item_version, "fsrs": self.v.fsrs_version},
                   "snapshot": {"availability": weekly_minutes if weekly_minutes is not None else event.get("availability"),
                                "capacity_minutes": capacity,
                                "spent_minutes": consumed, "remaining_minutes": max(0, capacity - consumed),
                                "actual_spent_minutes": spent_minutes,
                                "today_actual_spent_minutes": today_spent_minutes,
                                "session_history": session_history or [],
                                "skills": learning.snapshot(learner_id,
                                    {b.get("skill_id") for b in plan.get("blocks", []) if b.get("skill_id")}, at)},
                   "settings": {"preset_override": preset_override, "planning_options": _stable(planning_options),
                                "week_options": _stable(week_options), "previous_budget_minutes": previous_budget},
                   "plan": plan, "scenarios": scenarios}
            return self.store.save_week_plan(learner_id, start, event_id, row)

    def answer_and_replan(self, onboarding, answer: AnswerEvent, *, week_options=None, session_history=None,
                          preset_override=None, planning_options=None) -> dict:
        """Validate a scheduled CoreLoop item, record it, and replan atomically."""
        from experiments.core_loop_final.planner import calendar_plan
        from experiments.core_loop_final.planner.weekly import week_start

        start = week_start(answer.at).isoformat()
        with self.store.transaction():
            self.store.lock_week_learner(answer.learner_id)
            if self.store.event_logged(answer.event_id):
                previous = self.store.get_week_event(answer.learner_id, answer.event_id)
                if previous:
                    return previous["answer_and_replan"]
            current = self.store.get_week_plan(answer.learner_id, start)
            if not current:
                raise ValueError("build the weekly plan before submitting a planned answer")
            planned_at = datetime.fromisoformat(current["planned_at"])
            if answer.at < planned_at:
                raise ValueError("answer precedes the current weekly plan")
            matching = [block for block in current["plan"].get("blocks", [])
                        if block.get("item_id") == answer.item_id and block.get("skill_id") == answer.skill_id
                        and block.get("source") == "kg_questions"]
            if not matching:
                raise ValueError("question is not scheduled in the current weekly plan")
            block = matching[0]
            scheduled_mode = block.get("mode")
            if scheduled_mode and scheduled_mode.lower() != answer.mode.lower():
                raise ValueError("answer mode does not match the scheduled question mode")
            scheduled_day = block.get("study_date")
            if scheduled_day and calendar_plan.local(answer.at).date().isoformat() < scheduled_day:
                raise ValueError("question is scheduled for a later day")
            answer_result = self.record_answer(answer)
            actual_minutes = ((answer.active_ms or 0) + 59999) // 60000
            plan_result = self.plan_week(onboarding, answer.learner_id, answer.at, event_id=answer.event_id,
                event={"type": "session_completed", "answer_event_id": answer.event_id,
                       "skill_id": answer.skill_id, "item_id": answer.item_id,
                       "actual_minutes": actual_minutes}, week_options=week_options,
                session_history=session_history, preset_override=preset_override,
                planning_options=planning_options)
            result = {"answer": answer_result, "replan": plan_result}
            self.store.attach_week_event_result(answer.learner_id, answer.event_id, result)
            return result

    def due_reviews(self, learner_id: str, now: datetime) -> list[dict]:
        """Proven skills with a due FSRS review or a pending review check, most overdue first."""
        out = [s for s in self.states(learner_id, now) if s["review_due_now"] or s["pending"] == core.REVIEW_CONFIRM]
        return sorted(out, key=lambda s: s["review_due_at"] or "")

    def next_skill(self, learner_id: str, ordered_skills: list[str], prerequisites: dict[str, list[str]],
                   now: datetime, prereq_bar: float = 0.60) -> str | None:
        """Due reviews first, then first unproven skill whose prerequisites are proven or above the bar.
        With cfg.stuck_redirect, a stuck skill is replaced by its first unproven prerequisite; with none, a stuck skill
        answered today is set aside for later in the order and returned only when nothing else qualifies. Off, a stuck
        skill is returned like any other."""
        due = self.due_reviews(learner_id, now)
        if due:
            return due[0]["skill_id"]
        views = {s["skill_id"]: s for s in self.states(learner_id, now)}
        set_aside = None
        for sk in ordered_skills:
            if views.get(sk, {}).get("status") == "proven":
                continue
            if all(views.get(p, {}).get("status") == "proven"
                   or views.get(p, {}).get("mastery_score", 0) >= prereq_bar
                   for p in prerequisites.get(sk, [])):
                if self.cfg.stuck_redirect and views.get(sk, {}).get("stuck"):
                    # wheel-spinning: practice on sk keeps missing, so send the learner to an unproven prerequisite
                    unproven = [p for p in prerequisites.get(sk, []) if views.get(p, {}).get("status") != "proven"]
                    if unproven:
                        return unproven[0]
                    last = views.get(sk, {}).get("last_at")
                    if last and datetime.fromisoformat(last).date() == now.date():
                        # stuck and answered today: rest it, move on, and offer it again on a later day
                        set_aside = set_aside or sk
                        continue
                return sk
        return set_aside

    def stuck_skills(self, learner_id: str, now: datetime) -> list[str]:
        """Skills flagged stuck (see stuck.is_stuck), in skill order."""
        return sorted(s["skill_id"] for s in self.states(learner_id, now) if s["stuck"])

    def revision_plan(self, learner_id: str, exams, topics, availability, now: datetime, *,
                      target_grade: str = "A") -> dict:
        """A day-by-day revision plan before each exam (revision.plan), from the learner's stored skill states.
        topics: course -> skills, from the knowledge graph (revision.course_topics). Read-only: nothing is saved."""
        from .revision import plan
        with self.store.transaction():
            states = {st.skill_id: st for st in self.store.load_skills(learner_id)}
        return plan(exams, topics, states, availability, now, target_grade=target_grade,
                    weights=self.v.fsrs_weights)

    def save_exam_timetable(self, learner_id: str, exams, target_grade: str | None, now: datetime,
                            known_courses: set[str] | None = None) -> dict:
        """Replace the learner's exam timetable (and target grade, when given). known_courses: courses the
        knowledge graph has topics for; an exam on any other course is refused."""
        from .revision import GRADE_TARGETS
        ids = [e.id for e in exams]
        if not exams:
            raise ValueError("the timetable needs at least one exam")
        if len(ids) != len(set(ids)):
            raise ValueError("exam ids must be unique")
        if target_grade is not None and target_grade not in GRADE_TARGETS:
            raise ValueError(f"target grade must be one of {', '.join(GRADE_TARGETS)}, not {target_grade!r}")
        if known_courses is not None:
            unknown = sorted({e.course_id for e in exams} - set(known_courses))
            if unknown:
                raise ValueError(f"no topics in the knowledge graph for course(s): {', '.join(unknown)}")
        with self.store.transaction():
            self.store.save_exams(learner_id, [{"id": e.id, "course_id": e.course_id, "starts_at": e.starts_at,
                                                "ends_at": e.ends_at} for e in exams], now)
            if target_grade is not None:
                self.store.save_revision_target(learner_id, target_grade, now)
        return self.exam_timetable(learner_id)

    def exam_timetable(self, learner_id: str) -> dict:
        with self.store.transaction():
            exams = self.store.load_exams(learner_id)
            grade = self.store.load_revision_target(learner_id)
        return {"exams": [{"id": e["id"], "course_id": e["course_id"], "starts_at": e["starts_at"].isoformat(),
                           "ends_at": e["ends_at"].isoformat()} for e in exams], "target_grade": grade}

    def revision_plan_for(self, learner_id: str, now: datetime, topics_fn, *, availability=None,
                          target_grade: str | None = None, prereqs_fn=None) -> dict:
        """The revision plan from everything stored about the learner: the saved timetable and target grade, skill
        states (mastery, FSRS card, stuck), the weekly-plan availability and the knowledge graph's prerequisites.
        topics_fn(course_ids) -> {course: skills} (revision.course_topics over the KG). Arguments override the
        stored target and availability. prereqs_fn(skill) -> prerequisite skills, default the loop's prereq_fn;
        pass the KG's (planner.store.KG.prereqs) so ids match the course topics. Read-only."""
        from .revision import Exam, availability_from, plan
        with self.store.transaction():
            rows = self.store.load_exams(learner_id)
            stored_grade = self.store.load_revision_target(learner_id)
            # Saved weekly hours come with the weekly-plan bridge; a store without them needs `availability`.
            saved = getattr(self.store, "latest_availability", None)
            saved_time = saved(learner_id, now) if saved else None
            states = {st.skill_id: st for st in self.store.load_skills(learner_id)}
        if not rows:
            raise ValueError("no exam timetable saved for this learner")
        exams = [Exam(**r) for r in rows]
        topics = topics_fn(sorted({e.course_id for e in exams}))
        if availability is None:
            last = max(e.starts_at.date() for e in exams)
            availability = availability_from(saved_time, now.date(), last) if last >= now.date() else {}
            if saved_time is None:
                raise ValueError("no study time known: send available_minutes_by_date or set weekly availability")
        skills = sorted({sk for c in topics.values() for sk in c})
        prereqs_fn = prereqs_fn or getattr(self, "prereq_fn", None)
        prereqs = {sk: list(prereqs_fn(sk)) for sk in skills} if prereqs_fn else {}
        grade = target_grade or stored_grade or "A"
        out = plan(exams, topics, states, availability, now, target_grade=grade, weights=self.v.fsrs_weights,
                   prerequisites=prereqs)
        out["target_grade_source"] = "request" if target_grade else "saved" if stored_grade else "default"
        return out


def _stable(value):
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "__dict__"):
        return value.__dict__
    return value


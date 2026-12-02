"""Shadow reads used by admin and evals."""

from contextlib import contextmanager, suppress
from datetime import timedelta

from fastapi import APIRouter, HTTPException
from psycopg.errors import UndefinedTable

from prototype.api import engine as live, flags, kg_read
from prototype.api.engine2 import item_params, mastery, picker, shadow, store
from prototype.api.engine2.engine import Engine

router = APIRouter(prefix="/engine2", tags=["engine2-shadow"])
PROOF_WORD = {"new": "Not started", "practising": "In progress", "proven": "Proven", "due": "Shaky"}


@contextmanager
def _lab_read():
    with shadow.connect() as conn, conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        yield conn


def _lab_engine(conn):
    return Engine(conn, migrate=False, seed_all=False, read_only=True, initialize_versions=False)


def _live_student(sid):
    world = live.world()
    if sid not in world.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return world


def _ordered_units(catalog, skills):
    return list({catalog[skill].id: catalog[skill] for skill in skills if skill in catalog}.values())


def _band(raw):
    if raw is None:
        return None
    if raw <= 7:
        return "easy"
    return "medium" if raw <= 11 else "hard"


def _level(state, status, evidence, bands, now):
    if status in {mastery.PROVEN, mastery.DUE}:
        if status == mastery.PROVEN:
            review_window = max(state.memory.last_review_at if state.memory else now, now - timedelta(days=120))
            hard_passes = {q: mode for q, mode, at, passed in evidence
                           if passed and bands.get(q) == "hard" and q in state.passed_items and at >= review_window}
            if len(hard_passes) >= 2 and any(mode in {"M3", "M4", "mixed"} for mode in hard_passes.values()):
                return "Advanced"
        return "Intermediate"
    return "Beginner" if len(state.passed_items) >= 2 else None


@router.get("/{sid}/state")
def state(sid: str):
    world = _live_student(sid)
    _, plan = world.latest(sid)
    goal = world.kg.goals[world.profile(sid).goal_id]
    now = shadow.live_at(world.clock(sid))
    with suppress(UndefinedTable, store.MissingActiveVersion), _lab_read() as conn:
        engine = _lab_engine(conn)
        catalog = engine.kg.units(engine.cfg.practice_units)
        saved = store.load_states(conn, sid, unit=True)
        ordered = _ordered_units(catalog, [b["micro"] for b in plan["week"]["blocks"]] + sorted(goal.targets))
        units = {unit.id: unit for unit in ordered}
        units.update({unit.id: unit for unit in catalog.values() if unit.id in saved and unit.id not in units})
        calibrated, _ = store.item_version(conn, engine.item_version)
        bank = store.bank_metadata(conn, {item for unit in units.values() for item in unit.item_ids})
        history = store.unit_evidence(conn, sid)
        scale = store.student_scale(conn, sid)
        summary, calibration = [], {}
        for unit in units.values():
            saved_state = saved.get(unit.id)
            if saved_state is None:
                b = item_params.b_ref([engine.core.items.b(q) for q in unit.item_ids], [])
                saved_state = mastery.SkillState(sid, unit.id, b, engine.cfg.var_max, b)
            view = engine.core.view(saved_state, now, scale)
            per_item = item_params.calibration(unit.item_ids, calibrated)
            bands = {q: _band(bank[q]["raw"]) for q in unit.item_ids if q in bank}
            evidence = history.get(unit.id, [])
            summary.append({"id": unit.id, "name": unit.name,
                            "level": _level(saved_state, view.status, evidence, bands, now),
                            "proof_word": PROOF_WORD[view.status], "mastery": view.mastery,
                            "last_evidence_at": evidence[-1][2] if evidence else None})
            calibration[unit.id] = per_item
        return {"units": summary, "calibration": {"version": engine.item_version, "units": calibration}}
    return {"units": [], "calibration": {"version": None, "units": {}}}


@router.get("/{sid}/next")
def next_item(sid: str):
    world = _live_student(sid)
    _, plan = world.latest(sid)
    now = shadow.live_at(world.clock(sid))
    with suppress(UndefinedTable, store.MissingActiveVersion), _lab_read() as conn:
        engine = _lab_engine(conn)
        catalog = engine.kg.units(engine.cfg.practice_units)
        units = _ordered_units(catalog, [block["micro"] for block in plan["week"]["blocks"]])
        saved = store.load_states(conn, sid, unit=True)
        bank = store.bank_metadata(conn, {item for unit in units for item in unit.item_ids})
        version = store.bank_version(conn)
        seen = store.seen_items(conn, sid)
        for e in world.store.events(sid):
            at = shadow.live_at(e.timestamp_days)
            if at > now - timedelta(days=14):
                q = kg_read.question_id(e.item_id)
                seen[q] = max(at, seen.get(q, at))
        for q, day in conn.execute("SELECT question_id, day FROM p1_shown WHERE student_id = %s", (sid,)):
            at = shadow.live_at(day)
            seen[q] = max(at, seen.get(q, at))
        held = flags.held_questions(sid)
        retired = {row[0] for row in conn.execute("SELECT question_id FROM p1_retired_questions")}
        first = {"unit": None, "item_ids": [], "reason": "no_items"}
        for unit in units:
            s = saved.get(unit.id)
            theta = s.theta if s else item_params.b_ref([engine.core.items.b(q) for q in unit.item_ids], [])
            candidates = [picker.Candidate(q, engine.cfg.a_default, engine.core.items.b(q),
                                           item_params.guess_floor(row["format"], row["options"], engine.cfg),
                                           row["trust"], row["version"] if row["version"] is not None else version,
                                           row["needs_figure"], _band(row["raw"]))
                          for q in unit.item_ids if (row := bank.get(q)) and q not in held and q not in retired]
            reviewing = s is not None and mastery.status_at(s, now) == mastery.DUE
            item, reason = picker.pick(sid, unit.id, theta, candidates, version, now, seen=seen,
                                       intent="review" if reviewing else "practise",
                                       proof_items=s.passed_items if reviewing else ())
            if item is not None:
                return {"unit": unit.id, "item_ids": [item], "reason": reason}
            if first["unit"] is None:
                first = {"unit": unit.id, "item_ids": [], "reason": reason}
        return first
    return {"unit": None, "item_ids": [], "reason": "no_items"}


@router.get("/shadow")
def verdicts(limit: int = 100):
    values = []
    with suppress(UndefinedTable), _lab_read() as conn:
        values = conn.execute(
            """SELECT v1.student_id, v2.detail->'event_id', v1.proven, v2.proven
               FROM p2_shadow_verdicts v1 JOIN p2_shadow_verdicts v2 USING (student_id, unit_id, at)
               WHERE v1.rule = 'v1' AND v2.rule = 'v2'
               ORDER BY v2.at DESC, v2.student_id, v2.unit_id LIMIT %s""", (max(0, min(limit, 500)),),
        ).fetchall()
    rows = [{"sid": sid, "event_id": event, "v1": v1, "v2": v2, "agree": v1 == v2}
            for sid, event, v1, v2 in values]
    agree = sum(r["agree"] for r in rows)
    v2_proven = sum(r["v2"] for r in rows)
    discordant_proven = sum(r["v2"] and not r["v1"] for r in rows)
    # The shadow table compares with v1. The e12 harness supplies independent truth labels.
    return {"rows": rows, "agree_rate": agree / len(rows) if rows else 0.0,
            "false_proven_rate": discordant_proven / v2_proven if v2_proven else 0.0}

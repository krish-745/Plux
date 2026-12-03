"""Generate a complete, engine-agnostic simulated learner dataset matching SIMULATED_LEARNER_DATA_SPEC.md."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from experiments.prototype_2.simulated_learner_data.archetypes import (
    ARCHETYPES,
    LearnerCognitiveProfile,
    sample_learner_profile,
)
from experiments.prototype_2.simulated_learner_data.learner_model import (
    REFERENCE_SCALE_ID,
    QuestionBank,
    SimulatedLearnerEnvironment,
    advance_decay,
    fmt_utc,
    init_skill_states,
    parse_utc,
    reference_mastery_prob,
)


DATASET_SCHEMA_VERSION = "1.0.0"
DATASET_ID = "funda-independent-learner-benchmark"
DATASET_VERSION = "1.0.0"
DEFAULT_SEED = 20261203
BASE_EPOCH = datetime(2026, 1, 5, 8, 0, 0, tzinfo=timezone.utc)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_jsonl(path: Path, rows: list[dict]) -> int:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def _self_report_value(
    avg_initial_c: float,
    profile: LearnerCognitiveProfile,
    rng: random.Random,
) -> str | None:
    """Derive synthetic self-report string or null based on latent level + bias."""
    if rng.random() < profile.unreported_self_prob:
        return None
    if profile.archetype not in ("miscalibrated_overconfident", "miscalibrated_underconfident") and rng.random() < 0.14:
        return "unknown"

    perceived = avg_initial_c + 0.45 * profile.self_report_bias + rng.gauss(0.0, 0.08)
    if perceived < 0.28:
        return "beginner"
    if perceived < 0.56:
        return "intermediate"
    return "advanced"


@dataclass
class _CasePlan:
    case_id: str
    learner_id: str
    split: str
    starts_at: datetime
    ends_at: datetime
    courses: tuple[str, ...]
    course_entries: list[dict]
    blackout_week: int | None
    case_seed: int


def _build_cohort(
    bank: QuestionBank,
    n_dev: int,
    n_eval: int,
    seed: int,
) -> tuple[list[dict], list[LearnerCognitiveProfile], list[_CasePlan]]:
    """Build stratified synthetic learners, private profiles, and benchmark cases."""
    rng = random.Random(seed)
    learners: list[dict] = []
    profiles: list[LearnerCognitiveProfile] = []
    case_plans: list[_CasePlan] = []

    splits_counts = [("development", n_dev), ("evaluation", n_eval)]
    learner_idx = 0
    case_idx = 0

    for split, count in splits_counts:
        # Stratified archetype assignment so both dev and eval span all 15 archetypes
        archetypes_list = [ARCHETYPES[i % len(ARCHETYPES)] for i in range(count)]
        rng.shuffle(archetypes_list)

        # ~20% of learners in each split get 2 cases; rest get 1 case
        n_two_case = max(1, count // 5)
        two_case_flags = [True] * n_two_case + [False] * (count - n_two_case)
        rng.shuffle(two_case_flags)

        for i in range(count):
            learner_idx += 1
            lid = f"lrn_{learner_idx:04d}"
            arch = archetypes_list[i]
            p_seed = seed * 10007 + learner_idx * 97
            profile = sample_learner_profile(lid, split, arch, bank.skills, p_seed)
            learners.append({"learner_id": lid, "split": split})
            profiles.append(profile)

            start_offset_days = (learner_idx * 3) % 14
            t0 = BASE_EPOCH + timedelta(days=start_offset_days)

            if two_case_flags[i]:
                # Case 1: CSX09 (or both), Case 2: CSX07 (or both) after a break
                first_course = "CSX09" if learner_idx % 2 == 0 else "CSX07"
                second_course = "CSX07" if first_course == "CSX09" else "CSX09"

                case_idx += 1
                c1_start = t0
                c1_end = c1_start + timedelta(days=74)
                c1_courses = (first_course,)
                case_plans.append(
                    _CasePlan(
                        case_id=f"case_{case_idx:04d}",
                        learner_id=lid,
                        split=split,
                        starts_at=c1_start,
                        ends_at=c1_end,
                        courses=c1_courses,
                        course_entries=[],
                        blackout_week=4 if rng.random() < 0.25 else None,
                        case_seed=p_seed + 11,
                    )
                )

                case_idx += 1
                c2_start = c1_end + timedelta(days=10)
                c2_end = c2_start + timedelta(days=74)
                c2_courses = (second_course,) if rng.random() < 0.6 else ("CSX09", "CSX07")
                case_plans.append(
                    _CasePlan(
                        case_id=f"case_{case_idx:04d}",
                        learner_id=lid,
                        split=split,
                        starts_at=c2_start,
                        ends_at=c2_end,
                        courses=c2_courses,
                        course_entries=[],
                        blackout_week=5 if rng.random() < 0.25 else None,
                        case_seed=p_seed + 29,
                    )
                )
            else:
                case_idx += 1
                mode_roll = rng.random()
                if mode_roll < 0.10:
                    courses = ("CSX09",)
                elif mode_roll < 0.20:
                    courses = ("CSX07",)
                else:
                    courses = ("CSX09", "CSX07")
                c_end = t0 + timedelta(days=74)
                case_plans.append(
                    _CasePlan(
                        case_id=f"case_{case_idx:04d}",
                        learner_id=lid,
                        split=split,
                        starts_at=t0,
                        ends_at=c_end,
                        courses=courses,
                        course_entries=[],
                        blackout_week=rng.choice([3, 4, 5]) if rng.random() < 0.28 else None,
                        case_seed=p_seed + 17,
                    )
                )

    return learners, profiles, case_plans


def _populate_course_entries(
    case_plans: list[_CasePlan],
    profile_by_id: dict[str, LearnerCognitiveProfile],
    bank: QuestionBank,
    seed: int,
) -> list[dict]:
    """Create course_entries.jsonl records with simultaneous and staggered entry times."""
    rng = random.Random(seed + 101)
    entries: list[dict] = []

    for cp in case_plans:
        prof = profile_by_id[cp.learner_id]
        init_states = init_skill_states(prof, bank, cp.courses, cp.starts_at, cp.case_seed)
        staggered = len(cp.courses) == 2 and rng.random() < 0.28
        order_courses = list(cp.courses)
        if staggered and rng.random() < 0.5:
            order_courses.reverse()

        for idx, cid in enumerate(order_courses):
            delay_days = 0 if (idx == 0 or not staggered) else rng.randint(12, 20)
            entered_at = cp.starts_at + timedelta(days=delay_days)
            c_skills = bank.skills_by_course[cid]
            avg_c = sum(init_states[s].conceptual for s in c_skills) / len(c_skills)
            sr = _self_report_value(avg_c, prof, rng)
            rec = {
                "case_id": cp.case_id,
                "course_id": cid,
                "entered_at": fmt_utc(entered_at),
                "self_report": sr,
            }
            entries.append(rec)
            cp.course_entries.append(rec)
    return entries


def _build_availability_and_checkpoints(
    cp: _CasePlan,
    prof: LearnerCognitiveProfile,
    bank: QuestionBank,
    global_holdout_usage: dict[str, int],
    rng: random.Random,
    win_counter: list[int],
    asgn_counter: list[int],
) -> tuple[list[dict], list[dict], list[dict]]:
    """Build study windows and held-out checkpoint assignments for one case."""
    windows: list[dict] = []
    # Checkpoints schedule (outside study windows; study windows run weeks 0..7, days 1..54)
    ckpt_specs = [
        ("baseline", cp.starts_at + timedelta(hours=2), cp.starts_at + timedelta(hours=7), 12),
        ("interim", cp.starts_at + timedelta(days=26, hours=1), cp.starts_at + timedelta(days=26, hours=7), 16),
        ("final", cp.starts_at + timedelta(days=55, hours=1), cp.starts_at + timedelta(days=55, hours=7), 20),
        ("delayed", cp.starts_at + timedelta(days=71, hours=1), cp.starts_at + timedelta(days=71, hours=7), 14),
    ]

    # Study windows on days 1..53 (excluding checkpoint days 26 and blackout week)
    slot_hours = [(10, 0), (14, 30), (18, 0), (20, 0)]
    for week in range(8):
        if cp.blackout_week is not None and week == cp.blackout_week:
            continue  # Deliberate period with NO availability record
        days_in_week = sorted(rng.sample(range(7), k=rng.randint(4, 6)))
        for d in days_in_week:
            day_offset = week * 7 + d
            if day_offset < 1 or day_offset >= 54 or day_offset == 26:
                continue
            hr, mn = rng.choice(slot_hours)
            opens_at = (cp.starts_at + timedelta(days=day_offset)).replace(hour=hr, minute=mn, second=0, microsecond=0)
            if opens_at < cp.starts_at or opens_at >= cp.ends_at - timedelta(hours=2):
                continue
            span_mins = rng.choice([50, 65, 80, 95])
            closes_at = opens_at + timedelta(minutes=span_mins)
            avail_mins = min(span_mins, rng.choice([35, 45, 50, 60, 65]))
            win_counter[0] += 1
            windows.append({
                "window_id": f"win_{win_counter[0]:06d}",
                "case_id": cp.case_id,
                "opens_at": fmt_utc(opens_at),
                "closes_at": fmt_utc(closes_at),
                "available_ms": avail_mins * 60 * 1000,
            })

    # Held-out questions pool grouped by (course_id, band)
    holdout_by_cb: dict[tuple[str, str], list[dict]] = {}
    for q in bank.questions:
        if q["split"] == "holdout":
            holdout_by_cb.setdefault((q["course_id"], q["band"]), []).append(q)

    used_qids_in_case: set[str] = set()
    assignments: list[dict] = []
    checkpoint_metas: list[dict] = []
    ckpt_id_by_kind: dict[str, str] = {}

    entered_map = {e["course_id"]: parse_utc(e["entered_at"]) for e in cp.course_entries}

    for kind, opens_at, closes_at, n_items in ckpt_specs:
        active_courses = sorted(cid for cid, ent_at in entered_map.items() if ent_at <= opens_at)
        if not active_courses:
            continue
        ckpt_id = f"ckpt_{cp.case_id}_{kind}"
        ckpt_id_by_kind[kind] = ckpt_id

        # Pick questions stratified across active courses and easy/medium/hard bands,
        # prioritizing least-used held-out questions globally so all 720 holdout items get exercised.
        chosen_qs: list[dict] = []
        bands = ("easy", "medium", "hard")

        # Explicitly include an MSQ held-out question for CSX07 cases in interim/final/delayed
        if "CSX07" in active_courses and kind in ("interim", "final"):
            msq_cands = [
                q for q in holdout_by_cb.get(("CSX07", "hard"), [])
                if q["format"] == "msq" and q["id"] not in used_qids_in_case
            ]
            if msq_cands:
                pick = min(msq_cands, key=lambda q: (global_holdout_usage.get(q["id"], 0), rng.random()))
                chosen_qs.append(pick)
                used_qids_in_case.add(pick["id"])
                global_holdout_usage[pick["id"]] = global_holdout_usage.get(pick["id"], 0) + 1

        slot_idx = 0
        while len(chosen_qs) < n_items:
            cid = active_courses[slot_idx % len(active_courses)]
            band = bands[(slot_idx // len(active_courses)) % len(bands)]
            slot_idx += 1
            cands = [q for q in holdout_by_cb[(cid, band)] if q["id"] not in used_qids_in_case]
            if not cands:
                cands = [
                    q for b in bands for q in holdout_by_cb[(cid, b)] if q["id"] not in used_qids_in_case
                ]
            if not cands:
                break
            # Prefer skills not yet represented at this checkpoint, and least-used global holdout questions
            ckpt_skills = {q["skill_id"] for q in chosen_qs}
            cands.sort(key=lambda q: (
                1 if q["skill_id"] in ckpt_skills else 0,
                global_holdout_usage.get(q["id"], 0),
                rng.random(),
            ))
            pick = cands[0]
            chosen_qs.append(pick)
            used_qids_in_case.add(pick["id"])
            global_holdout_usage[pick["id"]] = global_holdout_usage.get(pick["id"], 0) + 1

        ref_ckpt = ckpt_id_by_kind.get("final") or ckpt_id_by_kind.get("interim") if kind == "delayed" else None
        ckpt_asgns: list[dict] = []
        for q in chosen_qs:
            asgn_counter[0] += 1
            rec = {
                "assignment_id": f"asgn_{asgn_counter[0]:06d}",
                "case_id": cp.case_id,
                "checkpoint_id": ckpt_id,
                "checkpoint_kind": kind,
                "opens_at": fmt_utc(opens_at),
                "closes_at": fmt_utc(closes_at),
                "question_id": q["id"],
            }
            if ref_ckpt is not None:
                rec["reference_checkpoint_id"] = ref_ckpt
            assignments.append(rec)
            ckpt_asgns.append(rec)

        checkpoint_metas.append({
            "checkpoint_id": ckpt_id,
            "checkpoint_kind": kind,
            "opens_at": opens_at,
            "closes_at": closes_at,
            "assignments": ckpt_asgns,
        })

    return windows, assignments, checkpoint_metas


def _select_practice_question(
    case_skills_topo: list[str],
    entered_map: dict[str, datetime],
    now: datetime,
    states: dict,
    practice_by_sb: dict[tuple[str, str], list[dict]],
    global_practice_usage: dict[str, int],
    seen_practice_qids: list[str],
    q_history_meta: dict[str, dict],
    bank: QuestionBank,
    rng: random.Random,
    session_seen_skills: set[str],
) -> dict | None:
    """Engine-agnostic curriculum driver selecting the next practice question."""
    active_skills = [
        sid for sid in case_skills_topo
        if entered_map.get(bank.skill_by_id[sid]["course_id"], now + timedelta(days=1)) <= now
    ]
    if not active_skills:
        return None

    # ~11% chance to re-present a previously seen practice question (subsequent presentation test!)
    revisit_cands = [
        qid for qid in seen_practice_qids
        if q_history_meta[qid]["last_seen_day"] != now.date().isoformat()
        and (
            q_history_meta[qid]["needs_revisit"]
            or (now - q_history_meta[qid]["last_seen_at"]).total_seconds() >= 3 * 86400
        )
    ]
    if revisit_cands and rng.random() < 0.13:
        # Prioritize previously missed / not_covered / skipped items or spaced review
        revisit_cands.sort(key=lambda qid: (
            0 if q_history_meta[qid]["needs_revisit"] else 1,
            q_history_meta[qid]["presentations"],
            rng.random(),
        ))
        return bank.question_by_id[revisit_cands[0]]

    # Pick a skill following spiral curriculum progression (preferring skills not yet done in this session)
    candidates = [s for s in active_skills if s not in session_seen_skills] or active_skills
    # Compute syllabus target index progressing across 54 study days
    earliest_entry = min(entered_map[c] for c in entered_map if entered_map[c] <= now)
    days_active = max(0.0, (now - earliest_entry).total_seconds() / 86400.0)
    progress = min(1.0, (days_active + 3.0) / 48.0)
    frontier_idx = max(2, int(len(active_skills) * progress))
    syllabus_pool = candidates[: max(3, min(len(candidates), frontier_idx + 2))]

    # Mix spiral frontier focus (65%), spaced review of earlier studied skills (25%), and exploratory stretch (10%)
    r_pick = rng.random()
    if r_pick < 0.65:
        sid = rng.choice(syllabus_pool[-max(3, len(syllabus_pool) // 2) :])
    elif r_pick < 0.90:
        studied = [s for s in candidates if states[s].has_been_studied]
        sid = rng.choice(studied) if studied else rng.choice(syllabus_pool)
    else:
        sid = rng.choice(candidates)

    # Pick difficulty band softly aligned with curriculum progression + variance
    st = states[sid]
    c_est = st.conceptual
    roll = rng.random()
    if c_est < 0.35:
        band = "easy" if roll < 0.65 else ("medium" if roll < 0.92 else "hard")
    elif c_est < 0.65:
        band = "medium" if roll < 0.55 else ("easy" if roll < 0.80 else "hard")
    else:
        band = "hard" if roll < 0.52 else ("medium" if roll < 0.88 else "easy")

    pool = practice_by_sb.get((sid, band), [])
    if not pool:
        pool = [q for b in ("easy", "medium", "hard") for q in practice_by_sb.get((sid, b), [])]
    if not pool:
        return None

    # Prefer unseen in this case, and globally least-used so full practice bank is well covered
    seen_set = set(seen_practice_qids)
    pool_sorted = sorted(
        pool,
        key=lambda q: (
            1 if q["id"] in seen_set else 0,
            0 if q["format"] == "msq" else 1,
            global_practice_usage.get(q["id"], 0),
            rng.random(),
        ),
    )
    return pool_sorted[0]


def generate_release(
    bank_dir: Path,
    out_dir: Path,
    n_dev: int = 40,
    n_eval: int = 80,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Generate the complete simulated learner benchmark release in `out_dir`."""
    bank = QuestionBank(bank_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    practice_by_sb: dict[tuple[str, str], list[dict]] = {}
    for q in bank.questions:
        if q["split"] == "practice":
            practice_by_sb.setdefault((q["skill_id"], q["band"]), []).append(q)

    learners, profiles, case_plans = _build_cohort(bank, n_dev, n_eval, seed)
    profile_by_id = {p.learner_id: p for p in profiles}
    course_entries = _populate_course_entries(case_plans, profile_by_id, bank, seed)

    env = SimulatedLearnerEnvironment(
        bank=bank,
        profiles_by_case={
            cp.case_id: (profile_by_id[cp.learner_id], cp.starts_at, cp.courses, cp.case_seed)
            for cp in case_plans
        },
    )

    cases_rows: list[dict] = []
    availability_rows: list[dict] = []
    assignments_rows: list[dict] = []
    sessions_rows: list[dict] = []
    opportunities_rows: list[dict] = []
    events_rows: list[dict] = []
    private_ref_rows: list[dict] = []

    win_counter = [0]
    asgn_counter = [0]
    ses_counter = [0]
    opp_counter = [0]
    global_holdout_usage: dict[str, int] = {}
    global_practice_usage: dict[str, int] = {}

    for cp in case_plans:
        rng = random.Random(cp.case_seed + 503)
        prof = profile_by_id[cp.learner_id]
        trace_id = f"trace_ref_{cp.case_id}"

        cases_rows.append({
            "case_id": cp.case_id,
            "learner_id": cp.learner_id,
            "starts_at": fmt_utc(cp.starts_at),
            "ends_at": fmt_utc(cp.ends_at),
        })

        windows, case_asgns, ckpt_metas = _build_availability_and_checkpoints(
            cp, prof, bank, global_holdout_usage, rng, win_counter, asgn_counter
        )
        availability_rows.extend(windows)
        assignments_rows.extend(case_asgns)

        # Timeline merge: interleave study windows and checkpoints in chronological order
        timeline_items: list[tuple[datetime, str, dict]] = []
        for w in windows:
            timeline_items.append((parse_utc(w["opens_at"]), "window", w))
        for cm in ckpt_metas:
            timeline_items.append((cm["opens_at"], "checkpoint", cm))
        timeline_items.sort(key=lambda x: (x[0], 0 if x[1] == "checkpoint" else 1))

        states = init_skill_states(prof, bank, cp.courses, cp.starts_at, cp.case_seed)
        entered_map = {e["course_id"]: parse_utc(e["entered_at"]) for e in cp.course_entries}
        case_skills_topo = bank.topo_order(cp.courses)

        # Record private reference state at case starts_at for active skills (or all case skills)
        for sid in case_skills_topo:
            private_ref_rows.append({
                "case_id": cp.case_id,
                "skill_id": sid,
                "observed_at": fmt_utc(cp.starts_at),
                "reference_scale_id": REFERENCE_SCALE_ID,
                "reference_value": round(reference_mastery_prob(states, prof, bank, sid), 6),
            })

        case_opps: list[dict] = []
        case_evts: list[dict] = []
        ses_kind_map: dict[str, str] = {}
        seen_practice_qids: list[str] = []
        q_history_meta: dict[str, dict] = {}

        for _, item_kind, obj in timeline_items:
            if item_kind == "checkpoint":
                ckpt_open: datetime = obj["opens_at"]
                ckpt_close: datetime = obj["closes_at"]
                advance_decay(states, prof, ckpt_open)

                # Snapshot private reference at every checkpoint open time for all case skills
                for sid in case_skills_topo:
                    private_ref_rows.append({
                        "case_id": cp.case_id,
                        "skill_id": sid,
                        "observed_at": fmt_utc(ckpt_open),
                        "reference_scale_id": REFERENCE_SCALE_ID,
                        "reference_value": round(reference_mastery_prob(states, prof, bank, sid), 6),
                    })

                # Small chance (~3%) learner completely skips/misses an interim or delayed checkpoint
                if obj["checkpoint_kind"] in ("interim", "delayed") and rng.random() < 0.035:
                    continue

                ses_counter[0] += 1
                ses_id = f"ses_{ses_counter[0]:06d}"
                ses_kind_map[ses_id] = "assessment"
                ses_start = ckpt_open + timedelta(minutes=rng.randint(5, 35))
                total_ckpt_ms = int((ckpt_close - ses_start).total_seconds() * 1000)
                # Leave ~2-4% chance the learner stops short of the last 1-2 questions
                asgn_list = obj["assignments"]
                stop_short = rng.randint(1, 2) if len(asgn_list) > 5 and rng.random() < 0.14 else 0
                to_present = asgn_list[: len(asgn_list) - stop_short]

                cursor = ses_start
                ses_opps: list[dict] = []
                for asgn in to_present:
                    rem_ms = int((ckpt_close - cursor).total_seconds() * 1000)
                    if rem_ms < 10000:
                        break
                    opp_counter[0] += 1
                    opp_id = f"opp_{opp_counter[0]:07d}"
                    gen = env.present_question(
                        case_id=cp.case_id,
                        session_id=ses_id,
                        session_kind="assessment",
                        opportunity_id=opp_id,
                        question_id=asgn["question_id"],
                        presented_at=cursor,
                        remaining_budget_ms=rem_ms,
                        earlier_opportunities=case_opps,
                        earlier_events=case_evts,
                        session_kind_by_id=ses_kind_map,
                        event_id_prefix="evt",
                        assignment_id=asgn["assignment_id"],
                        session_elapsed_ms=int((cursor - ses_start).total_seconds() * 1000),
                        precomputed_states=states,
                    )
                    ses_opps.append(gen.opportunity)
                    case_opps.append(gen.opportunity)
                    case_evts.extend(gen.events)
                    opportunities_rows.append(gen.opportunity)
                    events_rows.extend(gen.events)
                    pause_ms = rng.randint(2000, 6000)
                    next_cursor = gen.closed_at + timedelta(milliseconds=pause_ms)
                    cursor = next_cursor if next_cursor <= ckpt_close else gen.closed_at

                if ses_opps:
                    ses_end = parse_utc(ses_opps[-1]["closed_at"])
                    if ses_end <= ses_start:
                        ses_end = ses_start + timedelta(seconds=1)
                    sessions_rows.append({
                        "trace_id": trace_id,
                        "session_id": ses_id,
                        "case_id": cp.case_id,
                        "kind": "assessment",
                        "started_at": fmt_utc(ses_start),
                        "ended_at": fmt_utc(ses_end),
                    })

            else:
                # Study availability window: learner may attend or miss it!
                if rng.random() > prof.attendance_rate:
                    continue  # Missed session!

                win_open = parse_utc(obj["opens_at"])
                win_close = parse_utc(obj["closes_at"])
                avail_ms = int(obj["available_ms"])

                # Ensure at least one course has already entered before win_open
                if not any(ent <= win_open for ent in entered_map.values()):
                    continue

                max_start_delay = max(0, int((win_close - win_open).total_seconds() * 1000) - avail_ms)
                start_delay_ms = rng.randint(0, min(max_start_delay, 8 * 60 * 1000))
                ses_start = win_open + timedelta(milliseconds=start_delay_ms)
                study_budget_ms = int(avail_ms * rng.uniform(0.68, 1.00))
                study_budget_ms = max(min(avail_ms, 120_000), study_budget_ms)
                hard_end = min(win_close, ses_start + timedelta(milliseconds=avail_ms))
                budget_end = min(hard_end, ses_start + timedelta(milliseconds=study_budget_ms))

                ses_counter[0] += 1
                ses_id = f"ses_{ses_counter[0]:06d}"
                ses_kind_map[ses_id] = "study"

                cursor = ses_start
                session_seen_skills: set[str] = set()
                ses_opps = []
                max_opps = rng.randint(7, 15)

                for _ in range(max_opps):
                    rem_ms = int((budget_end - cursor).total_seconds() * 1000)
                    if rem_ms < 20_000:
                        break
                    advance_decay(states, prof, cursor)
                    q = _select_practice_question(
                        case_skills_topo=case_skills_topo,
                        entered_map=entered_map,
                        now=cursor,
                        states=states,
                        practice_by_sb=practice_by_sb,
                        global_practice_usage=global_practice_usage,
                        seen_practice_qids=seen_practice_qids,
                        q_history_meta=q_history_meta,
                        bank=bank,
                        rng=rng,
                        session_seen_skills=session_seen_skills,
                    )
                    if q is None:
                        break
                    session_seen_skills.add(q["skill_id"])

                    opp_counter[0] += 1
                    opp_id = f"opp_{opp_counter[0]:07d}"
                    gen = env.present_question(
                        case_id=cp.case_id,
                        session_id=ses_id,
                        session_kind="study",
                        opportunity_id=opp_id,
                        question_id=q["id"],
                        presented_at=cursor,
                        remaining_budget_ms=rem_ms,
                        earlier_opportunities=case_opps,
                        earlier_events=case_evts,
                        session_kind_by_id=ses_kind_map,
                        event_id_prefix="evt",
                        assignment_id=None,
                        session_elapsed_ms=int((cursor - ses_start).total_seconds() * 1000),
                        precomputed_states=states,
                    )
                    ses_opps.append(gen.opportunity)
                    case_opps.append(gen.opportunity)
                    case_evts.extend(gen.events)
                    opportunities_rows.append(gen.opportunity)
                    events_rows.extend(gen.events)

                    global_practice_usage[q["id"]] = global_practice_usage.get(q["id"], 0) + 1
                    if q["id"] not in q_history_meta:
                        seen_practice_qids.append(q["id"])
                        q_history_meta[q["id"]] = {
                            "presentations": 0,
                            "last_seen_at": gen.closed_at,
                            "last_seen_day": gen.closed_at.date().isoformat(),
                            "needs_revisit": False,
                        }
                    meta = q_history_meta[q["id"]]
                    meta["presentations"] += 1
                    meta["last_seen_at"] = gen.closed_at
                    meta["last_seen_day"] = gen.closed_at.date().isoformat()
                    subs_in_opp = [e for e in gen.events if e["kind"] == "submission"]
                    meta["needs_revisit"] = (
                        gen.opportunity["close_reason"] != "submitted"
                        or not (subs_in_opp and subs_in_opp[-1]["is_correct"])
                    )

                    pause_ms = rng.randint(2500, 9000)
                    next_cursor = gen.closed_at + timedelta(milliseconds=pause_ms)
                    cursor = next_cursor if next_cursor <= budget_end else gen.closed_at

                if ses_opps:
                    ses_end = parse_utc(ses_opps[-1]["closed_at"])
                    if ses_end <= ses_start:
                        ses_end = min(hard_end, ses_start + timedelta(seconds=1))
                    sessions_rows.append({
                        "trace_id": trace_id,
                        "session_id": ses_id,
                        "case_id": cp.case_id,
                        "kind": "study",
                        "started_at": fmt_utc(ses_start),
                        "ended_at": fmt_utc(ses_end),
                        "window_id": obj["window_id"],
                    })

        # Final private reference snapshot at case ends_at
        advance_decay(states, prof, cp.ends_at)
        for sid in case_skills_topo:
            private_ref_rows.append({
                "case_id": cp.case_id,
                "skill_id": sid,
                "observed_at": fmt_utc(cp.ends_at),
                "reference_scale_id": REFERENCE_SCALE_ID,
                "reference_value": round(reference_mastery_prob(states, prof, bank, sid), 6),
            })

    # Write all JSONL files
    files_meta: dict[str, dict] = {}
    file_specs = [
        ("learners.jsonl", learners, "shared"),
        ("cases.jsonl", cases_rows, "shared"),
        ("course_entries.jsonl", course_entries, "shared"),
        ("availability.jsonl", availability_rows, "shared"),
        ("assessment_assignments.jsonl", assignments_rows, "evaluator_only"),
        ("sessions.jsonl", sessions_rows, "mixed_by_session_kind"),
        ("opportunities.jsonl", opportunities_rows, "mixed_by_parent_session"),
        ("events.jsonl", events_rows, "mixed_by_parent_session"),
        ("private_reference.jsonl", private_ref_rows, "evaluator_only"),
        ("private_learner_profiles.jsonl", [p.to_json() for p in profiles], "evaluator_only"),
    ]
    for fname, rows, scope in file_specs:
        fpath = out_dir / fname
        n_rows = _write_jsonl(fpath, rows)
        files_meta[fname] = {
            "row_count": n_rows,
            "sha256": sha256_file(fpath),
            "access_scope": scope,
        }

    # Counts by split
    split_by_learner = {l["learner_id"]: l["split"] for l in learners}
    learners_by_split = {
        "development": sum(1 for l in learners if l["split"] == "development"),
        "evaluation": sum(1 for l in learners if l["split"] == "evaluation"),
    }
    cases_by_split = {
        "development": sum(1 for c in cases_rows if split_by_learner[c["learner_id"]] == "development"),
        "evaluation": sum(1 for c in cases_rows if split_by_learner[c["learner_id"]] == "evaluation"),
    }

    manifest = {
        "schema_version": DATASET_SCHEMA_VERSION,
        "dataset_id": DATASET_ID,
        "dataset_version": DATASET_VERSION,
        "data_origin": "synthetic",
        "created_at": fmt_utc(datetime.now(timezone.utc)),
        "generator_seed": seed,
        "reference_files": {
            "skills.json": {
                "path": "../benchmark_bank/skills.json",
                "sha256": sha256_file(bank.skills_path),
            },
            "questions.jsonl": {
                "path": "../benchmark_bank/questions.jsonl",
                "sha256": sha256_file(bank.questions_path),
            },
        },
        "files": files_meta,
        "counts": {
            "learners_total": len(learners),
            "learners_by_split": learners_by_split,
            "cases_total": len(cases_rows),
            "cases_by_split": cases_by_split,
        },
        "reference_scales": {
            REFERENCE_SCALE_ID: {
                "value_type": "float",
                "range": [0.0, 1.0],
                "description": (
                    "Independent latent probability at observed_at that the learner solves a canonical "
                    "medium-difficulty (difficulty=5.5) open-response item on skill_id without hints, "
                    "derived from dual-trace conceptual mastery, short-term activation, prerequisite readiness, "
                    "active misconceptions, and learner slip tendency."
                ),
            }
        },
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    here = Path(__file__).resolve().parent
    default_bank = here.parent / "benchmark_bank"
    default_out = here / "release"

    ap = argparse.ArgumentParser(description="Generate independent simulated learner dataset")
    ap.add_argument("--bank-dir", type=Path, default=default_bank)
    ap.add_argument("--out-dir", type=Path, default=default_out)
    ap.add_argument("--dev-learners", type=int, default=40)
    ap.add_argument("--eval-learners", type=int, default=80)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args()

    manifest = generate_release(
        bank_dir=args.bank_dir,
        out_dir=args.out_dir,
        n_dev=args.dev_learners,
        n_eval=args.eval_learners,
        seed=args.seed,
    )
    print(json.dumps(manifest["counts"], indent=2))
    print("Files generated:")
    for fname, meta in manifest["files"].items():
        print(f"  {fname:32s} rows={meta['row_count']:7d} sha256={meta['sha256'][:12]}...")


if __name__ == "__main__":
    main()

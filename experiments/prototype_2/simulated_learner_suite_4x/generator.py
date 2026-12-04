"""Generate the 4x expanded multi-level synthetic learner benchmark dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from experiments.prototype_2.simulated_learner_suite_4x.archetypes import (
    ARCHETYPES,
    LearnerCognitiveProfile,
    sample_learner_profile,
)
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import (
    REFERENCE_SCALE_ID,
    REFERENCE_SCALE_L1_ID,
    REFERENCE_SCALE_L2_ID,
    QuestionBank,
    SimulatedLearnerEnvironment,
    advance_decay,
    fmt_utc,
    init_skill_states,
    parse_utc,
    reference_l1_mastery,
    reference_l2_mastery,
    reference_mastery_prob,
)


DATASET_SCHEMA_VERSION = "1.1.0"
DATASET_ID = "funda-independent-learner-benchmark-4x"
DATASET_VERSION = "1.0.0"
DEFAULT_SEED = 20261204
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


def _score_to_self_report(
    latent_c: float,
    profile: LearnerCognitiveProfile,
    noise: float,
    rng: random.Random,
    allow_null_prob: float,
    unknown_prob: float,
) -> str | None:
    if rng.random() < allow_null_prob:
        return None
    if profile.archetype not in ("miscalibrated_overconfident", "miscalibrated_underconfident") and rng.random() < unknown_prob:
        return "unknown"
    perceived = latent_c + 0.45 * profile.self_report_bias + rng.gauss(0.0, noise)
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
    goal_id: str
    starts_at: datetime
    ends_at: datetime
    courses: tuple[str, ...]
    course_entries: list[dict]
    blackout_week: int | None
    case_seed: int


# Balanced track bundles guaranteeing strong representation across all 8 L1 courses
_SINGLE_CASE_BUNDLES: dict[str, list[tuple[str, ...]]] = {
    "goal_software_engineer": [
        ("CSX02", "CSX03"),
        ("CSX03", "CSX06"),
        ("CSX02", "CSX19"),
        ("CSX03", "CSX09", "CSX19"),
        ("CSX02", "CSX03", "CSX06", "CSX19"),
        ("CSX06", "CSX19"),
        ("CSX19",),
    ],
    "goal_ai_engineer": [
        ("CSX09", "CSX11"),
        ("CSX03", "CSX06", "CSX11"),
        ("CSX02", "CSX09", "CSX11"),
        ("CSX06", "CSX11"),
        ("CSX02", "CSX03", "CSX06", "CSX11"),
        ("CSX11",),
    ],
    "goal_quant": [
        ("CSX09", "CSX16"),
        ("CSX02", "CSX16"),
        ("CSX03", "CSX06", "CSX16"),
        ("CSX06", "CSX09", "CSX16"),
        ("CSX02", "CSX03", "CSX06", "CSX16"),
        ("CSX16",),
    ],
    "goal_gate_cs": [
        ("CSX07", "CSX16"),
        ("CSX07", "CSX16", "CSX19"),
        ("CSX07", "CSX11"),
        ("CSX02", "CSX07", "CSX16", "CSX19"),
        ("CSX03", "CSX06", "CSX07", "CSX11"),
        ("CSX06", "CSX11", "CSX19"),
        ("CSX07", "CSX09", "CSX16"),
        ("CSX07",),
    ],
}

_TWO_CASE_PAIRS: dict[str, list[tuple[tuple[str, ...], tuple[str, ...]]]] = {
    "goal_software_engineer": [
        (("CSX02", "CSX09"), ("CSX03", "CSX06", "CSX19")),
        (("CSX02", "CSX03"), ("CSX06", "CSX19")),
        (("CSX09",), ("CSX03", "CSX19")),
    ],
    "goal_ai_engineer": [
        (("CSX02", "CSX09"), ("CSX03", "CSX06", "CSX11")),
        (("CSX09", "CSX03"), ("CSX06", "CSX11")),
        (("CSX02",), ("CSX09", "CSX11")),
    ],
    "goal_quant": [
        (("CSX02", "CSX09"), ("CSX03", "CSX06", "CSX16")),
        (("CSX02", "CSX03"), ("CSX06", "CSX16")),
        (("CSX09",), ("CSX06", "CSX16")),
    ],
    "goal_gate_cs": [
        (("CSX02", "CSX07"), ("CSX16", "CSX19")),
        (("CSX07", "CSX09"), ("CSX03", "CSX11", "CSX16")),
        (("CSX02", "CSX07", "CSX09"), ("CSX06", "CSX11", "CSX19")),
    ],
}


def _build_cohort(
    bank: QuestionBank,
    n_dev: int,
    n_eval: int,
    seed: int,
) -> tuple[list[dict], list[LearnerCognitiveProfile], list[_CasePlan]]:
    """Build stratified 4x multi-level learners, profiles, and benchmark cases."""
    rng = random.Random(seed)
    learners: list[dict] = []
    profiles: list[LearnerCognitiveProfile] = []
    case_plans: list[_CasePlan] = []

    course_ids = sorted(bank.skills_by_course.keys())
    goal_ids = [g["goal_id"] for g in bank.goals] or [
        "goal_software_engineer",
        "goal_ai_engineer",
        "goal_quant",
        "goal_gate_cs",
    ]

    learner_idx = 0
    case_idx = 0
    bundle_cursors = {g: 0 for g in goal_ids}
    pair_cursors = {g: 0 for g in goal_ids}

    for split, count in (("development", n_dev), ("evaluation", n_eval)):
        # Stratify both archetypes and L0 goals cleanly
        pairs = [
            (ARCHETYPES[i % len(ARCHETYPES)], goal_ids[(i // len(ARCHETYPES) + i) % len(goal_ids)])
            for i in range(count)
        ]
        rng.shuffle(pairs)

        n_two_case = max(1, count // 5)
        two_case_flags = [True] * n_two_case + [False] * (count - n_two_case)
        rng.shuffle(two_case_flags)

        for i in range(count):
            learner_idx += 1
            lid = f"lrn4_{learner_idx:04d}"
            arch, goal_id = pairs[i]
            p_seed = seed * 10007 + learner_idx * 131
            profile = sample_learner_profile(
                learner_id=lid,
                split=split,
                goal_id=goal_id,
                archetype=arch,
                skills=bank.skills,
                topics_l2=bank.topics_l2,
                course_ids=course_ids,
                seed=p_seed,
            )
            learners.append({"learner_id": lid, "split": split})
            profiles.append(profile)

            start_offset_days = (learner_idx * 2) % 21
            t0 = BASE_EPOCH + timedelta(days=start_offset_days)

            if two_case_flags[i]:
                pair_pool = _TWO_CASE_PAIRS[goal_id]
                p_idx = pair_cursors[goal_id] % len(pair_pool)
                pair_cursors[goal_id] += 1
                c1_courses, c2_courses = pair_pool[p_idx]

                case_idx += 1
                c1_start = t0
                c1_end = c1_start + timedelta(days=92)
                case_plans.append(
                    _CasePlan(
                        case_id=f"case4_{case_idx:04d}",
                        learner_id=lid,
                        split=split,
                        goal_id=goal_id,
                        starts_at=c1_start,
                        ends_at=c1_end,
                        courses=c1_courses,
                        course_entries=[],
                        blackout_week=rng.choice([3, 4, 5, 6]) if rng.random() < 0.28 else None,
                        case_seed=p_seed + 11,
                    )
                )

                case_idx += 1
                c2_start = c1_end + timedelta(days=rng.randint(10, 18))
                c2_end = c2_start + timedelta(days=92)
                case_plans.append(
                    _CasePlan(
                        case_id=f"case4_{case_idx:04d}",
                        learner_id=lid,
                        split=split,
                        goal_id=goal_id,
                        starts_at=c2_start,
                        ends_at=c2_end,
                        courses=c2_courses,
                        course_entries=[],
                        blackout_week=rng.choice([3, 4, 5, 6]) if rng.random() < 0.28 else None,
                        case_seed=p_seed + 29,
                    )
                )
            else:
                b_pool = _SINGLE_CASE_BUNDLES[goal_id]
                b_idx = bundle_cursors[goal_id] % len(b_pool)
                bundle_cursors[goal_id] += 1
                courses = b_pool[b_idx]

                case_idx += 1
                case_plans.append(
                    _CasePlan(
                        case_id=f"case4_{case_idx:04d}",
                        learner_id=lid,
                        split=split,
                        goal_id=goal_id,
                        starts_at=t0,
                        ends_at=t0 + timedelta(days=92),
                        courses=courses,
                        course_entries=[],
                        blackout_week=rng.choice([3, 4, 5, 6]) if rng.random() < 0.28 else None,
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
    """Create course_entries.jsonl records with L1 self_report and L2 topic_self_reports."""
    rng = random.Random(seed + 101)
    entries: list[dict] = []

    for cp in case_plans:
        prof = profile_by_id[cp.learner_id]
        init_states = init_skill_states(prof, bank, cp.courses, cp.starts_at, cp.case_seed)
        staggered = len(cp.courses) >= 2 and rng.random() < 0.34
        # Order entry respecting cross-course dependencies roughly while adding natural staggering
        order_courses = list(cp.courses)

        for idx, cid in enumerate(order_courses):
            delay_days = 0 if (idx == 0 or not staggered) else rng.randint(10, 24)
            entered_at = cp.starts_at + timedelta(days=delay_days)
            c_skills = bank.skills_by_course[cid]
            avg_c = sum(init_states[s].conceptual for s in c_skills) / len(c_skills)
            sr = _score_to_self_report(
                avg_c, prof, noise=0.075, rng=rng,
                allow_null_prob=prof.unreported_self_prob, unknown_prob=0.14,
            )

            # Canonical L2 topic_self_reports for all L2 topics in this course
            topic_reports: dict[str, str | None] = {}
            for l2_id in bank.l2s_by_course.get(cid, []):
                l2_skills = [s for s in bank.skills_by_l2[l2_id] if s in init_states]
                if not l2_skills:
                    continue
                l2_avg = sum(init_states[s].conceptual for s in l2_skills) / len(l2_skills)
                t_null_p = 0.72 if sr is None else 0.08
                topic_reports[l2_id] = _score_to_self_report(
                    l2_avg, prof, noise=prof.topic_report_noise, rng=rng,
                    allow_null_prob=t_null_p, unknown_prob=0.11,
                )

            rec = {
                "case_id": cp.case_id,
                "course_id": cid,
                "entered_at": fmt_utc(entered_at),
                "self_report": sr,
                "topic_self_reports": topic_reports,
            }
            entries.append(rec)
            cp.course_entries.append(rec)
    return entries


def _build_availability_and_checkpoints(
    cp: _CasePlan,
    bank: QuestionBank,
    global_holdout_usage: dict[str, int],
    rng: random.Random,
    win_counter: list[int],
    asgn_counter: list[int],
) -> tuple[list[dict], list[dict], list[dict]]:
    """Build study windows and held-out checkpoint assignments for one case."""
    windows: list[dict] = []
    n_c = len(cp.courses)
    n_base = min(14, 8 + 2 * n_c)
    n_int = min(20, 12 + 2 * n_c)
    n_fin = min(24, 14 + 3 * n_c)
    n_del = min(18, 10 + 2 * n_c)

    ckpt_specs = [
        ("baseline", cp.starts_at + timedelta(hours=2), cp.starts_at + timedelta(hours=8), n_base),
        ("interim", cp.starts_at + timedelta(days=32, hours=1), cp.starts_at + timedelta(days=32, hours=8), n_int),
        ("final", cp.starts_at + timedelta(days=66, hours=1), cp.starts_at + timedelta(days=66, hours=8), n_fin),
        ("delayed", cp.starts_at + timedelta(days=88, hours=1), cp.starts_at + timedelta(days=88, hours=8), n_del),
    ]

    # Study windows on days 1..65 (weeks 0..9), skipping interim day 32 and optional blackout week
    slot_hours = [(9, 30), (14, 0), (17, 30), (20, 30)]
    for week in range(10):
        if cp.blackout_week is not None and week == cp.blackout_week:
            continue
        days_in_week = sorted(rng.sample(range(7), k=rng.randint(3, 5)))
        for d in days_in_week:
            day_offset = week * 7 + d
            if day_offset < 1 or day_offset >= 66 or day_offset == 32:
                continue
            hr, mn = rng.choice(slot_hours)
            opens_at = (cp.starts_at + timedelta(days=day_offset)).replace(hour=hr, minute=mn, second=0, microsecond=0)
            if opens_at < cp.starts_at or opens_at >= cp.ends_at - timedelta(hours=2):
                continue
            span_mins = rng.choice([45, 55, 70, 85])
            closes_at = opens_at + timedelta(minutes=span_mins)
            avail_mins = min(span_mins, rng.choice([30, 40, 48, 55, 65]))
            win_counter[0] += 1
            windows.append({
                "window_id": f"win4_{win_counter[0]:06d}",
                "case_id": cp.case_id,
                "opens_at": fmt_utc(opens_at),
                "closes_at": fmt_utc(closes_at),
                "available_ms": avail_mins * 60 * 1000,
            })

    holdout_by_cb: dict[tuple[str, str], list[dict]] = {}
    for q in bank.questions:
        if q["split"] == "holdout":
            holdout_by_cb.setdefault((q["course_id"], q["band"]), []).append(q)

    used_qids_in_case: set[str] = set()
    assignments: list[dict] = []
    checkpoint_metas: list[dict] = []
    ckpt_id_by_kind: dict[str, str] = {}
    entered_map = {e["course_id"]: parse_utc(e["entered_at"]) for e in cp.course_entries}
    bands = ("easy", "medium", "hard")

    for kind, opens_at, closes_at, n_items in ckpt_specs:
        active_courses = sorted(cid for cid, ent_at in entered_map.items() if ent_at <= opens_at)
        if not active_courses:
            continue
        ckpt_id = f"ckpt_{cp.case_id}_{kind}"
        ckpt_id_by_kind[kind] = ckpt_id

        chosen_qs: list[dict] = []
        # Ensure MSQ representation across all MSQ-enabled courses in interim/final
        if kind in ("interim", "final"):
            msq_courses = [c for c in active_courses if c != "CSX09"]
            rng.shuffle(msq_courses)
            for mc in msq_courses[:2]:
                msq_cands = [
                    q for b in ("hard", "medium", "easy")
                    for q in holdout_by_cb.get((mc, b), [])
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
            cands = [q for q in holdout_by_cb.get((cid, band), []) if q["id"] not in used_qids_in_case]
            if not cands:
                cands = [q for b in bands for q in holdout_by_cb.get((cid, b), []) if q["id"] not in used_qids_in_case]
            if not cands:
                break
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
                "assignment_id": f"asgn4_{asgn_counter[0]:07d}",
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

    revisit_cands = [
        qid for qid in seen_practice_qids
        if q_history_meta[qid]["last_seen_day"] != now.date().isoformat()
        and (
            q_history_meta[qid]["needs_revisit"]
            or (now - q_history_meta[qid]["last_seen_at"]).total_seconds() >= 3 * 86400
        )
    ]
    if revisit_cands and rng.random() < 0.13:
        revisit_cands.sort(key=lambda qid: (
            0 if q_history_meta[qid]["needs_revisit"] else 1,
            q_history_meta[qid]["presentations"],
            rng.random(),
        ))
        return bank.question_by_id[revisit_cands[0]]

    candidates = [s for s in active_skills if s not in session_seen_skills] or active_skills
    earliest_entry = min(entered_map[c] for c in entered_map if entered_map[c] <= now)
    days_active = max(0.0, (now - earliest_entry).total_seconds() / 86400.0)
    progress = min(1.0, (days_active + 3.0) / 58.0)
    frontier_idx = max(2, int(len(active_skills) * progress))
    syllabus_pool = candidates[: max(3, min(len(candidates), frontier_idx + 2))]

    r_pick = rng.random()
    if r_pick < 0.64:
        sid = rng.choice(syllabus_pool[-max(4, len(syllabus_pool) // 2) :])
    elif r_pick < 0.89:
        studied = [s for s in candidates if states[s].has_been_studied]
        sid = rng.choice(studied) if studied else rng.choice(syllabus_pool)
    else:
        sid = rng.choice(candidates)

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

    seen_set = set(seen_practice_qids)
    pool_sorted = sorted(
        pool,
        key=lambda q: (
            1 if q["id"] in seen_set else 0,
            global_practice_usage.get(q["id"], 0),
            0 if q["format"] == "msq" else 1,
            rng.random(),
        ),
    )
    return pool_sorted[0]


def _append_multilevel_snapshots(
    cp: _CasePlan,
    states: dict,
    prof: LearnerCognitiveProfile,
    bank: QuestionBank,
    case_skills_topo: list[str],
    obs_at: datetime,
    priv_ref_l3: list[dict],
    priv_ref_l2: list[dict],
    priv_ref_l1: list[dict],
) -> None:
    obs_iso = fmt_utc(obs_at)
    for sid in case_skills_topo:
        priv_ref_l3.append({
            "case_id": cp.case_id,
            "skill_id": sid,
            "observed_at": obs_iso,
            "reference_scale_id": REFERENCE_SCALE_ID,
            "reference_value": round(reference_mastery_prob(states, prof, bank, sid), 6),
        })
    for cid in sorted(cp.courses):
        v_l1 = reference_l1_mastery(states, prof, bank, cid)
        if v_l1 is not None:
            priv_ref_l1.append({
                "case_id": cp.case_id,
                "course_id": cid,
                "observed_at": obs_iso,
                "reference_scale_id": REFERENCE_SCALE_L1_ID,
                "reference_value": v_l1,
            })
        for l2_id in bank.l2s_by_course.get(cid, []):
            v_l2 = reference_l2_mastery(states, prof, bank, l2_id)
            if v_l2 is not None:
                priv_ref_l2.append({
                    "case_id": cp.case_id,
                    "l2_id": l2_id,
                    "course_id": cid,
                    "observed_at": obs_iso,
                    "reference_scale_id": REFERENCE_SCALE_L2_ID,
                    "reference_value": v_l2,
                })


def _fresh_lesson_check(bank, practice_by_sb, skill, misses, seen, practice_usage) -> dict | None:
    """Find an unseen check that also changes the question family from the preceding mistakes."""
    missed_families = {bank.question_by_id[q]["family"] for q in misses}
    candidates = [
        q for band in ("medium", "easy", "hard") for q in practice_by_sb.get((skill, band), ())
        if q["id"] not in seen and q["family"] not in missed_families
    ]
    return min(candidates, key=lambda q: (abs(q["difficulty"] - 5.5), practice_usage.get(q["id"], 0), q["id"]),
               default=None)


def generate_release(
    bank_dir: Path,
    out_dir: Path,
    n_dev: int = 160,
    n_eval: int = 320,
    seed: int = DEFAULT_SEED,
    *,
    skill_scopes: Path | None = None,
    durable_recall: bool = False,
) -> dict:
    """Generate the complete 4x multi-level simulated learner dataset in `out_dir`."""
    if durable_recall and skill_scopes is None:
        raise ValueError("the durable recall release requires the L3 scope catalog")
    bank = QuestionBank(bank_dir, skill_scopes, durable_recall=durable_recall)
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
    lessons_rows: list[dict] = []
    priv_ref_l3: list[dict] = []
    priv_ref_l2: list[dict] = []
    priv_ref_l1: list[dict] = []

    win_counter = [0]
    asgn_counter = [0]
    ses_counter = [0]
    opp_counter = [0]
    global_holdout_usage: dict[str, int] = {}
    global_practice_usage: dict[str, int] = {}

    for cp in case_plans:
        rng = random.Random(cp.case_seed + 503)
        prof = profile_by_id[cp.learner_id]
        trace_id = f"trace4_{'scope' if skill_scopes else 'ref'}_{cp.case_id}"

        cases_rows.append({
            "case_id": cp.case_id,
            "learner_id": cp.learner_id,
            "starts_at": fmt_utc(cp.starts_at),
            "ends_at": fmt_utc(cp.ends_at),
        })

        windows, case_asgns, ckpt_metas = _build_availability_and_checkpoints(
            cp, bank, global_holdout_usage, rng, win_counter, asgn_counter
        )
        availability_rows.extend(windows)
        assignments_rows.extend(case_asgns)

        timeline_items: list[tuple[datetime, str, dict]] = []
        for w in windows:
            timeline_items.append((parse_utc(w["opens_at"]), "window", w))
        for cm in ckpt_metas:
            timeline_items.append((cm["opens_at"], "checkpoint", cm))
        timeline_items.sort(key=lambda x: (x[0], 0 if x[1] == "checkpoint" else 1))

        states = init_skill_states(prof, bank, cp.courses, cp.starts_at, cp.case_seed)
        entered_map = {e["course_id"]: parse_utc(e["entered_at"]) for e in cp.course_entries}
        case_skills_topo = bank.topo_order(cp.courses)

        # Snapshot initial state at case starts_at
        _append_multilevel_snapshots(
            cp, states, prof, bank, case_skills_topo, cp.starts_at,
            priv_ref_l3, priv_ref_l2, priv_ref_l1,
        )

        case_opps: list[dict] = []
        case_evts: list[dict] = []
        ses_kind_map: dict[str, str] = {}
        seen_practice_qids: list[str] = []
        q_history_meta: dict[str, dict] = {}
        recent_misses: dict[str, dict[str, str]] = {}
        instructed: set[str] = set()

        for _, item_kind, obj in timeline_items:
            if item_kind == "checkpoint":
                ckpt_open: datetime = obj["opens_at"]
                ckpt_close: datetime = obj["closes_at"]
                advance_decay(states, prof, ckpt_open)

                _append_multilevel_snapshots(
                    cp, states, prof, bank, case_skills_topo, ckpt_open,
                    priv_ref_l3, priv_ref_l2, priv_ref_l1,
                )

                if obj["checkpoint_kind"] in ("interim", "delayed") and rng.random() < 0.035:
                    continue

                ses_counter[0] += 1
                ses_id = f"ses4_{ses_counter[0]:06d}"
                ses_kind_map[ses_id] = "assessment"
                ses_start = ckpt_open + timedelta(minutes=rng.randint(5, 35))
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
                    opp_id = f"opp4_{opp_counter[0]:07d}"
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
                        event_id_prefix="evt4",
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
                if rng.random() > prof.attendance_rate:
                    continue

                win_open = parse_utc(obj["opens_at"])
                win_close = parse_utc(obj["closes_at"])
                avail_ms = int(obj["available_ms"])
                if not any(ent <= win_open for ent in entered_map.values()):
                    continue

                max_start_delay = max(0, int((win_close - win_open).total_seconds() * 1000) - avail_ms)
                start_delay_ms = rng.randint(0, min(max_start_delay, 8 * 60 * 1000))
                ses_start = win_open + timedelta(milliseconds=start_delay_ms)
                study_budget_ms = int(avail_ms * rng.uniform(0.70, 1.00))
                study_budget_ms = max(min(avail_ms, 120_000), study_budget_ms)
                hard_end = min(win_close, ses_start + timedelta(milliseconds=avail_ms))
                budget_end = min(hard_end, ses_start + timedelta(milliseconds=study_budget_ms))

                ses_counter[0] += 1
                ses_id = f"ses4_{ses_counter[0]:06d}"
                ses_kind_map[ses_id] = "study"

                cursor = ses_start
                session_seen_skills: set[str] = set()
                ses_opps = []
                lesson_in_session = False
                max_opps = rng.randint(8, 16)

                for _ in range(max_opps):
                    rem_ms = int((budget_end - cursor).total_seconds() * 1000)
                    if rem_ms < 20_000:
                        break
                    advance_decay(states, prof, cursor, skill_ids=case_skills_topo)
                    q = lesson = None
                    if skill_scopes and not lesson_in_session and rem_ms >= 65_000:
                        for skill, misses in recent_misses.items():
                            if skill in instructed or len(misses) < 2:
                                continue
                            trigger = dict(list(misses.items())[-2:])
                            q = _fresh_lesson_check(
                                bank, practice_by_sb, skill, trigger, q_history_meta, global_practice_usage
                            )
                            if q is None:
                                continue
                            lesson = env.present_lesson(
                                cp.case_id, ses_id, f"lesson4_{len(lessons_rows) + 1:06d}", skill, cursor,
                                rem_ms - 45_000, states, source_opportunity_ids=tuple(trigger.values()),
                            )
                            if lesson is None:
                                q = None
                                continue
                            lessons_rows.append(lesson)
                            instructed.add(skill)
                            lesson_in_session = True
                            cursor = parse_utc(lesson["closed_at"]) + timedelta(seconds=1)
                            rem_ms = int((budget_end - cursor).total_seconds() * 1000)
                            break
                    if q is None:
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
                    opp_id = f"opp4_{opp_counter[0]:07d}"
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
                        event_id_prefix="evt4",
                        assignment_id=None,
                        session_elapsed_ms=int((cursor - ses_start).total_seconds() * 1000),
                        precomputed_states=states,
                        lesson_id=lesson["lesson_id"] if lesson else None,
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
                    if skill_scopes and subs_in_opp:
                        first = subs_in_opp[0]
                        misses = recent_misses.setdefault(q["skill_id"], {})
                        if not first["is_correct"]:
                            misses.pop(q["id"], None)
                            misses[q["id"]] = opp_id
                        elif first["event_index"] == 1:
                            misses.clear()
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

        advance_decay(states, prof, cp.ends_at)
        _append_multilevel_snapshots(
            cp, states, prof, bank, case_skills_topo, cp.ends_at,
            priv_ref_l3, priv_ref_l2, priv_ref_l1,
        )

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
        ("private_reference.jsonl", priv_ref_l3, "evaluator_only"),
        ("private_reference_l2.jsonl", priv_ref_l2, "evaluator_only"),
        ("private_reference_l1.jsonl", priv_ref_l1, "evaluator_only"),
        ("private_learner_profiles.jsonl", [p.to_json() for p in profiles], "evaluator_only"),
    ]
    if skill_scopes:
        scopes = [{"skill_id": s, "learning_outcomes": list(bank.learning_outcomes[s])}
                  for s in sorted(bank.learning_outcomes)]
        file_specs.extend((
            ("skill_scopes.jsonl", scopes, "shared"),
            ("lessons.jsonl", lessons_rows, "shared_when_observed"),
        ))
    for fname, rows, scope in file_specs:
        fpath = out_dir / fname
        n_rows = _write_jsonl(fpath, rows)
        files_meta[fname] = {
            "row_count": n_rows,
            "sha256": sha256_file(fpath),
            "access_scope": scope,
        }

    split_by_learner = {l["learner_id"]: l["split"] for l in learners}
    learners_by_split = {
        "development": sum(1 for l in learners if l["split"] == "development"),
        "evaluation": sum(1 for l in learners if l["split"] == "evaluation"),
    }
    cases_by_split = {
        "development": sum(1 for c in cases_rows if split_by_learner[c["learner_id"]] == "development"),
        "evaluation": sum(1 for c in cases_rows if split_by_learner[c["learner_id"]] == "evaluation"),
    }

    ref_files = {
        fname: {
            "path": f"../expanded_bank/{fname}",
            "sha256": sha256_file(bank.bank_dir / fname),
        }
        for fname in ("skills.json", "questions.jsonl", "courses.json", "topics_l2.json", "goals.json")
        if (bank.bank_dir / fname).exists()
    }

    manifest = {
        "schema_version": "1.2.0" if skill_scopes else DATASET_SCHEMA_VERSION,
        "dataset_id": (f"{DATASET_ID}-durable-recall" if durable_recall
                       else f"{DATASET_ID}-scope-lessons" if skill_scopes else DATASET_ID),
        "dataset_version": DATASET_VERSION,
        "data_origin": "synthetic",
        "created_at": fmt_utc(datetime.now(timezone.utc)),
        "generator_seed": seed,
        "reference_files": ref_files,
        "files": files_meta,
        "counts": {
            "learners_total": len(learners),
            "learners_by_split": learners_by_split,
            "cases_total": len(cases_rows),
            "cases_by_split": cases_by_split,
            "l0_goals": len(bank.goals),
            "l1_courses": len(bank.courses),
            "l2_topics": len(bank.topics_l2),
            "l3_skills": len(bank.skills),
            "questions_total": len(bank.questions),
        },
        "reference_scales": {
            REFERENCE_SCALE_ID: {
                "value_type": "float",
                "range": [0.0, 1.0],
                "description": (
                    "Independent latent probability at observed_at that the learner solves a canonical "
                    "medium-difficulty (difficulty=5.5) open-response item on skill_id without hints, "
                    "combining durable conceptual mastery, short-term activation, prerequisite readiness, "
                    "misconceptions, and slip propensity."
                ),
            },
            REFERENCE_SCALE_L2_ID: {
                "value_type": "float",
                "range": [0.0, 1.0],
                "description": (
                    "Independent L2 macro-topic reference mastery combining mean (0.75 weight) and weakest-skill "
                    "(0.25 weight) L3 latent probabilities across constituent skills in l2_id."
                ),
            },
            REFERENCE_SCALE_L1_ID: {
                "value_type": "float",
                "range": [0.0, 1.0],
                "description": (
                    "Independent L1 course-level reference mastery combining mean (0.80 weight) and weakest-topic "
                    "(0.20 weight) L2 topic masteries across constituent L2 topics in course_id."
                ),
            },
        },
    }
    if skill_scopes:
        manifest["study_model"] = {
            "scope": "One to three catalogued learning outcomes per L3 skill; each scope has a fixed gain multiplier.",
            "lesson": "Timed worked example after first-attempt misses on two distinct questions.",
            "check": "Unseen same-skill practice question from a different family, with no hints or retry.",
        }
    if durable_recall:
        manifest["study_model"]["recall_model"] = "durable_recall_v1"
        manifest["reference_scales"][REFERENCE_SCALE_ID]["description"] = (
            "Probability of solving a canonical medium fresh numeric question unaided, with no fatigue or guessing, "
            "using the same response function as the simulator. Temporary activation can boost retrieval. "
            "An assessment question supplies no instruction."
        )
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    here = Path(__file__).resolve().parent
    default_bank = here / "expanded_bank"

    ap = argparse.ArgumentParser(description="Generate 4x expanded multi-level simulated learner dataset")
    ap.add_argument("--bank-dir", type=Path, default=default_bank)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--skill-scopes", type=Path, help="Opt in to scope-aware learning and worked examples")
    ap.add_argument("--durable-recall", action="store_true", help="Use the corrected durable and temporary recall model")
    ap.add_argument("--dev-learners", type=int, default=160)
    ap.add_argument("--eval-learners", type=int, default=320)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args()
    if args.durable_recall and args.skill_scopes is None:
        ap.error("--durable-recall requires --skill-scopes")
    release_name = "release_durable_recall" if args.durable_recall else (
        "release_scope_lessons" if args.skill_scopes else "release"
    )
    out_dir = args.out_dir or here / release_name
    previous_releases = {"release", "release_scope_lessons"} - {release_name}
    if out_dir.resolve() in {(here / name).resolve() for name in previous_releases}:
        ap.error("write the variant to a separate release directory")

    manifest = generate_release(
        bank_dir=args.bank_dir,
        out_dir=out_dir,
        n_dev=args.dev_learners,
        n_eval=args.eval_learners,
        seed=args.seed,
        skill_scopes=args.skill_scopes,
        durable_recall=args.durable_recall,
    )
    print(json.dumps(manifest["counts"], indent=2))
    print("Files generated:")
    for fname, meta in manifest["files"].items():
        print(f"  {fname:32s} rows={meta['row_count']:7d} sha256={meta['sha256'][:12]}...")


if __name__ == "__main__":
    main()

"""Build the 4x expanded multi-level KG and 5,760-question benchmark bank.

Strictly preserves the 1x baseline (40 skills, 1,440 questions) verbatim inside
the expanded 160-skill, 5,760-question bank spanning 8 L1 courses, 57 L2
macro-topics, and 4 L0 goals from the live CS KG snapshot, without touching or
reading any mastery/retention engine code.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from .templates import TEMPLATES


HERE = Path(__file__).resolve().parent
SUITE_DIR = HERE.parent
REPO_ROOT = SUITE_DIR.parents[2]
BASELINE_BANK_DIR = SUITE_DIR / "baseline_1x" / "benchmark_bank"
LIVE_DIR = REPO_ROOT / "experiments" / "kg" / "live" / "a164523a7387d63cb3c512bd16fca200408846b7"
LIVE_KG_DIR = LIVE_DIR / "kg" / "cs" / "cse" / "out"
LIVE_BANK_OUT = LIVE_DIR / "bank" / "out"


# Exact 120 added L3 skills across 7 courses (+ 40 original CSX07/CSX09 = 160 L3 skills).
ADDED_SKILLS_BY_COURSE: dict[str, list[str]] = {
    "CSX02": [
        "c_arithmetic_operators",
        "c_bitwise_operators",
        "c_break_continue",
        "c_data_types",
        "c_for_loop",
        "c_function_definition_call",
        "c_if_else",
        "c_nested_loops",
        "c_pass_by_value",
        "c_program_structure",
        "c_relational_logical_operators",
        "c_scope_lifetime",
        "c_struct_basics",
        "c_switch",
        "c_type_conversion",
        "c_unions",
        "c_while_do_while",
        "recursion_base_and_recursive_case",
        "recursion_call_stack",
        "recursion_vs_iteration",
    ],
    "CSX03": [
        "adt_interface_vs_implementation",
        "bubble_sort",
        "case_analysis",
        "deque",
        "disjoint_set_union",
        "ds_classification",
        "insertion_sort",
        "merge_sort",
        "priority_queue_adt",
        "queue_operations",
        "quick_sort",
        "recursion_tracing",
        "recursion_with_explicit_stack",
        "selection_sort",
        "sort_properties",
        "space_complexity",
        "stack_applications",
        "stack_operations",
        "step_counting",
        "tree_terminology",
    ],
    "CSX06": [
        "activity_selection",
        "algorithm_specification",
        "amortized_analysis",
        "comparison_sort_lower_bound",
        "counting_sort",
        "dp_principles",
        "fractional_knapsack",
        "greedy_choice_property",
        "linear_time_selection",
        "longest_common_subsequence",
        "loop_invariants",
        "maximum_subarray",
        "primality_testing",
        "radix_sort",
        "recurrence_from_code",
        "strassen_matrix_multiplication",
        "subset_sum_recursive",
        "vertex_cover",
    ],
    "CSX07": [
        "adders_subtractors",
        "binary_arithmetic",
        "computer_registers",
        "fsm_design",
        "instruction_cycle",
        "kmap_minimization",
        "mux_demux",
        "sop_pos_forms",
    ],
    "CSX11": [
        "cfg_design",
        "chomsky_hierarchy",
        "dfa",
        "grammars_derivations",
        "nfa_to_dfa",
        "parse_trees_ambiguity",
        "pda",
        "pda_cfg_equivalence",
        "primitive_recursive_functions",
        "recognizable_decidable",
        "regex_automata_equivalence",
        "regular_expressions",
        "regular_grammars",
        "strings_languages",
        "tm_enumerators",
        "tm_variants",
        "turing_machine_basics",
        "universal_tm",
    ],
    "CSX16": [
        "alu_design",
        "amat",
        "cache_basics",
        "cache_mapping",
        "cache_replacement",
        "control_hazards_branch_prediction",
        "data_hazards_forwarding",
        "hardwired_control",
        "mips_arithmetic_memory",
        "mips_branches_procedures",
        "mips_instruction_formats",
        "multi_cycle_datapath",
        "performance_metrics",
        "pipeline_basics",
        "risc_vs_cisc",
        "single_cycle_datapath",
        "sparc_arm",
        "structural_hazards",
    ],
    "CSX19": [
        "contiguous_allocation",
        "demand_paging",
        "disk_scheduling",
        "disk_structure",
        "frame_allocation_thrashing",
        "logical_physical_addresses",
        "multilevel_queue_scheduling",
        "os_objectives",
        "os_types",
        "page_replacement",
        "paging",
        "priority_round_robin",
        "process_concept",
        "protection_access_matrix",
        "raid",
        "scheduling_criteria",
        "segmentation",
        "tlb",
    ],
}


L0_GOALS: list[dict] = [
    {
        "goal_id": "goal_software_engineer",
        "level": "L0",
        "title": "Software Systems & Backend Engineering",
        "description": "Core programming, discrete math, data structures, algorithms, and OS foundations.",
        "course_ids": ["CSX02", "CSX03", "CSX06", "CSX09", "CSX19"],
    },
    {
        "goal_id": "goal_ai_engineer",
        "level": "L0",
        "title": "AI, Formal Reasoning & Algorithms",
        "description": "Discrete structures, computational theory, programming, and algorithmic problem solving.",
        "course_ids": ["CSX02", "CSX03", "CSX06", "CSX09", "CSX11"],
    },
    {
        "goal_id": "goal_quant",
        "level": "L0",
        "title": "Quantitative & Low-Latency Computing",
        "description": "Discrete probability, C mastery, performance-aware algorithms, and processor architecture.",
        "course_ids": ["CSX02", "CSX03", "CSX06", "CSX09", "CSX16"],
    },
    {
        "goal_id": "goal_gate_cs",
        "level": "L0",
        "title": "Comprehensive CS Core Mastery (GATE Track)",
        "description": "Full multi-course CS foundation from digital logic and C to theory, architecture, and OS.",
        "course_ids": ["CSX02", "CSX03", "CSX06", "CSX07", "CSX09", "CSX11", "CSX16", "CSX19"],
    },
]


def band_for_difficulty(d: int) -> str:
    if d <= 3:
        return "easy"
    if d <= 7:
        return "medium"
    return "hard"


def normalize_prompt(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).casefold()


def validate_question_record(q: dict) -> None:
    fmt = q["format"]
    assert fmt in {"numeric", "mcq", "msq"}, f"Invalid format {fmt} in {q.get('id')}"
    diff = q["difficulty"]
    assert isinstance(diff, int) and 1 <= diff <= 10, f"Invalid difficulty {diff} in {q.get('id')}"
    assert q["band"] == band_for_difficulty(diff), f"Band mismatch in {q.get('id')}: {q['band']} vs {diff}"
    assert q["split"] in {"practice", "holdout"}, f"Invalid split in {q.get('id')}"
    assert q["prompt"].strip(), f"Empty prompt in {q.get('id')}"
    assert q["family"].strip(), f"Empty family in {q.get('id')}"
    ans = q["answer"]
    opts = q["options"]
    if fmt == "numeric":
        assert opts is None, f"Numeric options must be None in {q.get('id')}"
        assert not isinstance(ans, bool) and isinstance(ans, (int, float)) and math.isfinite(float(ans)), (
            f"Invalid numeric answer {ans!r} in {q.get('id')}"
        )
    else:
        assert isinstance(opts, list) and len(opts) == 4, f"Options length != 4 in {q.get('id')}: {opts}"
        norm_opts = [o.strip() for o in opts]
        assert len(set(norm_opts)) == 4 and all(norm_opts), f"Duplicate or empty option in {q.get('id')}: {opts}"
        assert isinstance(ans, list) and all(isinstance(i, int) and 0 <= i < 4 for i in ans), (
            f"Invalid choice indices {ans!r} in {q.get('id')}"
        )
        if fmt == "mcq":
            assert len(ans) == 1, f"MCQ must have 1 answer index in {q.get('id')}: {ans}"
        else:
            assert 1 <= len(ans) <= 3 and ans == sorted(set(ans)), (
                f"MSQ must have 1..3 sorted unique indices in {q.get('id')}: {ans}"
            )


def load_live_kg_metadata() -> tuple[dict, dict, dict, dict, dict]:
    """Parse levels.json and graph.json cleanly for courses, L2 topics, L3 skills, and edges."""
    levels = json.loads((LIVE_KG_DIR / "levels.json").read_text(encoding="utf-8"))
    graph = json.loads((LIVE_KG_DIR / "graph.json").read_text(encoding="utf-8"))

    node_by_id = {n["id"]: n for n in graph["nodes"]}
    course_meta_by_id = {c["course_id"]: c for c in graph.get("courses", [])}
    course_by_id: dict[str, dict] = {}
    l2_by_id: dict[str, dict] = {}
    skill_in_course: dict[tuple[str, str], dict] = {}

    courses_list = levels if isinstance(levels, list) else levels.get("courses", [])
    for course in courses_list:
        cid = course.get("course_id") or course["id"]
        c_title = course.get("course_name") or course.get("title") or course_meta_by_id.get(cid, {}).get("course_name", cid)
        course_by_id[cid] = {
            "course_id": cid,
            "title": c_title,
            "semester": course.get("semester") or course_meta_by_id.get(cid, {}).get("semester"),
            "level": "L1",
            "topic_ids": [],
        }
        for topic in course.get("topics", []):
            l2_id = topic["id"]
            l2_title = topic.get("name") or topic.get("title") or node_by_id.get(l2_id, {}).get("name", l2_id)
            l2_obj = l2_by_id.setdefault(
                l2_id,
                {
                    "l2_id": l2_id,
                    "title": l2_title,
                    "level": "L2",
                    "course_id": cid,
                    "skill_ids": [],
                },
            )
            if l2_id not in course_by_id[cid]["topic_ids"]:
                course_by_id[cid]["topic_ids"].append(l2_id)
            for sk in topic.get("micro", topic.get("skills", [])):
                sid = sk["id"]
                s_title = sk.get("name") or sk.get("title") or node_by_id.get(sid, {}).get("name", sid)
                skill_in_course[(cid, sid)] = {
                    "skill_id": sid,
                    "title": s_title,
                    "l2_id": l2_id,
                    "l2_title": l2_title,
                    "course_id": cid,
                }
                if sid not in l2_obj["skill_ids"]:
                    l2_obj["skill_ids"].append(sid)

    # In graph.json: {'from': child_skill, 'type': 'requires', 'to': prereq_skill}
    raw_requires: dict[str, list[str]] = {}
    for edge in graph["edges"]:
        if edge.get("type") == "requires":
            src = edge["from"]
            tgt = edge["to"]
            raw_requires.setdefault(src, []).append(tgt)

    return course_by_id, l2_by_id, skill_in_course, raw_requires, {"node_by_id": node_by_id}


def load_eligible_live_questions(
    target_skills: set[str],
    forbidden_prompts: set[str],
) -> dict[tuple[str, str], list[dict]]:
    """Collect valid single-skill live bank/out questions eligible for split='practice'."""
    by_skill_band: dict[tuple[str, str], list[dict]] = {}
    seen_prompts = set(forbidden_prompts)

    for path in sorted(LIVE_BANK_OUT.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("needs_figure") or row.get("needs_code_exec") or "log_tolerance" in row:
                continue
            tests = row.get("tests") or []
            if len(tests) != 1:
                continue
            sid = tests[0].get("skill")
            if sid not in target_skills:
                continue
            fmt = row.get("format")
            if fmt not in {"numeric", "mcq"}:
                continue
            prompt = (row.get("question_text") or row.get("prompt") or "").strip()
            if not prompt or len(prompt) < 12 or "figure" in prompt.lower() or "diagram shown" in prompt.lower():
                continue
            pkey = normalize_prompt(prompt)
            if pkey in seen_prompts:
                continue

            raw_diff = row.get("difficulty_raw", row.get("difficulty"))
            if not isinstance(raw_diff, (int, float)):
                continue
            diff = max(1, min(10, int(round(float(raw_diff))) - 3))
            band = band_for_difficulty(diff)

            if fmt == "mcq":
                opts = row.get("options")
                if not isinstance(opts, list) or len(opts) != 4:
                    continue
                opts = [str(o).strip() for o in opts]
                if len(set(opts)) != 4 or any(not o for o in opts):
                    continue
                ans_raw = str(row.get("answer", "")).strip().upper()
                letter_map = {"A": 0, "B": 1, "C": 2, "D": 3}
                if ans_raw not in letter_map:
                    continue
                ans: object = [letter_map[ans_raw]]
                options: list[str] | None = opts
            else:
                val = row.get("answer_value")
                if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
                    continue
                fval = float(val)
                if not math.isfinite(fval):
                    continue
                ans = int(round(fval)) if abs(fval - round(fval)) <= 1e-9 else round(fval, 6)
                options = None

            qrec = {
                "id": f"q4_live_{row['id']}",
                "skill_id": sid,
                "split": "practice",
                "difficulty": diff,
                "band": band,
                "format": fmt,
                "family": f"live_{row['id']}",
                "prompt": prompt,
                "options": options,
                "answer": ans,
                "origin": "live_bank",
            }
            try:
                validate_question_record(qrec)
            except AssertionError:
                continue
            seen_prompts.add(pkey)
            by_skill_band.setdefault((sid, band), []).append(qrec)

    for key in by_skill_band:
        by_skill_band[key].sort(key=lambda r: (r["difficulty"], r["id"]))
    return by_skill_band


def build_expanded_bank(write_files: bool = True) -> dict:
    baseline_skills: list[dict] = json.loads((BASELINE_BANK_DIR / "skills.json").read_text(encoding="utf-8"))
    baseline_questions: list[dict] = [
        json.loads(line)
        for line in (BASELINE_BANK_DIR / "questions.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    course_by_id, l2_by_id, skill_in_course, raw_requires, graph_extra = load_live_kg_metadata()

    # Determine edge orientation between baseline_skills and raw_requires
    # Compare a known CSX09 baseline skill's prerequisites against raw_requires edges
    # (target -> sources vs source -> targets) so we mirror graph.json accurately.
    selected_map: dict[str, str] = {s["skill_id"]: s["course_id"] for s in baseline_skills}
    for cid, sids in ADDED_SKILLS_BY_COURSE.items():
        for sid in sids:
            assert sid not in selected_map, f"Duplicate skill selection: {sid}"
            assert sid in TEMPLATES, f"Missing template for {sid}"
            selected_map[sid] = cid

    assert len(selected_map) == 160, f"Expected 160 skills, got {len(selected_map)}"
    selected_set = set(selected_map)

    # Build L3 prerequisite direction from graph edges (check whether baseline uses reverse of edge or forward)
    # In baseline_1x skills.json, e.g. counting_basics has prereqs [] and conditional_probability_bayes has prereqs ['probability_axioms'].
    probe_forward = raw_requires.get("conditional_probability_bayes", [])
    # Build reverse map too
    rev_requires: dict[str, list[str]] = {}
    for src, tgts in raw_requires.items():
        for tgt in tgts:
            rev_requires.setdefault(tgt, []).append(src)
    probe_reverse = rev_requires.get("conditional_probability_bayes", [])

    baseline_cb_prereqs = next(
        s["prerequisites"] for s in baseline_skills if s["skill_id"] == "conditional_probability_bayes"
    )
    if set(baseline_cb_prereqs) & set(probe_forward):
        prereq_lookup = raw_requires
    elif set(baseline_cb_prereqs) & set(probe_reverse):
        prereq_lookup = rev_requires
    else:
        prereq_lookup = raw_requires

    # Check prerequisite closure for all 120 added skills
    missing_prereqs: list[tuple[str, str]] = []
    for cid, sids in ADDED_SKILLS_BY_COURSE.items():
        for sid in sids:
            for p in prereq_lookup.get(sid, []):
                if p not in selected_set:
                    missing_prereqs.append((sid, p))
    assert not missing_prereqs, f"Added skills are NOT prerequisite-closed! Missing: {missing_prereqs[:10]}"

    # Also verify baseline skills are prerequisite-closed within selected_set
    for s in baseline_skills:
        for p in s["prerequisites"]:
            assert p in selected_set, f"Baseline prereq missing: {s['skill_id']} -> {p}"

    # Construct unified 160-skill catalog
    baseline_by_id = {s["skill_id"]: s for s in baseline_skills}
    skills_out: list[dict] = []
    used_l2_ids: dict[str, set[str]] = {}

    # Preserve baseline 40 order first or sort deterministically by course & skill_id
    all_pairs = sorted(selected_map.items(), key=lambda kv: (kv[1], kv[0]))
    for sid, cid in all_pairs:
        kg_info = skill_in_course.get((cid, sid))
        if kg_info is None:
            raise KeyError(f"Skill {(cid, sid)} missing from live levels.json")
        l2_id = kg_info["l2_id"]
        used_l2_ids.setdefault(l2_id, set()).add(sid)

        if sid in baseline_by_id:
            base = dict(baseline_by_id[sid])
            prereqs = list(base["prerequisites"])
            title = base.get("name") or base.get("title") or kg_info["title"]
            in_orig = bool(base.get("in_original_slice", True))
            origin = "baseline_1x"
        else:
            prereqs = sorted(p for p in prereq_lookup.get(sid, []) if p in selected_set)
            title = kg_info["title"]
            in_orig = False
            origin = "kg_expanded_4x"

        skills_out.append(
            {
                "skill_id": sid,
                "name": title,
                "title": title,
                "course_id": cid,
                "course_title": course_by_id[cid]["title"],
                "l2_id": l2_id,
                "l2_title": kg_info["l2_title"],
                "level": "L3",
                "prerequisites": prereqs,
                "in_original_slice": in_orig,
                "origin": origin,
            }
        )

    # Compute L2 macro-topics covered by the 160 skills (partitioned strictly by home course_id -> l2_id)
    topics_l2_out: list[dict] = []
    course_l2_map: dict[str, list[str]] = {cid: [] for cid in sorted(set(selected_map.values()))}
    l2_skill_map: dict[tuple[str, str], list[str]] = {}
    for sk in skills_out:
        l2_skill_map.setdefault((sk["course_id"], sk["l2_id"]), []).append(sk["skill_id"])

    for cid in sorted(course_l2_map):
        for l2_id in course_by_id[cid]["topic_ids"]:
            if (cid, l2_id) in l2_skill_map:
                sids = sorted(l2_skill_map[(cid, l2_id)])
                course_l2_map[cid].append(l2_id)
                l2_prereq_l2s = set()
                for sid in sids:
                    for p_sid in next(s["prerequisites"] for s in skills_out if s["skill_id"] == sid):
                        p_l2 = next(s["l2_id"] for s in skills_out if s["skill_id"] == p_sid)
                        if p_l2 != l2_id:
                            l2_prereq_l2s.add(p_l2)
                topics_l2_out.append(
                    {
                        "l2_id": l2_id,
                        "title": l2_by_id[l2_id]["title"],
                        "course_id": cid,
                        "course_title": course_by_id[cid]["title"],
                        "level": "L2",
                        "skill_ids": sids,
                        "skill_count": len(sids),
                        "prerequisite_l2_ids": sorted(l2_prereq_l2s),
                    }
                )
    assert len(topics_l2_out) == len({t["l2_id"] for t in topics_l2_out}), "Duplicate l2_id in topics_l2.json"
    assert sum(t["skill_count"] for t in topics_l2_out) == 160, "L2 topics must partition all 160 L3 skills"

    # Compute L1 courses covered
    courses_out: list[dict] = []
    for cid in sorted(course_l2_map):
        c_skills = [s for s in skills_out if s["course_id"] == cid]
        cross_prereq_courses = sorted(
            {
                next(x["course_id"] for x in skills_out if x["skill_id"] == p)
                for s in c_skills
                for p in s["prerequisites"]
                if next(x["course_id"] for x in skills_out if x["skill_id"] == p) != cid
            }
        )
        # Ensure CSX02/CSX03/CSX06/CSX07/CSX09/CSX11/CSX16/CSX19 prerequisite ordering metadata is complete
        courses_out.append(
            {
                "course_id": cid,
                "title": course_by_id[cid]["title"],
                "level": "L1",
                "topic_ids": course_l2_map[cid],
                "topic_count": len(course_l2_map[cid]),
                "skill_ids": sorted(s["skill_id"] for s in c_skills),
                "skill_count": len(c_skills),
                "cross_course_prerequisites": cross_prereq_courses,
                "goal_ids": sorted(g["goal_id"] for g in L0_GOALS if cid in g["course_ids"]),
            }
        )

    # Assemble questions
    questions_out: list[dict] = []
    seen_ids: set[str] = set()
    seen_prompts: set[str] = set()
    practice_families_by_skill: dict[str, set[str]] = {}
    holdout_families_by_skill: dict[str, set[str]] = {}

    skill_meta_by_id = {s["skill_id"]: s for s in skills_out}

    # 1. Preserve all 1,440 baseline questions verbatim (+ origin/course/l2 metadata optional; keep baseline exact keys + origin)
    for bq in baseline_questions:
        q = dict(bq)
        q["origin"] = "baseline_1x"
        validate_question_record(q)
        assert q["id"] not in seen_ids, f"Duplicate baseline id: {q['id']}"
        pkey = normalize_prompt(q["prompt"])
        assert pkey not in seen_prompts, f"Duplicate baseline prompt: {q['prompt']}"
        seen_ids.add(q["id"])
        seen_prompts.add(pkey)
        if q["split"] == "practice":
            practice_families_by_skill.setdefault(q["skill_id"], set()).add(q["family"])
        else:
            holdout_families_by_skill.setdefault(q["skill_id"], set()).add(q["family"])
        questions_out.append(q)

    # 2. Load eligible live bank/out questions for the 120 added skills
    added_skill_ids = {sid for sids in ADDED_SKILLS_BY_COURSE.values() for sid in sids}
    live_by_skill_band = load_eligible_live_questions(added_skill_ids, seen_prompts)

    # 3. Fill all 120 added skills x 2 splits x 3 bands x 6 questions = 4,320 questions
    next_q_num = 1
    live_used_count = 0
    template_used_count = 0

    for cid, sids in sorted(ADDED_SKILLS_BY_COURSE.items()):
        for sid in sorted(sids):
            fn = TEMPLATES[sid]
            for split in ("practice", "holdout"):
                band_lists_by_v: dict[int, tuple[list, list, list]] = {}
                for v in (0, 1, 2):
                    res = fn(v, split)
                    assert isinstance(res, tuple) and len(res) == 3, f"{sid}({v}, {split}) must return 3-tuple"
                    for b_items in res:
                        assert len(b_items) == 3, f"{sid}({v}, {split}) each band must return 3 items, got {len(b_items)}"
                    band_lists_by_v[v] = res

                for b_idx, band in enumerate(("easy", "medium", "hard")):
                    chosen_band: list[dict] = []

                    # Take up to 2 single-skill live questions in practice split for authentic variety
                    if split == "practice":
                        live_candidates = live_by_skill_band.get((sid, band), [])
                        for lq in live_candidates:
                            if len(chosen_band) >= 2:
                                break
                            pkey = normalize_prompt(lq["prompt"])
                            if pkey in seen_prompts or lq["id"] in seen_ids:
                                continue
                            lq = dict(lq)
                            lq["course_id"] = cid
                            lq["l2_id"] = skill_meta_by_id[sid]["l2_id"]
                            seen_ids.add(lq["id"])
                            seen_prompts.add(pkey)
                            practice_families_by_skill.setdefault(sid, set()).add(lq["family"])
                            chosen_band.append(lq)
                            live_used_count += 1

                    # Fill remaining slots cleanly across variants v=0,1,2 and item slots 0,1,2
                    candidate_slots = [
                        (0, 0), (1, 0), (2, 0),
                        (0, 1), (1, 1), (2, 1),
                        (0, 2), (1, 2), (2, 2),
                    ]
                    for v, q_pos in candidate_slots:
                        if len(chosen_band) >= 6:
                            break
                        item = band_lists_by_v[v][b_idx][q_pos]
                        item_band = band_for_difficulty(item.difficulty)
                        assert item_band == band, (
                            f"Band mismatch in {sid}({v},{split})[{band}]: got {item_band} diff={item.difficulty}"
                        )
                        pkey = normalize_prompt(item.prompt)
                        if pkey in seen_prompts:
                            continue
                        if split == "practice" and item.family in holdout_families_by_skill.get(sid, set()):
                            continue
                        if split == "holdout" and item.family in practice_families_by_skill.get(sid, set()):
                            continue

                        qid = f"q4_{next_q_num:04d}"
                        next_q_num += 1
                        qrec = {
                            "id": qid,
                            "course_id": cid,
                            "l2_id": skill_meta_by_id[sid]["l2_id"],
                            "skill_id": sid,
                            "split": split,
                            "difficulty": item.difficulty,
                            "band": item_band,
                            "format": item.format,
                            "family": item.family,
                            "prompt": item.prompt.strip(),
                            "options": item.options,
                            "answer": item.answer,
                            "origin": f"template_v{v}",
                        }
                        validate_question_record(qrec)
                        seen_ids.add(qid)
                        seen_prompts.add(pkey)
                        if split == "practice":
                            practice_families_by_skill.setdefault(sid, set()).add(item.family)
                        else:
                            holdout_families_by_skill.setdefault(sid, set()).add(item.family)
                        chosen_band.append(qrec)
                        template_used_count += 1

                    assert len(chosen_band) == 6, (
                        f"Could only collect {len(chosen_band)}/6 questions for {sid} {split}/{band}"
                    )
                    questions_out.extend(chosen_band)

    # Full verification pass
    assert len(skills_out) == 160, f"Expected 160 skills, got {len(skills_out)}"
    assert len(questions_out) == 5760, f"Expected 5760 questions, got {len(questions_out)}"

    by_cell: dict[tuple[str, str, str], int] = {}
    diffs_seen: set[int] = set()
    formats_by_course: dict[str, set[str]] = {}
    practice_prompts: set[str] = set()
    holdout_prompts: set[str] = set()

    for q in questions_out:
        by_cell[(q["skill_id"], q["split"], q["band"])] = by_cell.get((q["skill_id"], q["split"], q["band"]), 0) + 1
        diffs_seen.add(q["difficulty"])
        cid = skill_meta_by_id[q["skill_id"]]["course_id"]
        formats_by_course.setdefault(cid, set()).add(q["format"])
        pk = normalize_prompt(q["prompt"])
        if q["split"] == "practice":
            practice_prompts.add(pk)
        else:
            holdout_prompts.add(pk)

    assert len(by_cell) == 160 * 2 * 3, f"Expected 960 cells, got {len(by_cell)}"
    assert all(c == 6 for c in by_cell.values()), "Every (skill, split, band) must have exactly 6 questions"
    assert diffs_seen == set(range(1, 11)), f"Missing difficulties: {set(range(1, 11)) - diffs_seen}"
    assert practice_prompts.isdisjoint(holdout_prompts), "Prompt leakage between practice and holdout!"
    for sid in selected_set:
        assert practice_families_by_skill.get(sid, set()).isdisjoint(holdout_families_by_skill.get(sid, set())), (
            f"Family overlap between practice and holdout for {sid}"
        )
    for cid in sorted(set(selected_map.values())):
        expected_fmts = {"numeric", "mcq", "msq"} if cid in ADDED_SKILLS_BY_COURSE else {"numeric", "mcq"}
        assert formats_by_course[cid] >= expected_fmts, (
            f"Course {cid} missing formats: {formats_by_course[cid]}"
        )

    summary = {
        "l0_goals": len(L0_GOALS),
        "l1_courses": len(courses_out),
        "l2_topics": len(topics_l2_out),
        "l3_skills": len(skills_out),
        "total_questions": len(questions_out),
        "baseline_questions": len(baseline_questions),
        "live_bank_questions_ingested": live_used_count,
        "template_questions_generated": template_used_count,
        "difficulties_covered": sorted(diffs_seen),
        "course_breakdown": {
            c["course_id"]: {
                "l2_topics": c["topic_count"],
                "l3_skills": c["skill_count"],
                "questions": c["skill_count"] * 36,
                "formats": sorted(formats_by_course[c["course_id"]]),
            }
            for c in courses_out
        },
    }

    if write_files:
        (HERE / "goals.json").write_text(json.dumps(L0_GOALS, indent=2) + "\n", encoding="utf-8")
        (HERE / "courses.json").write_text(json.dumps(courses_out, indent=2) + "\n", encoding="utf-8")
        (HERE / "topics_l2.json").write_text(json.dumps(topics_l2_out, indent=2) + "\n", encoding="utf-8")
        (HERE / "skills.json").write_text(json.dumps(skills_out, indent=2) + "\n", encoding="utf-8")
        hierarchy = {
            "snapshot_commit": "a164523a7387d63cb3c512bd16fca200408846b7",
            "goals": L0_GOALS,
            "courses": courses_out,
            "topics_l2": topics_l2_out,
            "skills": skills_out,
            "summary": summary,
        }
        (HERE / "kg_hierarchy.json").write_text(json.dumps(hierarchy, indent=2) + "\n", encoding="utf-8")
        with (HERE / "questions.jsonl").open("w", encoding="utf-8") as fh:
            for q in questions_out:
                fh.write(json.dumps(q, ensure_ascii=False) + "\n")

        # Save bank hashes & build stats
        bank_manifest = {
            "summary": summary,
            "sha256": {
                fname: hashlib.sha256((HERE / fname).read_bytes()).hexdigest()
                for fname in ("goals.json", "courses.json", "topics_l2.json", "skills.json", "kg_hierarchy.json", "questions.jsonl")
            },
        }
        (HERE / "bank_manifest.json").write_text(json.dumps(bank_manifest, indent=2) + "\n", encoding="utf-8")

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build or check the 4x expanded KG and question bank.")
    parser.add_argument("--check", action="store_true", help="Validate without writing files.")
    args = parser.parse_args()
    summary = build_expanded_bank(write_files=not args.check)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

# Data dictionary: data/student_profiles.json (Plux)

169 synthetic profiles. The first 144 are the set the evals/students checks ran on (unchanged, except C039 hours). C145-C169 are supplementary: added for this export only, never run through those evals (see `source_set` in `data/profile_edge_tags.csv`).
Most evidence fields are `{value, source, strength, as_of}`: `source` says where it came from (transcript, diagnostic, self_declared, assumed), `strength` says how far to trust it (strong, medium, weak), `as_of` is the date.

| Field | Meaning |
| --- | --- |
| id | Unique id. Prefix S, C, T, E or N is the generator batch; N marks hand-defined persona archetypes. |
| synthetic | Always true. |
| programme.name / branch | Degree and branch, e.g. B.Tech Mechanical Engineering / mech. |
| programme.in_mvp | true: inside the programmes covered in depth (full plan). false: outside them, goal guidance only; the buddy cannot verify courses, prerequisites or credits. |
| year, semester | Current year (1-5) and semester (1-10). |
| onboarded_in_semester | Semester the student joined the buddy. |
| transcript_shared | Whether grades were shared. If false, CGPA and grades are absent. |
| cgpa | Value 0-10, evidence-wrapped. Missing when not disclosed. |
| courses_completed[] | code (knowledge-base course code), title, credits, semester, grade_point (0-10, missing if not shared), plus evidence fields. |
| courses_outside_kb | Count of completed courses with no knowledge-base entry. |
| backlogs[] | Failed or pending courses. Empty list if none. |
| goal.type / journey | Goal category (e.g. sde, quant, higher_studies, civil_services, startup, undecided) and its learning journey. |
| goal.statement | The student's own words, one line. |
| goal.certainty | clear, dual_with_fallback, or undecided. |
| goal.fallback | Second goal when certainty is dual_with_fallback. |
| goal.history[] | Earlier goals, for students who changed their mind. |
| goal.weeks_to_target, held_since_months | Time to the target and how long the goal has been held. |
| goal.supported | Whether the buddy has a journey for this goal. |
| interests[] | Self-declared interests (weak evidence). |
| skill_claims[] | Self-declared skill card and level (beginner, intermediate, advanced). Weak until backed by a diagnostic. |
| diagnostic[] | Assessed score per skill card, score_pct 0-100. Strong evidence. |
| consistency | Study habit, e.g. stop_start. |
| constraints.hours_per_week | Hours available outside classes. |
| constraints.open_elective_slots_left, credit_headroom_next_sem | Elective slots and spare credits next semester. |
| constraints.budget, schedule_disruptor, class_load | Money limits, events that disrupt study, and class workload. |
| constraints.eligibility[] | Eligibility cut-offs the student is near, e.g. a minor needing min_cgpa 7.5. |
| constraints.not_same_semester[] | Pairs of skills that must not share a semester. |
| preferences | resource_style, ai_use, motivation, step_length, video_language_barrier, language, voice_style. |
| outside_evidence[] | Evidence from outside the institute, e.g. an internship offer, with the journey it supports. |
| catalogue_ref | Where the course catalogue came from. Not student data. |

## Edge-case tags

See `data/profile_edge_tags.csv` (one row per profile id, tags separated by `;`: backlog, goal_change, near_cutoff, claim_exceeds_test, out_of_programme, undecided_goal, no_cgpa). Derived by `data/tools/make_edge_tags.py` from the profile fields, so no profile record carries a tag.

## Known gap: goal changes

Profiles with a goal history are 23 of 169 (about 14%). The real survey (92 students) has about 53% who changed their goal at least once, so the file under-represents goal changers. Reason: the base profiles come from a generator that was frozen for evals, and copying more would make the file mostly copies. The fix is a generator change after the 6 Dec deadline, filed as T289 (`ops/tasks/T289-synthetic-cohort-goal-change-share.md` on main).

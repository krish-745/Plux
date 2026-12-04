---
id: T249
type: task
owner: tech-3
status: done
stream: 3
links: [T207, T248, T250, T251]
assigned_by: tech-1 (at user request)
updated: 2026-12-04
---
# T249: Review the academic calendar seed

**Why:** T207 uses real public calendar dates with generic labels. The seed needs the source owner's review before merge.

**Do:** Review `seed/academic_calendar.csv` on `wbs/1.22-t207-calendar` at `228d2aca` against the public calendar. Check term and exam dates, all 17 holidays, tentative flags, no-teaching days, cohort-specific dates and timetable swaps. Keep source documents and identifying names out of the repository and task notes.

**Done when:** Record the review outcome and any corrections needed on this task. Confirm the seed has generic labels and no identifying source details; run the applicable anonymity check and report any pre-existing unrelated failures separately.

## Review outcome (2026-12-04, tech-3)

**Verdict:** Changes requested (1 date correction required before T251 merge; anonymity and generic labels pass).

### Required correction before merge
- **`2026-11-21` `term_end` (`Last day of classes`, row 64):** Change `start_date`/`end_date` from `2026-11-21` to `2026-11-20` (Friday). On the public Autumn 2026 calendar, classes end `2026-11-20` and End-semester exams start `2026-11-21` (Saturday). Also update `test_last_class_day_and_exam_window_both_remain_in_labels` in `tests/test_calendar_days.py` accordingly.

### Checklist summary (`seed/academic_calendar.csv` @ `228d2aca`, 69 rows, 0 schema errors)
- **Holidays (17/17):** All 17 dates, weekdays, and the 4 lunar-tentative flags (`2026-03-21`, `2026-05-27`, `2026-06-26`, `2026-08-26`) match the public 2026 holiday list. `2026-11-08` properly keeps separate `holiday` and `event` rows.
- **Term & exam dates:** Spring (`01-05`–`05-21`), Summer (`05-22`–`07-18`), and Autumn (`07-24`–`12-14`, plus `2027-01-04` Spring reg) match checked public dates except the `2026-11-21` `term_end` row above.
- **No-teaching days & tentative flags:** `2026-02-06` fest no-teaching day matches; all 17 holidays, 2 breaks, and 2 vacations carry `no_teaching=true`; tentative flags cover the 4 lunar holidays and 7 tentative campus events/fests/ceremony.
- **Cohort-specific dates & timetable swaps:** Autumn cohort split (`ug_2026_intake` vs `not_ug_2026_intake`), induction (`08-01..03`), `08-06` add/drop, `06-03` Wed→Sat swap, `08-29`/`09-05`/`09-19`/`10-10` cohort swaps, and `11-19..20` Mon swaps (`not_ug_2026_intake`) match the public calendar.
- **Unverified secondary cells (not returned verbatim in public search snippets; spot-check if local source sheets are checked before T251):** Spring `01-06` term_start, `01-17`/`02-14`/`04-18` swaps, `01-23..25` event, `05-07` end-sem end, `05-13..16` make-up; Autumn `07-27`/`07-31` reg, `08-06` ceremony, `09-12..13` event, `09-20..28` mid-sem / `09-29..10-03` break / `10-04..05` make-up, `10-24` swap, `12-05..06` end-sem make-up.

### Follow-up notes for `tech-1` / T251 (non-blocking)
- **Spring cohort scoping:** `2026-01-05` (`Registration`) and `2026-01-12` (`Add/drop deadline`, `Late registration`) use `not_ug_2026_intake`, while `2026-01-06` (`Classes begin`) and all other Spring rows use `all`. Confirm intended uniformity.
- **Tentative holiday handling:** The 4 lunar-tentative holidays set `no_teaching=true, tentative=true`. `prototype/api/CALENDAR_T207.md` keeps normal classes until confirmed, while `app/calendar_days.py` currently treats all `holiday` rows as `no_teaching=True` regardless of `tentative`.

### Anonymity & generic labels
- **Confirmed clean:** `seed/academic_calendar.csv` uses generic labels only across all 31 `(kind, label)` pairs, has a generic `# SOURCE:` comment, and has **0 matches** against `team.yaml` names, `docs/anonymity.md` institute/place/fest/domain rules, roll-number format, emails, phone numbers, URLs, or local paths. All 22 changed files and commit metadata in `228d2aca` also pass with 0 matches.
- **`scripts/anonymity-check.sh` on `228d2aca`:** No matches in `seed/academic_calendar.csv` or the `228d2aca` diff. Pre-existing unrelated repo-wide failures reported separately:
  - Git history: older commits with non-alias author/committer identities and `Co-Authored-By` lines.
  - Tree matches (unrelated files): `team.yaml` name substring hits in `seed/rules/elective_syllabus.jsonl` and `experiments/.../a1_log.txt`; local user-path prefix matches in `experiments/preSeededQuestionGeneration/`, `ops/handoffs/2026-11-17-p11-build-pause.md`, and `ops/handoffs/2026-11-17-p11-worker-brief.md`; synthetic test emails in `app/qgen/tests/test_qgen.py`, `experiments/prototype-v1/prototype/api/tests/test_memory_context.py`, and `prototype/api/tests/test_compaction.py`.
  - Local warning: `.anonymity-local` absent (compensated by explicit check against `docs/anonymity.md` rules above).

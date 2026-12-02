---
id: T076
type: task
owner: tech-1
status: doing
stream: 4
feeds: []
assigned_by: product-lead
links: [R-210, R-241, T041, T047, T052, T057, T075]
updated: 2026-12-02
---
# T076: Safely review student-contributed items

**Delivery prerequisites and decisions** — [T047](T047-build-item-families.md)/[T057](T057-adobe-cases-data-behind-the-plan.md) review/release, [T041](T041-deep-goal-source-map-collection.md) purpose permissions, Notebook opt-in and [T052](T052-wire-the-engine-in-shadow.md) author filter

**Rows:** R-210 R-241. **Proposed owner:** tech-1; product lead owns opt-in UI; tech lead approves privacy and no-provider boundary.
- Goal/boundary: opted-in questions help the bank without exposing their author or counting as the author's proof. Reuse release gates T057/T047 and Notebook intake; code gates review, family and visibility, human reviewer approves.
- Paths/base: `bank/*`, `kg/*`, T041 source policy, T075, T052 selection filter. No inferred sharing or raw student submissions to provider.
- Check S→F: share synthetic original varied item; appears anonymously in review queue, not live until vetted and versioned, author never offered it as proof even after release. A declining student, duplicate, item with answer in prompt and restricted-source canary never lands in release. Distinguish T057's quarantine of existing released items from intake.
- Handoff: Data/Mastery. Intake/review/sanitized provenance contract and gate results. Fallback review-only synthetic queue, without public or outward sharing.

## Notes

- 2026-12-02 (tech-1): **Built and pushed on `wbs/4.1-student-items` (13435599), not merged.** Checks, queue, publish, reset, export and label are in; 70 tests pass.
  - **How it works:** a student's shared question is checked by code only (consent, shape, size, answer leak, personal info, restricted marker, word-overlap duplicate at 0.8). It waits in `bank_submissions`; the author sits in `bank_submission_authors`, which review never reads. An admin command (`python -m bank.intake list|show|approve|reject|retire`) publishes it as `origin` and `source` `student`, trust `proposed`. It is practice only, never proof: the model checks that reach `machine-checked` would send student text to the provider.
  - **Reset and export:** a seed reset removes the queue and published student items; seed export skips them. A source label "Written by a student, reviewed by admin" replaces the old fall-back to a past paper.
  - **Files outside stream 4 (tech-3 to review):** `kb/migrations/021_student_items.sql`, `kb/src/kb/sources.py`, `kb/tests/test_retrieve.py`.
  - **tech-2 (T052):** pass `bank.intake.authored_ids(student_id)` into `questions_for(..., exclude=...)`. Until then nothing stops the author being served their own question. Also say whether retiring a question keeps students' past answers on it.
  - **Product lead (T075):** the share button and opt-in. Only the review command exists.
  - **Tech lead:** confirm the app reads `kg_questions` here and not the runtime branch's own `question` table, and accept practice-only.
  - **Known limits:** reworded duplicates can pass (G6 report: 1 of 10 planted rewordings caught); the restricted-marker list holds only a test string until T041's policy supplies real markers; skill suggestions come from word match and can be weak, so the admin picks the skill.
  - **Not done:** a web admin page; `overlap-check.sh` did not run in the build environment.

- 2026-12-02 (learning-loop eval): The generated-prerequisite batches are authored evaluation candidates staged in a disposable bank. The student opt-in queue and student-written question eligibility stay under T076/T052. Reuse the inventory and replay as an intake-to-release test for code-keyed families while keeping student-submitted items in their own trust path.

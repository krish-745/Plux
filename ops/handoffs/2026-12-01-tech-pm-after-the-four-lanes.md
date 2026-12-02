# Handoff: everything PRD v2 still needs after the four lanes (tech-pm, 2026-12-01)

Draft. The four lanes (tech-1, tech-2, tech-3, tech-pm) come first, as set in `2026-12-01-tech-pm-one-day-plan.md`. This file lists the rest of PRD v2, so nothing is lost. It starts only after the four lanes reach their green line. Built from the requirement register (`05`, `05b`, `05c`, `05d`) and `09`, not from a status check: verify each row's state before you assign it. Owners shown are the register's streams; who actually takes a row is the leads' call.

## 1. Finish the P0 rows that are not green (14 rows on the ladder, 4 not today)

| Rows | What | Stream (register) | Waits on |
| --- | --- | --- | --- |
| R-037, R-043, R-044, R-045 | Trail with the cup; Board runtime; focus tags drive the pointer; generated lessons. No code on any branch. The design prototype's Board, holo pack, avatar and trail are on `wbs/1.3-holo-card` | 1 (shared 6) | Q-FRONT default (MVP 1.1's app is the base, design pieces ported in), a named person |
| R-009, R-014 | README scope; plain-word change cards | 1 | product lead |
| R-021 | Teach-a-junior opener leading to a test-out | 1, 5 | tech-2 loop work |
| R-028, R-029, R-048 | Timed mock places itself; re-diagnosis; cheap restart | 5 | proof rule (R-025) |
| R-032, R-033, R-035 | Daily Deck; calibration stat; streak freezes | 5 (shared 1) | points maths R-194 |
| R-038, R-046 | Proactive to-dos (minimum); model and effort picker | 6 | seed to-dos R-125; Q-MODEL |
| R-052, R-053, R-054 | Baselines and oracle share; judge presets; README and video | 2, 7, 1 | the merged base |

## 2. Connect the frontend to the new endpoints

- The contract file `docs/architecture/v2-contracts-2026-12-01.md` (created today by T054) says what each screen must call. After the lanes land, tech-pm walks every screen in `prototype/web` against it.
- New surfaces the PRD asks for (stream 1, P1): left rail (R-187), the dock that reads the page (R-188), changes tray (R-189), Today one thing at a time (R-227), the four proof words (R-190), the weekly ring (R-196), the first minute (R-197), What Plux knows (R-305), the notebook (R-178 to R-186), exam countdown (R-192), quick capture (R-163), class recap (R-161), `.ics` reminders (R-162, R-220).
- Port the design prototype: holo pack, avatar variants (R-124), trail, then the copy deck (R-158) with the `/humanizer` pass.

## 3. Platform, Docker and the hard constraints (PS section 6.1)

- Clean-clone `docker compose up`, amd64 and arm64 built (R-001, R-352), each image and the total under 5 GB, boots with no key (R-374), Compose lint and no unpinned images (R-376), submission build excludes the agent layer, `ops/` and `.claude/` (R-377).
- LiteLLM pinned by hash (R-004), offline flags in every image, `pip-audit` and `npm audit`, base images by digest.
- The egress test for every call type on the full stack (R-002, R-272), with voice on if voice ships.
- The degraded-mode suite (R-273), circuit breaker and daily token cap (R-270, R-271), cost and latency view (R-274).
- Langfuse off, no keys (D015). The old `Co-Authored-By` commits on main block `scripts/anonymity-check.sh`; the tech lead decides on a history rewrite.

## 4. P1 rows by stream (after sections 1 to 3)

- **Stream 1:** packs, daily chocolate problem, outside check-in, say-back fallback, hint cost, streak repair, stop rule, ghost run (R-150 to R-159); trail extras (R-157); when-then plan (R-160); "That's wrong" and Plux calls your bluff (R-221, R-222); solo rate (R-127); Studio (R-355); fix-this-screen (R-357); numbers case (R-360); survey (R-353).
- **Stream 2:** two cohorts (R-170), Langfuse experiments (R-174), evals from the graph (R-238), graph audit (R-242), red team (R-171), LLM judges with kappa (R-172), the 12-cell benchmark (R-173), persona evals (R-123), data quality suite (R-347), studio evals (R-372), hidden-truth gains (R-344), PS examples as profiles (R-373), three-semester simulator (R-345), human sample and labels (R-348, R-370), the one-command mechanism map (R-275).
- **Stream 3:** minors, electives and rules as tables (R-349, T033), `sources.csv` with hashes (R-350), campus data anonymised (R-369), the deep-goal source map (R-378, T041), seed to-dos for places, people and exams (R-125).
- **Stream 4:** release gates with a report (R-131), item families (R-132, R-264, T047), frozen bands (R-133), report a wrong question (R-134), course-pattern practice (R-165), generate where the graph hurts (R-240), students grow the bank (R-241), embeddings at 768 dimensions (R-351), 35 skills anchored (R-354), the deep goals Quant, Designer, Founder, GATE (R-363, R-365, R-366, R-368), distractor diagnosis (R-265), timestamps if Q-DATA arrives (R-135), PPR spike (R-277, P2).
- **Stream 5:** points maths and comebacks (R-194, R-195), modality routing (R-106), next item by target chance (R-136), CPI runway (R-142), walk-back (R-231), one answer several skills (R-233), bite length (R-137), harder proof pays (R-138), higher studies (R-141), campus weather (R-143), try-before-you-pay (R-166), dependents order (R-232), course pricing (R-234), exam sprint and outside practice (R-243, R-244), interest versus evidence (R-340, R-341), the market game (R-364), grading rule (R-356), plan value score and triggers (R-252, R-254), calibration (R-250), FSRS shadow (R-251).
- **Stream 6:** memory beyond the first rows (R-306, R-309, R-312, R-314, R-315, R-316), the talk and roleplay lanes (R-255), open-answer grading (R-253), voice (R-101 to R-105), role play, viva, answer writing, teach-back, Just talk, switch rehearsal (R-107 to R-110, R-120, R-122), tone and moods (R-198), honest radar (R-126), generated lessons for every card (R-139), outside evidence with a viva (R-371), dev MCP server and the rate-limit and no-tools fallbacks (R-175 to R-177), the frontier block and "no graph, no claim" (R-236, R-237), walk-back (R-231).
- **Stream 7:** the semester timeline (R-346), admin clock extras, judge presets.

## 5. P2 and unlabelled rows

- The live P2 rows in `05b` §5b.11 (21 rows; R-200, R-201, R-216, R-218 are retired and still listed). Do them only after everything above.
- The 05c mechanism rows with no priority (R-246 to R-278) that are not already in a lane: confirm each one's priority with the tech lead before doing it. R-246 and R-272 are called P0 changes in `05c`.

## 6. Submission deliverables (PS section 6) and the demo

- The README (with the model name in `.env.example` and the LLM versus deterministic split, PS section 5), the product rationale document (PS 6.5), the demo video, and 2 to 3 dissimilar goal journeys (Q-DEMO2).
- Judge-session rehearsal: JDG-01 to JDG-17 from the admin presets (`07` §7.2), including a model switch (JDG-14) and an offline compose (JDG-15).
- The survey (N of at least 60), the `/humanizer` pass on everything judges read, `scripts/anonymity-check.sh`, `scripts/submission-snapshot.sh`, and a clean-clone run on a second machine.
- The risks `08` is missing: capacity, licences for link-only UPSC and GATE material, minors and consent, the "Plux" trademark, the 768-dimension change, the unrun arm64 build.

## 7. Decisions still open (product lead and tech lead)

Q-FRONT, Q-ENGINE, Q-UNIT, Q-MODEL, Q-HINT, Q-FAMILY, Q-DEMO2, Q-KEYS (who samples answer keys), Q-PICK, Q-TOOLS, Q-SOL, the Advanced-level conflict (T045), whether T033 moves to tech-1, and the cut list for the Board, trail, voice and memory.

## 8. Suggested order once the four lanes are green

1. Section 3 (platform and hard constraints) and the full-stack egress test. These can fail the submission outright.
2. Section 1, the P0 rows not yet green, starting with whatever the product lead keeps from the Board and trail.
3. Section 2, the frontend wiring, screen by screen against the contract file.
4. Section 6, the README, video, survey and judge rehearsal, with the `/humanizer` pass.
5. Section 4 and 5, by stream, in the order of the register's slices, until the time ends.

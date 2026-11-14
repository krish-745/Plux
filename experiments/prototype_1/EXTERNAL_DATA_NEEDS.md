# What the pipeline needs from the external data nodes

Date 2026-11-14. Stream 5 (tech-2), written for stream 4 (tech-1), who owns the graph. Graph commit `4de3343` on `wbs/4.1-knowledge-graphs` (T019, D016). Numbers are measured from `kg/cs/ext/` and `kg/cs/goals.json` with the pull in `experiments/kg/base/`.

## What arrived, and what the pipeline now does with it

| Item | Count |
| --- | --- |
| New skills (external areas, 12 area files) | 473 leaf skills, 434 with prerequisites (167 into CSE skills, 333 into other external skills, 8 into ids that are neither CSE nor external skills; they may be skills of the interdisciplinary or AIDS courses) |
| External courses and web sources | 126 |
| Resources | 6,537, each linked to up to 4 skills: 3,542 teach, 1,258 discussion, 1,119 practice, 604 video, 14 platform |
| Goal links | software engineer 1,546 skills (1,019 CSE, 450 external, 77 other); AI engineer 1,308 (1,003 CSE, 170 external, 135 other) |
| Licences | 3,123 of 6,537 non-commercial (CC-BY-NC-SA); the rest CC-BY-SA, MIT and others; every resource has a link |
| Review state | all 6,537 are `proposed`: 5,279 tagged by claude-haiku, 1,258 mapped by tag; none checked by a person |

The pipeline now (commit after `70d3b64`):

1. **Loads** the external skills, resources and goal links (`realdata.load_external`).
2. **Recommends learning resources in the weekly plan.** Every lesson block (course, goal or repair) carries up to three resources for its topic: something to read, a video and something to practise with, best cover first, the student's preferred kind first. They have no minutes, produce no evidence and do not count toward the week's budget.
3. **Adds a self-study list.** The goal's external skills have no questions, so they cannot enter the check-and-prove loop. Each week the plan lists the 5 best ready ones (foundations first, only when the student's CSE prerequisites look known) with their resources.
4. **Verifies it.** Every recommendation must name a real resource that covers the topic and has a link.

## What the pipeline still needs, in order of how much it would help

### 1. Questions for the external skills (the biggest gap)

None of the 473 external skills has a question. That means:

- they can never be checked, so the belief cannot move on them and they can never be proven;
- they cannot sit in the weekly blocks (the loop would repeat them forever), which is why they are a read-only list;
- 450 of the 1,546 software-engineer targets (29%) and 170 of the 1,308 AI targets (13%) are in this state.

**Ask:** 3 quick questions (MCQ or short) per external skill that a goal needs, with the answer key. That is about 1,400 questions for the 450 + 170 skills at 3 each (the same number the check asks for). Generated and checked the way the CSE `derived` questions are (`pipeline/GENERATE.md`).

### 2. Questions for CSE skills that have none

932 of the 1,587 CSE skills have no question; 283 of them now have an external resource but still cannot be checked. For the goals: 433 software-engineer targets and 411 AI targets have neither a question nor a resource, so the plan cannot teach or check them at all.

**Ask:** first questions for the 433 + 411 goal targets that have neither (the overlap is large), then for goal targets with a resource but no question.

### 3. Time per resource and per question

No resource has a length, and no question has a time. The pipeline estimates a question from marks (1.8 minutes per mark, an assumption) and gives a note 20 minutes. It cannot put an external resource in the week's budget, because it has no minutes. Video summaries are empty for all 604 videos.

**Ask:** `expected_minutes` on every resource (a video's duration, a page's word count over a reading speed, a problem set's stated time) and on every question. Exam durations for the past-paper marks.

### 4. Level and fit of a resource

Cover weights have a median of 0.5, and 40% are under 0.5, so many resources cover a skill only partly. The graph does not say whether a resource is an introduction or advanced, what language it uses, or what it assumes. In the data the C topic `c_for_loop` is recommended an "R Tutorial: For Loops", which is the wrong language.

**Ask:**
- `level` (intro, core, advanced) per resource;
- `language` or context tag for programming resources (C, Python, R, SQL, none);
- `assumes`, the skills a resource needs first (a resource that needs a skill the student lacks should not be shown).

### 5. Practice with answers

1,119 practice resources, only 53 have a paired solution. A practice set the student cannot check is not an assessment, so the pipeline cannot turn it into evidence.

**Ask:** a solution or an answer key for each practice resource, or a flag that it has none, so the pipeline can tell evidence-grade practice from unchecked practice.

### 6. A person's check

All 6,537 resources and all goal links are `proposed`. The pipeline now shows them to students. Until someone approves a sample, a wrong recommendation (like the R tutorial) goes straight to a student.

**Ask:** approve a sample (for example the top resource of the 200 most-targeted skills), and record the error rate, so the pipeline can show only approved resources by default.

### 7. Problems in the data itself

- 8 `requires` edges from external skills point at ids that are not CSE or external skills (I did not check the IDE and AIDS skills). 3 leaves are cross-references (`ref`) to skills defined in another area.
- The graph's own tests (`kg/test_build.py`, 3 tests) fail on this commit: in the pulled copy, 105 problems are reported, for example external skills requiring a skill that belongs to an elective (for example `version_control_git` from `CSX31`) "ref it here or require a core skill". The build itself runs clean when I run it. Stream 4 should confirm which is right.
- `cse/out/graph.json` was not rebuilt for this commit: it still has no external skills and no resources. The pipeline reads `ext/` and `goals.json` directly, so it works, but anyone reading `out/graph.json` sees the old graph.
- CSX65 (summer internship) is 0-0-12 for 3 credits; the credit rule L + T + P/2 gives 6.

### 8. What the pipeline needs to give back (our side)

- A way to say a student finished a resource, so a self-study topic stops being offered. Today the list repeats until the data has a completion signal.
- Student feedback on a resource ("this was not useful") to rank resources by use, not by the model's cover weight.
- A difficulty for each question (the graph has a 1-10 field in the database; the pipeline does not read it yet).

## What I did not do

- I did not turn the external skills into topics the week can schedule: without questions the loop cannot prove them.
- I did not edit anything in the graph. Everything above is a request to stream 4.
- Resource links are never fetched. The pipeline only shows the link; PS section 5 allows no outbound call other than the LLM provider.

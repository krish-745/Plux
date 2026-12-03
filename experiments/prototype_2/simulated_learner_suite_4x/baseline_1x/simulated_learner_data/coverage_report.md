# Simulated Learner Dataset Coverage & Validation Report

Validation status: **PASSED** (all schema, hash, foreign-key, temporal, grading, and split checks passed).

## 1. Cohort & Splits
- Learners: **120** (`development`: 40, `evaluation`: 80)
- Cases: **144** (`development`: 48, `evaluation`: 96), multi-case learners: **24**
- Self-reports: `{'unknown': 28, 'beginner': 77, 'intermediate': 80, 'advanced': 16, 'None': 31}`

### Archetypes
| Archetype | Learners |
| --- | ---: |
| `careless_erratic` | 8 |
| `fast_exponential` | 9 |
| `fragile_crammer` | 9 |
| `gradual_power` | 9 |
| `guesser_rusher` | 8 |
| `hint_dependent_scaffolder` | 8 |
| `intermittent_inconsistent` | 7 |
| `miscalibrated_overconfident` | 7 |
| `miscalibrated_underconfident` | 7 |
| `misconception_prone` | 7 |
| `prerequisite_gapped` | 8 |
| `rusty_returner` | 7 |
| `s_curve_aha` | 9 |
| `slow_durable` | 8 |
| `step_plateau` | 9 |

## 2. Availability, Missed Sessions & Session Gaps
- Scheduled availability windows: **5106**
- Attended study sessions: **4442**
- Missed availability windows: **664**
- Inter-session gaps >= 3 days: **441**
- Inter-session gaps >= 7 days: **60** (max: **17.0** days)

## 3. Held-Out Assessments
- Total assignments: **8928**
- Outcome status counts: `{'answered': 8187, 'skipped': 73, 'not_covered': 404, 'abandoned': 0, 'never_opened': 264}`
- Assignments by split: `{'development': 2976, 'evaluation': 5952}` | Completed: `{'development': 2749, 'evaluation': 5438}`
- Assignments by course: `{'CSX07': 4619, 'CSX09': 4309}` | Completed: `{'CSX07': 4250, 'CSX09': 3937}`
- Assignments by band: `{'easy': 3230, 'medium': 2821, 'hard': 2877}` | Completed: `{'easy': 3007, 'medium': 2607, 'hard': 2573}`
- Assignments by format: `{'numeric': 4999, 'mcq': 3699, 'msq': 230}` | Completed: `{'numeric': 4553, 'mcq': 3409, 'msq': 225}`
- Assignments by checkpoint: `{'baseline': 1728, 'interim': 2304, 'final': 2880, 'delayed': 2016}` | Completed: `{'baseline': 1336, 'interim': 2133, 'final': 2810, 'delayed': 1908}`
- L3 skills with 0 assignments: `[]`
- L3 skills with 0 completed assessment responses: `[]`

## 4. Practice Coverage & Interactions
- Practice opportunities: **48719** (`close_reasons`: `{'submitted': 42114, 'skipped': 191, 'not_covered': 221, 'abandoned': 6193}`)
- First attempts: **48296**, Retries (`attempt_number >= 2`): **30283**
- Hints total: **21393** (`nudge`: 17178, `step`: 4215)
- Hints before first submission: **8381**, between submissions: **13010**, after last: **2**
- Solution reveals: **3330**, post-reveal submissions: **575**
- Subsequent presentations of same question: **9477**
- (case, skill) pairs with >= 2 wrong answers: **4369**
- Practice by split: `{'development': 16300, 'evaluation': 32419}`
- Practice by course: `{'CSX07': 23051, 'CSX09': 25668}`
- Practice by band: `{'easy': 11245, 'medium': 19699, 'hard': 17775}`
- Practice by format: `{'numeric': 38795, 'mcq': 9165, 'msq': 759}`
- L3 skills with 0 practice opportunities: `[]`

## 5. Durations & Private Reference
- Submissions with positive `active_ms`: **84928**
- Submissions with zero `active_ms` (`0`): **68**
- Submissions with missing `active_ms` (`null`): **1770**
- Total observed active attempt hours: **944.06 h**
- `private_reference.jsonl` rows: **27840** (`scales`: `['latent_skill_mastery_prob_0_1']`)

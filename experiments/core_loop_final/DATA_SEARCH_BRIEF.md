# Brief for the data-search agent: real data to test the core loop

You are searching the web for **public datasets** that we can replay through our learning engine, the core loop in
this folder (`README.md`). Find the datasets closest to how real Funda students will use it. Return a ranked
shortlist in the format at the end. You only search and report. Do not download large files, sign up for accounts,
or send anything from this repo to any website.

## 1. What Funda is and whose data we want

Funda is a study companion for **university students in India, mainly undergraduate engineering (computer science
first)**. A student works on one skill at a time: a node in a course's knowledge graph, with prerequisites. For each
skill the engine picks practice questions, gives hints when asked, decides when the skill is proven, and later
brings it back for spaced reviews over days and weeks.

So the ideal dataset is:

- **Who:** college or university students (first choice), then senior high school (ages 16–18), then anything younger.
- **What:** STEM, in this order: CS and programming, maths (calculus, linear algebra, discrete maths, probability),
  physics and engineering, then other subjects.
- **How:** logs from an **adaptive tutor, homework system or practice platform**, with one row per attempt. Exam
  results alone are not enough.
- **When:** real timestamps covering **at least several weeks**, where students come back to the same skill on
  different days.

## 2. What the engine reads from each answer

Each answer becomes one event. Map every dataset you find onto these fields and say which ones are missing.

| Field | Meaning | Priority |
|---|---|---|
| `learner_id` | anonymised student id | **must** |
| `item_id` | question id, the same across students | **must** |
| `skill_id` | the skill or concept tag(s) the question tests | **must** |
| `at` | timestamp of the attempt (date and time) | **must** |
| `first_correct` | was the **first** try right | **must** (or derivable from attempt order) |
| `final_correct` / `attempts` | did they get it right in the end, after how many tries | high |
| `hints_before_first` | number of hints used before the first try | high |
| `revealed` | they saw the answer (bottom-out hint, "show solution") | high |
| `active_ms` | time spent on the question | high |
| item `format`, `n_options` | MCQ, multi-select, numeric, open; number of choices (sets the guessing floor) | medium |
| item `difficulty` | difficulty written by the author, or anything we can map to a 1–10 scale | medium |
| item `family` | template or problem family, so that two variants of one problem count as related | medium |
| skill prerequisites | a skill graph or ordering between concepts | medium |
| **outside check of mastery** | a post-test, final exam, delayed test or later course grade per student and skill | **very high, rare** |

Item text is nice to have but not needed. Prefer datasets that are already anonymised.

## 3. Which parts of the loop each dataset can test

The engine has six parts. A dataset need not test all of them. Say which ones it can test, and why.

| Part | What it does | What the data must have |
|---|---|---|
| **A. Pooled LKT opener** | predicts a student's first answers on a new skill, using weights fitted on other students | many students (1,000+), skill tags, first tries, students who start new skills |
| **B. IRT with learner prior** | takes over once item difficulties are known; starts a new skill at the student's level on their other skills | many students per item (≥10 first tries per item, ideally 50+), each student on several skills |
| **C. Nightly item calibration** | re-estimates item difficulty from answers | same as B; an authored difficulty to compare against is a bonus |
| **D. S2 Signal-Elo mastery and proof** | uses hints, retries, reveals, time and difficulty to decide a skill is proven at 0.70 | hints, retries, time, plus an **outside check of mastery** to count false proofs (proven but did not know it) and missed masters |
| **E. FSRS-6 reviews** | schedules reviews; refit needs ≥1,000 reviews | the same student on the same skill or item again after gaps of **days to weeks**, with right or wrong outcomes |
| **F. LKT→IRT gate** | lets IRT take over when it predicts better | ≥500 answers on well-answered items within 30 days |

Part D is our weakest evidence. Today its numbers come only from simulated students. **A dataset with a real outside
check of mastery (a post-test or a later exam on the same skills) is worth the most**, even if it is small.

## 4. What we already have (do not bring these back as new finds)

- **XES3G5M** (primary-school maths, China): the LKT weights were fitted on it. Testing on it again is circular. List
  it only if you find a split or extension we have not used.
- **ASSISTments** (middle-school maths, US): used for an FSRS replay. List another release only if it adds something
  the others lack, such as the post-test or later-outcome data in some releases, and say which release.

## 5. Places to search, and leads to check

Search widely; these are starting points, not answers. Check each claim on the dataset's own page.

- **CMU DataShop / LearnSphere:** many college courses from the Open Learning Initiative (statistics, engineering
  statics, chemistry and others) and Cognitive Tutor logs with steps, hints and timing. Check which ones are public,
  which have a pre- or post-test, and the licence.
- **Programming at university:** CSEDM data challenge, ProgSnap2 datasets (for example CodeWorkout CS1 logs),
  Blackbox, and university autograder logs. These have repeated attempts. Check for skill tags and final exam scores.
- **KDD Cup 2010** (Algebra and Bridge to Algebra): steps, hints and many attempts; high-school level.
- **EdNet** (Korea, English test prep), **Junyi Academy** (Taiwan, maths), **Eedi / NeurIPS 2020 Education Challenge**
  (maths diagnostic questions), **MOOCCubeX** and other MOOC exercise logs: check level, hints, time span and licence.
- **Spaced-repetition logs** (for part E only): Duolingo half-life regression data, MaiMemo, the FSRS benchmark's
  Anki review logs. Say clearly that they test reviews only.
- **Indian sources:** NPTEL, SWAYAM or any Indian university or coaching-platform practice data released for research.
  This would be the closest match. Report anything you find, even if access needs a request.
- **General indexes:** pyKT and EduData dataset lists, Papers with Code, Hugging Face, Kaggle, Zenodo, OSF,
  Harvard Dataverse, ICPSR, and recent EDM, LAK, AIED and NeurIPS datasets-track papers (2022–2026).

Example queries: `knowledge tracing dataset university students hints response time`, `college course tutor log
dataset post-test`, `CS1 programming exercise dataset final exam grade`, `spaced practice dataset delayed test
students`, `DataShop public dataset OLI pretest posttest`.

## 6. Hard rules

- **Public and legal:** the licence or terms must allow research use. Say exactly what they are (for example
  CC BY 4.0, "research only, citation required", "data request needed"). Leave out anything leaked, scraped or
  needing someone else's login.
- **No personal data:** students must be anonymised. Leave out datasets with real names or contact details.
- **Send nothing out:** search only. Never upload or paste repo content, code or our data into any site or form.
- **Say what you checked:** each fact in your report needs a source URL. If you could not confirm something, write
  "not confirmed" instead of guessing.

## 7. How to score each dataset (out of 100)

| Criterion | Points |
|---|---|
| Population: university = 20, senior high school = 12, middle school = 6, younger = 3 | 20 |
| Subject: CS or programming = 10, college maths, physics or engineering = 9, school maths = 6, other = 3 | 10 |
| Must-have fields all present (section 2) | 15 |
| Hints, retries, reveals and time present (3 points each, plus 3 if all four) | 15 |
| Outside check of mastery (post-test, delayed test, exam), linked per student | 15 |
| Revisits after gaps of days or weeks (part E) | 10 |
| Scale: ≥1,000 students and ≥10 answers per item on most items | 5 |
| Skill graph, prerequisites, item families or authored difficulty | 5 |
| Easy access: direct download with an open licence = 5; request needed = 2 | 5 |

## 8. What to return

Write one markdown report with:

1. **Top 3 picks**, one paragraph each: why it is the closest to Funda, which parts (A–F) it tests, and its biggest gap.
2. **Shortlist table** of 5–12 datasets: name, score, population and subject, students / items / answers, time span,
   parts A–F it tests, licence, link.
3. **One card per shortlisted dataset:**

```
### <Dataset name> (<year>) — score NN/100
- Link(s): dataset page, paper, download
- Who and what: level, country, subject, platform
- Size: students, items, skills, answers, time span
- Licence and access: exact terms; direct download or request; size of the files
- Field mapping:
    learner_id <- ..., item_id <- ..., skill_id <- ..., at <- ...,
    first_correct <- ..., final_correct/attempts <- ..., hints_before_first <- ...,
    revealed <- ..., active_ms <- ..., format/n_options <- ..., difficulty <- ...,
    family <- ..., prerequisites <- ..., outside mastery check <- ...
  (write MISSING where it is not there, and suggest a stand-in if one exists)
- Tests parts: A B C D E F (say why for each)
- Gaps and risks: e.g. multi-skill items, no first-try flag, very short time span, high-school only
- Sources checked: URLs
```

4. **Rejected:** datasets you looked at and dropped, with one line each on why.
5. **Open questions:** anything that needs a human, such as data requests or unclear licences.

Keep it factual and short. Write in plain words, and cite a URL for each fact.

# Brief for the data-search agent: public data to test our memory model (FSRS-6 and rivals)

You are searching the web for **public datasets** that let us check how well our review scheduler predicts
forgetting, and compare it with other memory models. Return a ranked shortlist in the format in section 8.
You only search and report. Do not download large files, sign up for accounts, or send anything from this repo
to any website.

This brief covers **reviews and memory only**. The wider brief for the whole core loop is `DATA_SEARCH_BRIEF.md`
in this folder; its places to search (section 5) are useful starting points here too.

## 1. What the model does, in one paragraph

A student proves a skill. From then on the engine keeps one **FSRS-6 memory card per (student, skill)**. Each time
the student meets that skill again on a **later calendar day**, the first answer that day is a review, graded:

| Grade | When |
|---|---|
| Again (1) | wrong |
| Hard (2) | right, but used a hint or took more than 1.5x the expected time |
| Good (3) | right, unaided, normal speed |

There is no Easy grade. Later answers on the same day do not count as reviews. The card predicts the chance of
recall at any moment; reviews are scheduled for when it falls to **0.90**. Code: `reviews.py`, `engine/fsrs.py`,
`config.py`, `nightly.py` (refit).

## 2. The question the data must answer

> Given a student's past graded reviews of one item or skill, how well does a model predict whether they get it
> right on the **next** attempt after a gap of days to weeks?

We score this with **log loss** (and calibration, and AUC as a side check) on **students held out of fitting**.
Every dataset must let us replay histories in time order and score the next answer. We want to compare at least:
FSRS-6 with default weights, FSRS-6 refit on the data, our fixed review ladder, and rivals such as half-life
regression (HLR), ACT-R, DASH, SM-2, Ebisu and simple logistic models (PFA/LKT style). So the data must not be
tied to one of these models.

## 3. What we need from each row

One row per attempt (or per review). Map every dataset onto these fields and say which are missing.

| Field | Meaning | Priority |
|---|---|---|
| `learner_id` | anonymised student or user id | **must** |
| `item_id` or `skill_id` | what was recalled; stable across students. Skill tags are better for us, item ids are fine | **must** |
| `at` | timestamp, at least to the **day**; to the second is better | **must** |
| `correct` | right or wrong (or a rating we can map to Again/Hard/Good) | **must** |
| `attempt_order` | order within a day, so we can find the first answer of each day | must, or derivable from `at` |
| `response_ms` | time taken to answer (lets us build "Hard = slow") | high |
| `hint_used` / `revealed` | hint or answer shown before answering (lets us build "Hard = hinted") | high |
| native rating | Again/Hard/Good/Easy button, or a confidence score | high |
| `n_options` / format | MCQ with how many choices, or free recall (sets the guessing floor) | medium |
| first-learning marker | when the item was first studied or mastered, so we can start the card there | medium |
| scheduler used | which algorithm, if any, chose when items came back (see 4.3) | medium |
| learner info | level, age band, course; nothing identifying | low |

## 4. What makes a dataset good for this test

### 4.1 Gaps and repeats (the most important part)

- The same student must meet the same item or skill **again after real gaps**: ideally a spread from 1 day to
  several weeks or months. Data where every repeat is within one session or one day is useless here.
- Many histories with **3 or more reviews** on separate days.
- Enough volume: at least **1,000 reviews on separate days** after the first meeting (our refit's minimum), with
  **10,000+** and **500+ students** preferred so a 25% held-out split by student still has power.
- **Both outcomes**: a fair number of forgotten items (wrong after a gap). A log where everyone is 99% right
  cannot tell models apart.

### 4.2 Who and what (closeness to our students)

Our students are Indian university undergraduates, mainly engineering and computer science. Rank closer data
higher, in this order:

1. University or college STEM: CS, programming, maths, physics, engineering.
2. Senior high school (16–18) STEM, or competitive-exam preparation.
3. Any school-age STEM practice.
4. Flashcards and language learning (Anki, Duolingo-style). These are still very useful: they are large and
   built for exactly this question. Mark them as "memory only, different domain".
5. Lab memory experiments (spacing or retention studies with set delays). Small, but the gaps are not chosen by
   an algorithm, which removes the bias in 4.3. Report them if the raw trials are public.

### 4.3 Who chose the gaps (scheduler bias)

When an algorithm (SM-2, FSRS, Duolingo's own) chose when items came back, the gaps are not random: items that
seemed weak come back sooner. That biases a comparison towards models like the one that scheduled. For each
dataset, say who chose the gaps:

- **Student or teacher chose** (homework, self-study, course schedule): good.
- **Experimenter set the delays** at random: best for a fair comparison.
- **An SRS algorithm chose**: still useful, but name the algorithm.

### 4.4 Practical

- **Licence** allows research use, and ideally redistribution of derived results. Say the exact licence.
- **Access**: open download, or a short request form. Note anything that needs institutional approval.
- **Format and size** in MB or GB, and whether it is already split into train and test.
- **Anonymised**: no names, emails or free text from students.

## 5. What we already have (do not bring these back as new finds)

- **ASSISTments** (US middle-school maths): already used for an FSRS replay. List another release only if it adds
  longer gaps, response times or a delayed post-test, and say which release.
- **XES3G5M**: used to fit our mastery model; list it only if a release adds multi-week repeats.

## 6. Leads to check (check every claim on the dataset's own page)

These are starting points, not answers.

- **The open-spaced-repetition FSRS benchmark** (Anki review logs from about 10,000 users; ratings 1–4, times,
  intervals). The standard place memory models are compared. Check the licence and whether a smaller sample exists.
- **Duolingo half-life regression data** (Settles and Meeder, 2016) and the **Duolingo SLAM 2018** shared task.
- **MaiMemo** (Chinese vocabulary app) logs released with its scheduling papers.
- **Lindsey, Shroyer, Pashler and Mozer (2014)**, personalised review in a school Spanish course; check whether
  the trial data is public.
- **Cepeda, Pashler and others** spacing and retention experiments with set delays; check for open raw data on OSF.
- **CMU DataShop / LearnSphere** university courses (OLI statistics, statics, chemistry): look for students who
  revisit the same knowledge component across weeks, and for delayed tests.
- **EdNet** (Korean test prep, months of use with timings), **Junyi Academy** (maths), **Eedi**: check how often
  the same student re-attempts a skill after a gap.
- **University programming logs** (ProgSnap2, CodeWorkout, CSEDM): repeated concepts across a term.
- **Indian sources**: NPTEL, SWAYAM, or coaching-platform practice data released for research. The closest match
  if any exist; report them even if access needs a request.
- **Indexes**: Hugging Face, Kaggle, Zenodo, OSF, Harvard Dataverse, Papers with Code, pyKT and EduData lists, and
  2022–2026 papers at EDM, LAK, AIED, KDD and NeurIPS (datasets track) on spaced repetition or forgetting.

Example queries: `spaced repetition dataset review logs public`, `forgetting curve dataset students long-term
retention`, `half-life regression dataset`, `FSRS benchmark dataset`, `spacing effect experiment raw data OSF`,
`knowledge tracing dataset long time span repeated practice days`.

## 7. How to score each dataset (out of 100)

A dataset that misses any **must** field in section 3, or has no repeats after a gap of at least one day, scores 0
and goes in a short "rejected" list with the reason.

| Points | What |
|---|---|
| 30 | Gaps and repeats: spread of gaps (days to months), histories with 3+ reviews, share of wrong answers after a gap |
| 20 | Volume: reviews on separate days and number of students (section 4.1 thresholds) |
| 15 | Grade signal: response time, hints or a native rating that lets us tell Hard from Good |
| 15 | Closeness to our students (section 4.2 order) |
| 10 | Gap choice is free of scheduler bias (section 4.3) |
| 10 | Licence and access |

## 8. What to return

Up to 10 datasets, best first, then the rejected list. For each:

```
### <Dataset name> (<year>) — score NN/100

- Link: <dataset page>, paper: <link>
- Who and what: <learners, level, subject, country>
- Size: <students, items or skills, attempts, reviews on separate days if stated>, <MB/GB>
- Time span and gaps: <total span; typical and longest gap between repeats>
- Fields present: <map to section 3; list missing ones>
- How we would build Again/Hard/Good: <from correctness + time/hints, or native rating>
- Who chose the gaps: <student / teacher / experimenter / algorithm name>
- Licence and access: <exact licence; open or request>
- Why it is useful: <one or two sentences>
- Caveats: <anything that weakens the test>
- Score breakdown: gaps NN, volume NN, grade NN, closeness NN, bias NN, licence NN
```

Finish with three lines: the single best dataset for **predicting forgetting in students like ours**, the best for
**a fair comparison between memory models**, and any gap in what exists that we should know about.

## 9. Hard rules

- Search and read only. No downloads over a few MB, no sign-ups, no forms filled in.
- Never paste anything from this repo, or any name, email or institute, into a website or search box.
- Report facts as the dataset page states them, with a link; say "not stated" rather than guess.

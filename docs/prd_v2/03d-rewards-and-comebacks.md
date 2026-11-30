---
part: 03d
title: Rewards, streaks and comebacks
owner: product-lead
read_when: "You build or tune the daily deck, packs, points, the shop, chalk tiers, stamps, streaks or comebacks"
depends_on: "03-experience.md; 03c-day-to-day-and-loops.md; research/05_gamification_copy.md; research/05d_engagement_build_spec.md"
---

# 3d. Rewards, streaks and comebacks

Moved out of `03` §3.7 and §3.9 on 2026-11-21, so each part stays loadable. IDs are unchanged.

## 1. Daily deck and packs

The brief: swipeable revision cards, daily hard problems (Kota-style "chocolate" problems), occasional insider tips and challenges, and packs that open after a wait. Full design: `research/05_gamification_copy.md` §3.

**The Daily Deck.** 3 to 5 cards a day, about 5 minutes, built by code and seeded by student and date, so the same state gives the same deck.

| ID | Slot | Swipe right | Swipe left |
| --- | --- | --- | --- |
| DLY-01 | **Recall** (1 to 3): due reviews from the ladder, prerequisites first | Flips to **one quick question**. Only a pass holds the review and counts for the streak. A swipe alone never moves proof (PRN-01) | Review rung drops; a short lesson offered for later. Nothing lost |
| DLY-02 | **Chocolate problem** (1, optional): one harder problem on a topic the student has already proven, with a copyable, spoiler-free result line | Opens it. Strong evidence if right | Skipped; no penalty |
| DLY-03 | **Outside check-in** (0 to 1): an outside step whose date has passed | "Did it", then one return check | The step moves; Plux asks if the week needs re-balancing |
| DLY-04 | **Insider card** (about 2 days a week): sourced "how it actually works" knowledge for the goal. **Every one cites the knowledge base**; no invented insider facts | Saved to the card back | "Meh" tunes which kinds appear |
| DLY-05 | **Quest** (about 1 day a week): a challenge with a **true** deadline (an exam, a form closing) | Accepted; sits on the desk with its date | Declined for the week |

- **DLY-06 Calibration** [new data point]: the share of "got it" swipes that pass their question, rolling 30 days. It shows on You ("Sure and right: {right} of {total}") as an early read **after 20 judgments**, and feeds the engine (weighting the student's claims) **only after 50**, because the measure is unreliable before that (`research/05d` §8). A lever in admin.
- **DLY-08 One follow-up question per card per day.** More recalls in one sitting add little; spacing does the work (`research/05d` §8).
- **DLY-09 No card subtype twice in 3 days** (insider topics, quest kinds, cosmetics), because rewards satiate after 2 or 3 repeats (`research/05d` §8).
- **DLY-07** When a due topic has no question, the recall card becomes a two-line **teach-back** graded on the say-back checklist, so the deck grows the bank instead of failing on it.

**Packs.**

| ID | Pack | Rhythm | Charges when [untested thresholds] | Holds |
| --- | --- | --- | --- | --- |
| PACK-01 | Bronze | Every 3 days | 2 proof-days in the window | Insider cards, a chocolate problem, a cosmetic chance |
| PACK-02 | Silver | Every 7 days | 4 proof-days; rest days and exam freezes count as kept | A quest, an elite insider card, a streak freeze, a cosmetic |
| PACK-03 | Gold | Every 30 days | A milestone passed, or 12 proof-days | A **boss challenge** (mock-round sized), a guaranteed foil card, a special role play, a recap of the month |

- **PACK-04 Packs charge on proof, not on time.** The timer sets the rhythm; proof fills it. Nothing is paid for logging in (v0.2 PTS-06).
- **PACK-05 Never anything the goal needs, never sold** (v0.2 PTS-01, PTS-14). Contents are listed on long-press, gold guarantees a foil, and there are no hidden odds.
- **PACK-06 Deterministic contents**, drawn when the pack charges, seeded by student and pack, weighted to the student's open gaps. It feels like a surprise and still replays identically for judges (v0.2 M-06). Unopened packs redraw when the goal changes.
- **PACK-07** **No shelf cap; charging never pauses**, and nothing expires (`research/05d` §8: the game we borrowed the cap from removed it in 2025).
- **PACK-09 Quiet in exam weeks [new].** During campus weather (OUT-12) packs keep charging but don't announce themselves, no quests are offered, and Plux's tone drops one step (Warm to Crisp) unless the student chose a tone. Celebrations wait until the storm passes.
- **PACK-08 Admin clock.** Judges can advance a student 1, 3, 7 or 30 days in one click, the only way to see a silver or gold pack, review fading and streak freezes in one sitting.

## 2. Points, streaks and comebacks

v0.2's rules stay unless a line below changes them (PTS-01 to PTS-14). The aim, from the product lead (2026-11-21): it should feel like a game and feel rewarding, with maths that holds up. Every number here is [untested] until the economy sim passes (ECO-14).

**Four rules hold all of it.**

1. **Pay for proof, never for showing up** (PTS-06, PACK-04). Logging in, time spent and coming back earn nothing by themselves.
2. **Pacing pays more than cramming.** Spacing beats massed study even though cramming feels better (`research/05d` §8), so the maths rewards steady weeks.
3. **Leaving never pays.** A student who comes back never earns more than one who stayed.
4. **Nothing in the shop is needed by the goal** (PTS-01, PTS-14). Points buy fun, never proof.

### Earning

- **ECO-08 One formula for every pass** [changes PTS-02, PTS-10 and ECO-01]:

  ```
  points = round(10 × weight × difficulty × strength × momentum)
    weight     core 3, support 2, stretch 1                      (PTS-02)
    difficulty 2 − p, where p is the engine's predicted chance
               of a right answer, held between 0.2 and 0.95     → 1.05 to 1.8 (ECO-01)
    strength   strong 1, medium 0.5, answer shown 0             (PTS-03; a hint makes it medium, PTS-08)
    momentum   1 + 0.1 × (proof-days in the last 7, minus 1), at most 1.4
  ```

  Each item still pays once (PTS-05). Momentum replaces the streak multiplier: it counts proof-days in a rolling week, not days in a row, so one missed day costs 0.1, not the whole bonus. Rest days, exam days and campus-weather days count as kept.
- **ECO-09 Fixed rewards.** Each is paid once per event.

  | Event | Points | Was |
  | --- | --- | --- |
  | A review held in the deck (one per card per day) | 5 × weight | new |
  | Daily deck finished | 10 | `research/05` `03` §3.1 |
  | Level up: Beginner, Intermediate, Advanced | 25, 60, 120 | "a bonus" (ECO-01) |
  | Teach-back passed | 30 | 15 (PTS-04) |
  | Milestone passed | 200 | 50 (PTS-04); one check now pays 30 to 60, so 50 felt small |
  | Chocolate problem solved | 40, or 20 with a hint | 30 |
  | Quest done, proved by its check | 80 to 160 by size | 40 to 80 |
  | Mock finished | 100, plus 20 for each section that beats your own last mock | new |

- **ECO-10 Past the stop line, points halve.** When the day's time budget is spent (ECO-06), every pass still counts fully as proof, but points halve. This is the only cap. It turns the stop rule into something the student can feel. It never applies inside a timed set, a mock, a sprint (PACE-02) or exam mode (EXM-02), where long sessions are the point. It's a new penalty, so it's the product lead's call (`10` Q-STOPHALF).
- **What a week looks like** [untested, to be checked by ECO-14]:

  | Pattern | A typical week | Points a week |
  | --- | --- | --- |
  | Steady: 10 minutes, 5 days | About 3 new checks and 3 reviews a day; one or two level-ups | About 1,000 |
  | Light: 5 minutes, 2 days | About 1 check and 2 reviews a day | About 200 |
  | Crammer: one 60-minute session | About 15 checks at momentum 1.0, half of them past the stop line | About 450, and the lowest points per check |

  A core check of middling difficulty (p = 0.6) on a steady week (5 proof-days, momentum 1.4) pays 10 × 3 × 1.4 × 1 × 1.4, so 59. The same check in a cram session pays 42, or 21 past the stop line.

### Moments and tiers

- **ECO-11 Named moments.** Some passes get a stamp next to the "+{points}": **First try** (no hints, first attempt), **Clutch** (right when p was under 0.35), **Level up**, **Called it** (a claim the student made, then proved, YOU-11), **Beat your ghost** (a timed set faster than your own best, ECO-05), **Week kept** and **Comeback** (CMB-02). Stamps pay nothing extra, so they add delight without inflating points. Each one collects in a **stamp book** on You, with a count. Plux's mood matches the moment (`03b` `03` §3.1).
- **ECO-12 Chalk tiers** [new]. Every point earned also adds to a lifetime total that never goes down. Tier n needs 100 × n² points in all: 100, 400, 900 and so on up to tier 10 at 10,000. Each tier unlocks a chalk colour and a Board style, so progress shows on the screen the student learns on. The curve front-loads wins: a steady student reaches tier 1 on day 1, tier 3 in week 1, and tier 10 around day 70, close to the day-66 habit milestone (ECO-07). After tier 10, each 2,000 points adds a star. Tiers compare a student only with their own past (ECO-05).
- **Spending never lowers a tier.** The wallet goes down when you spend; the lifetime total doesn't.

### Spending

- **ECO-02 The shop** [prices new, untested]. A steady student can afford something small each week and something big each month.

  | Item | Price | Limit |
  | --- | --- | --- |
  | Hint on an optional card (ECO-03) | 15 | |
  | Second look on a quest deadline (48 more hours) | 40 | Quests only |
  | Extra bronze pack | 150 | One a week, so packs keep their meaning |
  | Streak freeze | 200 | Hold at most 2 |
  | Deeper card | 200 to 400 | |
  | Extra role-play character | 500 | |
  | Board themes and Plux's outfits and accessories | 300 to 1,200 | |

- **ECO-03 Hints, the brief's ask, reconciled with PRN-06.** Hints and "just show me" stay free on every card the goal needs; hints cost points only on optional cards (chocolate problems, quests, pack challenges). The goal never sits behind a price (`10` Q-HINT).

### Streaks

- **ECO-04 The streak counts weeks by default** [changed; was a daily streak with weekly mode as an option, R-216]. A week is kept with {week_target} proof-days, 4 by default; the student sets 2 to 7 when they pick their when-then moment (WHEN-01). It shows as a ring for the week. A daily streak stays as an opt-in for students who want it. A proof-day is one check, one review held or one daily-problem attempt. Exam days, holidays, a weekly rest day and campus-weather days count as kept (PTS-11, OUT-12). **Repair:** a broken streak comes back once a month after 2 proof-days in 3 (STK-01). The reason for weeks: 4 of 5 students in round one did no practice last week and campus weeks are uneven (P1), so a daily streak breaks for most students in their first busy week.

### Comebacks

The strongest pattern in our interviews is that learning starts and stops: 9 of 10 in round two dropped something they started, several two or three times (P11). After one slip, people tend to drop the whole effort, which relapse research calls the abstinence-violation effect (Marlatt and Gordon, 1985). So a comeback is celebrated, not hidden.

- **CMB-01 Each student has their own lapse line.** A gap is the days since the last proof-day, not counting exam days, holidays, rest days or campus-weather days. The line is:

  ```
  lapse line = (the student's long gap) + 2, held between 3 and 10 days
    long gap = the second-longest of the gaps between their last 10 proof-days
    fewer than 5 gaps yet: (7 ÷ week_target, rounded up) + 2, held between 3 and 10
  ```

  It uses the long gap, not the median, because rhythms are uneven: a weekend-only student's gaps go 1, 6, 1, 6, and a median of 1 would call every Saturday a comeback. The second-longest gap means one odd break doesn't move the line.

  | Rhythm | Gaps | Line |
  | --- | --- | --- |
  | Every day | 1 | 3 days |
  | Every other day | 2 | 4 |
  | Twice a week (say Monday and Thursday) | 3, 4 | 6 |
  | Weekends only | 1, 6 | 8 |
  | Once a week | 7 | 9 |

  Nobody lapses before 3 days (a weekend is never a lapse) or after 10 (by then most early reviews are due, whatever the rhythm) [untested]. It's recomputed each week. The +2, the 3 and the 10 are admin levers.
- **CMB-02 A comeback** is the first proof-day after a gap at or over the line, counted at most once in 7 days. It pays no points and no pack charge (rule 3). It gives the **Comeback** stamp, a count on You next to weeks kept, and a **warm start**: for the next 3 proof-days, momentum is what it was on the student's last proof-day before the gap, never higher. So coming back costs nothing, and it never pays more per check than staying would have. Comeback stamps mark 1, 3, 5, 10 and 25.
- **CMB-03 Coming back, in three steps.** (1) One warm-up question on a card the student had proven, the one they're most likely to get right, so the first 30 seconds is a win. (2) The Comeback stamp, and one optional question with chips: "What got in the way?" (exams, fest, too hard, lost interest, forgot, other). The answer changes the plan at once: "too hard" shortens the next steps, "exams" turns on campus weather. It's asked at most once a month. (3) Today, shrunk: the plan re-fits from the evidence, and due reviews spread over the next {spread_days} days instead of all arriving at once. It never shows how many days were missed, a backlog or "you're behind" (PRN-08). Plux's line: "Back. One question to warm up?"
- **CMB-04** Rapid fire after a long absence (LOOP-20) happens only past twice the lapse line, and comes after the warm-up question, never before it.

### The day's rhythm

- **WHEN-01 When-then plan.** After the first proof in onboarding, Plux asks one question: "When's your deck? Pick a moment, not a time" (after dinner, on the bus, before bed, between classes). The deck and the greeting follow that moment; after 7 days the moment is inferred from real session times; if the student misses their own moment 3 days running, Plux offers to change the moment, never the goal. Implementation intentions are among the larger effects in behaviour research, larger where self-regulation is hard (Gollwitzer and Sheeran 2006), which is exactly the "zero practice last week" pattern (`research/05d` §8).
- **ECO-06 The stop rule.** When the day's time budget is spent, Today says so and shows the day: "{proofs} proofs, +{points}. That's the day." It offers nothing more than a small "Keep going" (ECO-10 halves points past here). No other study app tells you to stop.
- **REM-02 Book the next one** [new]. The last screen of every session offers one line, "Next: {moment}, {mins} minutes?", and one tap downloads a calendar event (`.ics`, REM-01) that links back to the next question. A new booking replaces the old one. It's the reminder we're allowed to send, made at the moment the student is most willing (WHEN-01's evidence).
- **ECO-07 The habit milestone is day 66**, the median time for a habit to plateau (Lally et al. 2010; "21 days" is a myth). Days 1 to 66 are the window the product must protect.
- **ECO-05 No ranked leaderboards** (v0.2 NOT-04; coaching-stress evidence in `research/05` §4.4). Competition is against yourself: a **ghost run** races your own best on a timed set. [proposal] A shared **batch goal** that everyone on the same goal fills together each week.

### Proving the maths

- **ECO-13 Admin levers.** Every number in this section is an admin lever with its default here, stored as frozen config per release so a replay gives the same points (v0.2 M-06).
- **ECO-14 The economy sim.** Before S3, run the simulated patterns in `research/05d` (daily, irregular, lapsed, crammer) for 70 days. It passes when: a steady student earns 1,000 a week, give or take 30%; a crammer earns fewer points per check than a steady student; a lapsed student who comes back earns at their pre-lapse rate per check from their first proof-day back; nobody earns more by leaving and coming back than by staying; a steady student reaches tier 10 between day 55 and day 80; and a light student can buy one bronze pack every week or two.


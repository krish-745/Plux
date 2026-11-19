# Research track 5, part 4: build spec for the engagement layer

Companion to `05_gamification_copy.md`. That file says *what* and *why*; this one says *how*, specifically enough for a stream owner to build it in auto mode. Everything here is **[proposed]**: names, tables and numbers are a starting point for the owning stream (backend, engine, frontend), not decisions. Each piece names the PRD v2 or v0.2 IDs it implements.

Anchors read before writing: `professor/migrations/001_students.sql` and `engine/*.py` on `origin/wbs/6.1-integration`, `engine/review.py` and `experiments/retention/` on `wbs/5.1-research` (I-505), T028, D018, D019, LLM_v2 §3, §8, §11.

---

## 1. Principles the code must keep

1. **Code decides, Plux speaks.** Deck contents, pack contents, streak state, calibration and trail positions are computed by deterministic functions. The model only phrases them, through the string templates in `05b_copy_voice.md` (LLM_v2 §11). No model call chooses a card, a reward or a number.
2. **Seeded, replayable.** Every random-looking choice takes a seed derived from `(student_id, kind, index)` with a stable hash (`hashlib.sha256`, not Python's salted `hash()`). Replaying the same events gives the same deck, the same pack and the same streak (M-06).
3. **One clock.** Every function takes `now: datetime` as an argument. Nothing reads the wall clock directly. That is what makes the admin clock (ADM-04a) a one-line change: the server passes the student's simulated time.
4. **Evidence is the only input that moves proof.** Swipes, pack opens and streak events are logged, but only `student_evidence` rows move a card's proof state (PRN-01, CARD-05).
5. **Append-only logs** for everything this layer records, so the eval harness and T028's fitted-model work can replay them.

---

## 2. Data: one migration

`professor/migrations/003_engagement.sql` (idempotent, like the others). Sketch:

```sql
-- Evidence gains the new sources this layer produces.
ALTER TABLE student_evidence DROP CONSTRAINT IF EXISTS student_evidence_source_check;
ALTER TABLE student_evidence ADD CONSTRAINT student_evidence_source_check
  CHECK (source IN ('placement','placement_course','test_out','practice',
                    'deck','chocolate','quest','mock','outside_return'));

-- The student's simulated clock (admin) and engagement settings.
ALTER TABLE student_profiles
  ADD COLUMN IF NOT EXISTS clock_offset_s   bigint NOT NULL DEFAULT 0,      -- admin clock
  ADD COLUMN IF NOT EXISTS tz               text   NOT NULL DEFAULT 'Asia/Kolkata',
  ADD COLUMN IF NOT EXISTS streak_mode      text   NOT NULL DEFAULT 'daily'
        CHECK (streak_mode IN ('daily','weekly')),
  ADD COLUMN IF NOT EXISTS points           int    NOT NULL DEFAULT 0;

-- Every engagement event, append-only. One table, typed by kind.
CREATE TABLE IF NOT EXISTS student_events (
  id         bigserial PRIMARY KEY,
  student_id text NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
  kind       text NOT NULL,          -- see §2.1
  at         timestamptz NOT NULL,   -- simulated time, from the one clock
  data       jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS student_events_by_kind ON student_events (student_id, kind, at);

-- Today's deck, materialised so a reload shows the same cards.
CREATE TABLE IF NOT EXISTS student_decks (
  student_id text NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
  day        date NOT NULL,          -- in the student's tz
  seed       bigint NOT NULL,
  cards      jsonb NOT NULL,         -- [{slot, kind, skill_id, item_id, ...}]
  PRIMARY KEY (student_id, day)
);

-- Packs: charged, held, opened.
CREATE TABLE IF NOT EXISTS student_packs (
  id          bigserial PRIMARY KEY,
  student_id  text NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
  tier        text NOT NULL CHECK (tier IN ('bronze','silver','gold')),
  idx         int  NOT NULL,         -- nth pack of this tier for this student
  window_from timestamptz NOT NULL,
  charged_at  timestamptz,           -- null while charging
  opened_at   timestamptz,
  goal_id     text NOT NULL,         -- contents drawn for this goal
  contents    jsonb,                 -- drawn at charge time
  bought      boolean NOT NULL DEFAULT false,
  UNIQUE (student_id, tier, idx)
);

-- Points ledger: the balance is the sum, never edited in place.
CREATE TABLE IF NOT EXISTS student_points (
  id         bigserial PRIMARY KEY,
  student_id text NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
  delta      int  NOT NULL,
  reason     text NOT NULL,          -- 'check','chocolate','quest','deck_done','buy_pack','hint_optional',...
  ref        text,                   -- evidence id, pack id, item id
  at         timestamptz NOT NULL
);
```

`student_profiles.points` is a cached sum, rebuilt from the ledger on reset (ADM-05).

### 2.1 Event kinds

| kind | data | Written by |
| --- | --- | --- |
| `deck_built` | `{day, seed, n}` | deck builder |
| `deck_swipe` | `{card_id, slot, dir: 'right'|'left', latency_ms}` | deck route |
| `calibration` | `{card_id, said: true, passed: bool}` | after the follow-up check |
| `chocolate` | `{item_id, attempted, solved, secs, hints}` | chocolate route |
| `quest` | `{quest_id, state: 'offered'|'accepted'|'declined'|'done'|'lapsed', due}` | quest routes |
| `pack` | `{pack_id, tier, state: 'charging'|'charged'|'opened'|'redrawn'}` | pack engine |
| `streak` | `{state: 'day'|'freeze_calendar'|'rest'|'broken'|'comeback_open'|'comeback_done', count}` | streak engine |
| `trail` | `{what: 'cup_opened'|'peek'|'page_404'}` | trail view |
| `stop_suggested` | `{minutes_planned, minutes_done}` | Home |
| `hint_optional` | `{item_id, cost}` | hint route on optional cards |
| `modality` | `{offered:[..], chosen, result_evidence_id}` | modality picker |

These are the "more data points" the brief asks for. Each one is cheap to log and replayable, and none stores a guess about personality (LLM_v2 §8).

---

## 3. Engine modules

All pure functions over a `StudentState` snapshot plus `now`. Proposed files under `engine/` (owned by stream 5), with tests beside them.

### 3.1 `engine/clock.py`

```python
def student_now(profile, wall: datetime) -> datetime: ...   # wall + clock_offset_s
def student_day(profile, t: datetime) -> date: ...          # in profile.tz, day starts 04:00 [proposed]
```

The day boundary at 04:00 local time [untested] means a late-night session counts for the day the student thinks it is. Students in the interviews study late, and the prototype already has a "late, short set before bed".

### 3.2 `engine/deck.py`: build today's deck

```python
@dataclass(frozen=True)
class DeckCard:
    id: str; slot: Literal['recall','chocolate','outside','insider','quest','teachback']
    skill_id: str | None; item_id: str | None; meta: dict

def build_deck(state: StudentState, day: date, cfg: DeckCfg) -> list[DeckCard]:
```

Steps, in order:
1. **Recall.** Take leaves whose review is due by `day` from the ladder (`schedule_review`). Order: prerequisites of the next plan steps first, then lowest bucket level (I-505: `crit20` beat lowest-level-first by 0.019). Take up to `cfg.recall_max` (3).
2. **Item choice** per recall leaf: the question the student has seen least, excluding the last item asked on that leaf. If the leaf has no question, emit a `teachback` card (DLY-07). If it has exactly one and it was the last asked, still use it but mark `meta.repeat = true`. The follow-up then logs `unseen=false`, which can hold a review but never makes a first Proven (CARD-09).
3. **Outside.** One outside step whose date has passed and has no return check (OUT-03, OUT-04).
4. **Chocolate.** One item from a proven leaf, difficulty in the top band for that leaf, never seen by the student. Seeded pick.
5. **Insider / quest.** Each has a frequency (`cfg.insider_per_week = 2`, `cfg.quest_per_week = 1`) [untested]. The weekday is chosen by seed, so it varies by student but is stable.
6. **Size cap.** Total cards ≤ `cfg.max` (5). Drop in this order: insider, quest, outside, chocolate. Recall is never dropped below 1 if any is due.
7. **Empty.** If nothing is due and there's no outside step, the deck is the chocolate alone, or empty with the "nothing due" line.

Materialise into `student_decks` on first request of the day. Later requests read the row.

**Follow-up on a right swipe.** `POST /deck/{card}/swipe {dir}`. For `recall`: on `right`, return the question. The answer goes through the existing check path (`engine/check.py`), writes `student_evidence` (source `deck`, kind `review`), then writes the `calibration` event. On `left`: write the swipe event and drop the ladder rung via `schedule_review(failed=True)`. No evidence row is written, because a swipe isn't a check.

### 3.3 `engine/calibration.py`

```python
def calibration(events: list[Event], now: datetime, window_days=30) -> Calib:
    # hits / said over 'calibration' events in window; None if said < 20; flag early_read until said >= 50
```

**Uses in the loop** (stream 5 decides the exact weights):
- `claim_weight(calib)`: scales how much a CARD-07 "You said so" moves the prior in the belief model. Proposed: weight = 0.5 + 0.5 × calib, clipped [0.5, 1.0] [untested].
- `test_out_offer(calib)`: offer a test-out (CARD-12) on any claimed card when calib ≥ 0.8. Below 0.6, offer only on cards with a strong prerequisite proven.
- Shown on You when `said ≥ 20`, labelled early read. `claim_weight` and `test_out_offer` read it only when `said ≥ 50`; below that they use the class default [untested thresholds, from the reliability evidence in `05_gamification_copy.md` §3.2].

### 3.4 `engine/streak.py`

```python
def streak_state(proof_days: set[date], calendar: Calendar, rest_used: dict[week, date],
                 mode: Literal['daily','weekly'], today: date) -> Streak
```

- **Proof-day:** a day with ≥ 1 passed check or held review (PTS-09). This counts `student_evidence` rows only, never swipes or logins.
- **Freezes:** institute exam days and holidays from the calendar (PTS-11, CAL-03) are skipped, not counted.
- **Rest:** one non-proof day per ISO week is absorbed (PTS-11).
- **Broken:** a non-proof day that isn't frozen or rested. The count resets, the longest run is kept (PTS-12), and `comeback_open` starts.
- **Comeback (STK-01):** if 2 proof-days land within the 3 days after the break, and no comeback was used this calendar month, the count is restored to its pre-break value.
- **Weekly mode (STK-02):** the unit is the ISO week, and a week counts with ≥ 4 proof-days [untested].
- **Multiplier** (PTS-10) is read from the count: 3 → ×1.2, 7 → ×1.3, 14 → ×1.5.

The function is pure over proof-days and the calendar, so the admin clock just changes `today`.

### 3.5 `engine/packs.py`

```python
TIERS = {'bronze': Tier(days=3,  need_proof_days=2),
         'silver': Tier(days=7,  need_proof_days=4),
         'gold':   Tier(days=30, need_proof_days=12, or_milestone=True)}

def advance(packs, proof_days, milestones, goal_id, now) -> list[PackChange]
def draw(student_id, tier, idx, goal_id, gaps, table) -> list[PackCard]
```

- **Windows.** Each tier runs back-to-back windows from the student's first day. When a window ends with its need met, the pack is **charged** and its contents are drawn right then.
- **Shelf.** No cap. Packs stack, and windows never stop advancing (Clash Royale removed its static chest slots in 2025, see `05_gamification_copy.md` §3.3).
- **Draw.** `rng = Random(seed(student_id, tier, idx))`. Slot by slot from the tier's table (§3.5.1). Weight each candidate by the student's gap: skills on the plan's next 2 weeks get ×3, the rest of the journey ×1 [untested].
- **Redraw on goal change** (PACK-03): unopened packs with `goal_id ≠ current` are redrawn with the same seed and the new goal, and `pack.redrawn` is logged.
- **Buy** (bronze only): costs 60 points [untested] and inserts a charged bronze pack with `bought = true`.

#### 3.5.1 Contents tables

| Tier | Slot 1 | Slot 2 | Slot 3 | Slot 4 | Slot 5 |
| --- | --- | --- | --- | --- | --- |
| Bronze | insider (common) | chocolate problem | cosmetic (25%) or insider | | |
| Silver | quest | elite insider | streak freeze | cosmetic | |
| Gold | **boss challenge** | **foil** (guaranteed) | quest | role-play character unlock | month recap |

"What can be inside" (PACK-04) is generated from this table, so the list and the draw can never disagree.

### 3.6 `engine/points.py`

Implements PTS-02 to PTS-06 plus the new rows in `05_gamification_copy.md` §3.1. `award(evidence) -> int` is idempotent per item (PTS-05) through a unique `(student_id, reason, ref)` check. Spends are negative ledger rows. A spend that would take the balance below 0 is refused, with the price and the balance stated.

### 3.7 `engine/trail.py`

```python
def trail(plan: Plan, proof: dict[skill, ProofState], journeys: list[Journey]) -> Trail
```

It returns the plan's cards in plan order with state, "you are here" (the first card not Proven), milestone flags, "counts for n" marks (EXP-07) and the cup's readiness (CARD-13). Season 2, fun facts and the 404 are static content per journey in `content/trail/<journey>.yaml`, each fun fact with a `source` field (TRAIL-02).

---

## 4. Routes

Mounted under `/api/student` (LLM_v2 §3), header `X-Student-Id`.

| Method and path | Returns | Notes |
| --- | --- | --- |
| `GET /deck` | today's cards | builds and materialises on first call |
| `POST /deck/{card}/swipe` | the question, or `{ok}` | `{dir}` |
| `POST /deck/{card}/answer` | check result + Plux line | goes through `engine/check.py` |
| `GET /chocolate/share` | the result line text | copy only, no network |
| `GET /packs` | shelf, charging bars, contents lists | |
| `POST /packs/{id}/open` | cards | animation is `openPack()` on `wbs/1.3-holo-card` |
| `POST /packs/buy` | new bronze | refused when points are short, with the price and balance stated |
| `GET /streak` | count, longest, mode, multiplier, state line | |
| `PUT /prefs/streak_mode` | | |
| `GET /trail?journey=` | trail | |
| `GET /calibration` | `{said, hits, share}` | |
| `POST /admin/clock` | new simulated now, and the events the jump produced | admin only, `{student, days, behaviour}` |

---

## 5. The admin clock (ADM-04a)

`POST /admin/clock {student, days, behaviour}` moves `clock_offset_s` forward one day at a time. For each simulated day it runs the persona's behaviour script, then the engines:

| behaviour | What the script does each day [untested shapes] |
| --- | --- |
| `daily` | opens the deck, answers each check with the persona's true-ability probability, opens charged packs |
| `irregular` | as daily on 4 random days of 7 (seeded), skips exam days |
| `lapsed` | 5 days on, then nothing |
| `crammer` | nothing until 10 days before an exam, then 3 sessions a day |

Answers are drawn from the persona's hidden ability per leaf, the same simulator the eval harness uses (stream 2), so the same click on the same seed replays identically. The response lists every event the jump produced, which is what the judge sees in the admin log: "Day 3: bronze pack charged · Day 5: exam freeze · Day 7: silver pack charged · plan re-balanced (ADP-04)".

---

## 6. Tests that prove it (one per requirement)

| Test | Proves |
| --- | --- |
| `test_deck_same_day_same_cards` | DECK-01, M-06 |
| `test_deck_prereqs_first` | DECK-01 order |
| `test_swipe_right_without_pass_moves_nothing` | DECK-02, PRN-01 |
| `test_repeat_item_never_first_proven` | CARD-09 under a thin bank |
| `test_teachback_when_no_question` | DECK-06 |
| `test_calibration_needs_five` | DECK-03 |
| `test_streak_freezes_on_exam_day` | PTS-11 |
| `test_comeback_once_per_month` | STK-01 |
| `test_silver_needs_four_proof_days` | PACK-01 |
| `test_pack_replay_identical` | PACK-02 |
| `test_goal_change_redraws_unopened_only` | PACK-03 |
| `test_no_shelf_cap` | PACK-05 |
| `test_points_idempotent_per_item` | PTS-05 |
| `test_core_hint_costs_nothing` | PTS2-01, PRN-06 |
| `test_clock_seven_days_replays` | ADM-04a |
| `test_no_network_on_share` | DECK-04, PS §5 (the egress test) |

---

## 7. Build order

1. Migration + `clock.py` + `points.py` (everything else needs the clock and the ledger).
2. `streak.py` (pure, small, testable today against the evidence table).
3. `deck.py` + swipe/answer routes (needs the check path and the review scheduler).
4. `calibration.py` (falls out of 3).
5. `packs.py` + routes. The front end reuses `openPack()`.
6. Admin clock with the four behaviours.
7. `trail.py` + content files.

Steps 1 to 4 are P0 for the demo. 5 and 6 are what make packs visible, so they're P0 together or not at all. 7 is P1.

---

## 8. Every number, challenged

The brief asks us not to anchor on its numbers and to look for the best value. Here is each number in this track, what the evidence says, and what we now propose. Every proposed value is still [untested] until the admin clock sims (§5) and a hallway test run it. Evidence comes from a research pass on 2026-11-19, mostly search snippets. Confidence is marked.

| Number | First draft | What the evidence says | Proposed now | Confidence |
| --- | --- | --- | --- | --- |
| Deck length | 3 to 5 cards, ~5 min | No study gives an optimal daily minute count. Spacing is what's proven (Cepeda et al. 2006, 839 assessments in 317 experiments, [PubMed](https://pubmed.ncbi.nlm.nih.gov/16719566/)). Duolingo found higher daily goals were *less* likely to stay on a streak ([Duolingo blog](https://blog.duolingo.com/improving-the-streak)) | Keep 3 to 5, and default the daily target to the smallest tier. A student can raise it, but never above 15 minutes in the deck itself | Medium |
| Questions per card per day | 1 follow-up | One correct recall in each of three spaced sessions kept 68% at one week. Three recalls in one session kept 26% (Rawson et al. 2018, via [retrievalpractice.org](https://www.retrievalpractice.org/archive/2018/successive-relearning)) | **1 per card per day.** More in one sitting is wasted, and spacing does the work | Medium |
| First-time proof criterion | CARD-09: two strong passes on different items | Successive relearning: retention rises with the criterion, with diminishing returns. A 3-recall start helped at a week, but not after three relearning sessions ([Current Directions 2022](https://journals.sagepub.com/doi/full/10.1177/09637214221100484)) | Keep CARD-09. Spread the two passes across days, not within one session | Medium |
| Streak horizon in copy | "30 days. At this point you'd miss it." | Habits plateau at a median of about 66 days, with a range of 18 to 254 (Lally et al. 2010, [UCL](https://www.ucl.ac.uk/news/2009/aug/how-long-does-it-take-form-habit)). "21 days" is a myth | Put the "habit" milestone at **66 days** ("Day 66. That's about when a habit sets. Yours just did."). Treat days 1 to 66 as the window the product must protect | High |
| Missed-day cost | Rest day + comeback | One missed day had little long-term effect on habit; repeated misses did (Lally, via [BPS](https://bps.org.uk/research-digest/how-form-habit)) | Keep the rest day and comeback. They match the evidence: forgive one day, protect against a run of them | Medium |
| Reward variety | Fixed card types | Gamified activities satiate after about 2 or 3 repeats, and a break rekindles interest (Hammedi et al. 2023, [J. Service Research](https://researchportal.unamur.be/en/publications/gamification-myopia-satiation-effects-in-gamified-activities)) | **No card subtype twice in 3 days** (insider topics, quest kinds, cosmetic kinds). Pack tables rotate | Medium |
| Weekly streak mode | 4 of 7 days | Weekly goals lead to low early effort and a late catch-up (work-effort experiments, [IZA/Bonn](https://epflicht.ulb.uni-bonn.de/download/pdf/347764)). An intact streak raised follow-on exercise from 57.86% to 66.23% ([INSEAD](https://knowledge.insead.edu/marketing/consumer-streaks-are-motivating-key-keeping-them-alive)) | Keep weekly mode as an option, never the default. Add a midweek line if 0 of 4 by Thursday ("Thursday, 0 of 4. Tonight's deck is 4 minutes.") | Low |
| Calibration threshold | Show after 5 | Measures need roughly 100 trials for split-half reliability (Rahnev et al. 2025) | Show after 20 as "early read". It feeds the loop only after 50 | Medium |
| Pack shelf cap | 3 | Clash Royale removed its static slots in 2025 | No cap | Medium |
| Pack thresholds | 2/3, 4/7, 12/30 | No evidence either way | Keep, and tune in sims so a "daily" persona fills 100% of packs and an "irregular" one about 70% [target untested] | n/a |

### A new feature the evidence earns: the when-then plan

**Implementation intentions** ("When X happens, I will do Y") have one of the larger effects in behaviour research: d = 0.65 across 94 tests, larger when self-regulation is hard (Gollwitzer & Sheeran 2006, [meta-analysis](https://www.socmot.uni-konstanz.de/publications/implementation-intentions-and-goal-achievement-meta-analysis-effects-and-processes)). That's exactly the interview pattern of planning to practise and doing zero last week.

- **WHEN-01** [new, P1] In onboarding, after the first proof, Plux asks one question: "When will you do your daily deck? Pick a moment, not a time." The options are tied to the day, not the clock: "after dinner", "on the bus", "before bed", "between classes", "I'll type it".
- **WHEN-02** The deck's "ready" moment and the Home greeting follow that answer, inferred from session times once there are 7 days of data (the night-owl idea in `05c` §7).
- **WHEN-03** If the student misses their own moment 3 days running, Plux offers to change the moment, not the goal ("Before bed isn't working. Want to try between classes?"). No guilt (PRN-08).
- **Acceptance:** a new profile answering "after dinner" sees the deck labelled "for after dinner", and the admin log shows the when-then answer as a preference with its source.
- **Data point:** `when_then(moment, kept: bool)` per day, which joins the event list in §2.1.

---

## 9. Game reward containers: what changed and why

Moved here from `05_gamification_copy.md` §3.3 to keep that file under the size limit.

The industry has been moving *away* from timed, random containers and *toward* fixed, guaranteed rewards. That backs our design and changes one rule.

| Game | What changed | Stated reason | Confidence |
| --- | --- | --- | --- |
| Brawl Stars | Removed random Brawl Boxes (Dec 2022) for Starr Road, a fixed path of known rewards | Players should always know what they get, with "clear and exciting goals" ([Game Developer](https://www.gamedeveloper.com/business/supercell-pulls-loot-boxes-from-brawl-stars-in-favor-of-deterministic-rewards-)) | High (opened) |
| Brawl Stars, after | Revenue fell about 14% in 5 months. Random Starr Drops came back in 2023, and Mega Boxes in 2024 ([Deconstructor of Fun](https://www.deconstructoroffun.com/blog/why-removing-loot-boxes-in-brawlstars-failed)) | Analyst's view on causation | Medium |
| Clash Royale | Removed the clan chest (2018), chest keys (2025), and the 4-slot chest cycle (2025) | Feature fatigue, players completing it without caring, and too static a limit ([Supercell blog](https://supercell.com/en/games/clashroyale/blog/news/were-removing-the-clan-chest-find-out-why)) | High (opened) for 2018, medium for 2025 |
| Hearthstone | Reverted weekly-quest changes (Oct 2024) | Players finished quests through normal play without engaging, and called them a chore (Blizzard progression update, not opened) | Medium |
| Marvel Snap | Retired mystery Spotlight Caches (Apr 2025) for packs with no duplicates | Years of complaints about mystery rewards with no bad-luck protection (secondary) | Medium |
| Duolingo | Daily quests pay **bronze, silver and gold chests**. Some timed chests release hours after they're earned, so the learner returns to collect ([Deconstructor of Fun](https://www.deconstructoroffun.com/blog/2025/4/14/duolingo-how-the-15b-app-uses-gaming-principles-to-supercharge-dau-growth)) | Daily completion and variety | Medium |
| Pokémon TCG Pocket | 2 free packs a day on a timer, with hourglasses that shorten it. Forum complaints say the wait makes it hard to keep up (secondary; the base timer, 12h or 24h, is unconfirmed) | n/a | Low-medium |

What this means for Plux:
1. **Bronze, silver and gold already has a precedent in a learning app** (Duolingo's quest chests). It's a pattern students know, not a casino import.
2. **Our packs are the Brawl Stars "after" shape**: the student always knows what *kind* of thing is inside (long-press list), and the surprise is which one. That keeps the reveal without the "it's random, it's unfair" complaint. It also avoids the revenue argument entirely, because nothing is sold.
3. **Pay for the work, never the return.** Hearthstone's chore quests are the warning. Packs charge on proof-days (PTS-06), and quests are checked by evidence, so finishing one means you did something.
4. **No static caps** (above).
5. **Every wait has a reason the student can see.** The timer is the rhythm (3, 7, 30 days), and the bar shows which proof-days are still needed. A student who can't wait loses nothing they need, because packs never hold anything the goal needs (PTS-01).


---

## 10. Admin levers this track needs

For the eval-centric admin panel. Every lever is per persona and logged.

| Lever | Values | Lets us test |
| --- | --- | --- |
| Clock (ADM-04) | +1, +3, +7, +30 days | Packs, streaks, deck, freezes, review fading |
| Simulated behaviour | daily, irregular, lapsed, crammer | Retention under each pattern |
| Streak mode | daily / weekly | STK-02 |
| Calibration | 0.3 to 1.0 | How claims are weighted |
| Deck size | 3 to 7 | Completion vs evidence per day |
| Pack thresholds and prices | numbers | Economy balance |
| Voice | Warm / Crisp / Strict, English / Hinglish | Copy rendering |
| Seed | integer | Re-run determinism |

---


# Research track 5, part 3: the goal trail, modalities and subversive ideas

Companion to `05_gamification_copy.md` (split to stay under the 40 KB doc limit). Same markers and rules. Requirements for everything here (TRAIL, MOD, QOL) sit in the main file's Requirements table, and sources at its end.

## 5. The goal trail [new]

**What it is.** A top-to-bottom view of one journey. It's the same cards and order as Plan, drawn as a path. It isn't a new store: positions come from the plan, and states come from proof.

| Part | Behaviour | Data |
| --- | --- | --- |
| **The path** | Branches as stretches, cards as stops, milestone cards (CARD-14) as big stops. "You are here" sits at the first card that isn't proven. Proven stops are solid, review-due ones fade (CARD-10) | Plan + proof states |
| **Bridges** | A card shared with another open journey shows a small "counts for 2" mark (EXP-07) | Journeys |
| **The cup** | The goal itself ("SDE-ready"). It fills with the readiness ring. Clicking it opens **career fun facts**: 3 to 5 short cards, each citing a source in the knowledge base or labelled "fun fact, unsourced" | Readiness, KB |
| **The peek** | Scroll past the cup and the page resists, like a rubber band. Push past a threshold and a faded **season 2** appears: what comes after the goal. It's labelled "A peek, not a plan" | Fixed content per journey |
| **The 404** | Keep pushing and the very bottom is a 404 | Static |
| **Paused trails** | Changing goal stashes the trail with its cup half-full. It's never deleted (EXP-04) | Journeys |

**Season 2 per journey** (draft content, product lead to edit):
- **Software engineer:** first on-call shift, then your first design doc, then mentoring an intern, then "senior" in your title.
- **AI engineer:** ship a model real people use, write your first eval suite, then read a paper and actually reproduce it.
- **Product / founder:** ten paying users, then seed round, then Series A, then "the hiring is the product now".
- **Designer:** your first shipped flow, then owning a design system, then design lead.

**Why the peek matters.** One student stopped practising once they had an internship. Research on post-goal drops is thin. A conference talk on about 9 million race times found a "slacking after success" dip that doesn't last ([Owsley et al.](https://dlab.sauder.ubc.ca/sjdm/presentations/2023-Talk-Owsley-Nicholas_Calbraith-Motivation-Loss-Dynamic.pdf)), and people who see success as a destination disengage more than those who reflect on the path ([Stanford GSB](https://www.gsb.stanford.edu/index.php/node/486266)). So when the cup fills, the trail offers **maintenance mode** (reviews keep proven cards alive) and a look back at the path ("41 cards, 6 weeks, 3 mock rounds").

**Goal gradient.** People speed up as they near a reward, and a head start speeds them up too (Kivetz, Urminsky & Zheng 2006, [PDF](https://business.columbia.edu/sites/default/files-efs/pubfiles/1200/goalgradient.pdf); Nunes & Drèze 2006). So a new trail starts with whatever onboarding already proved (the "teach a junior" topic, any test-outs) filled in. It doesn't start at zero.

**How it's built.** Overscroll reveals don't work for mouse-wheel users in some browsers ([Overscroll.js README](https://github.com/tholman/overscroll)). Build the resistance on a sentinel element below the cup and count the pushes. Don't rely on native bounce. Keyboard users reach the same place with End, then a "What's after this?" link. Reduced motion shows the peek with no rubber band.

---

## 6. Modalities per journey

**Rule.** Offer the practice format the real gate uses. Gate formats are from the modality research report; vendor and coaching sources are marked as such there.

| Journey | Real gate | Modalities offered (P0 → P2) | Evidence it produces |
| --- | --- | --- | --- |
| Software engineer | Online assessment (2 to 3 DSA problems, around 90 min), live coding while thinking aloud, behavioural | Timed sets (P0, exists in CARD-14) → text mock round (P0) → voice mock interview (P1, behind `VOICE_ENABLED`) → build + viva (P1) | Timed-set score, rubric scores |
| AI engineer | Coding, ML fundamentals, ML system design, project deep-dive | Timed sets → teach-back on model concepts → build + viva on a trained model → voice mock | Same, plus say-back rubric |
| Product / founder | Product-sense case, metrics round; for founders, investors and customers | Case round (text, P0) → **role-play with a simulated investor or customer** (P1, voice) → pitch scored on rubric (exists: "Pitching") | Rubric scores |
| Designer | Portfolio review, design challenge, critique | Timed design challenge → critique round (exists) → teach-back on design laws | Rubric scores |
| Quant (not a journey yet) | Timed OA on probability and mental maths, puzzle rounds | Timed puzzle sets, think-aloud | Later |
| Higher studies / CAT / UPSC (Later, D012) | GRE or SOP plus research interview; CAT plus GD/PI; prelims MCQ, mains answers, personality test | Timed sectional mocks, daily answer-writing card, DAF-style mock board (voice role-play) | Later |

**What we don't personalise.** Matching instruction to a stated learning style has almost no support (Pashler et al. 2008, summary from the [APA](https://www.apa.org/pubs/highlights/spotlight/issue-22)). What we do personalise:
- **Resource format per skill.** Two students said they read books for maths and watch lectures for theory. We record a preference per subject area, not per person.
- **Which modalities appear on the trail.** A founder's trail has role-play stops and an SDE trail doesn't.
- **Voice on or off, and language.** Hinglish conversation, English teaching, per the brief.

**Evidence for the formats.** Practice testing has a large effect (meta-analysis of 272 effect sizes, g ≈ 0.61 to 0.70, Adesope et al. 2017, secondary). Teaching others helps less but still helps (g ≈ 0.27 after study, Kobayashi 2024, secondary, contested). No outcome study exists for AI voice mock interviews. The one small study we found measured self-reported anxiety only ([arXiv 2506.16542](https://arxiv.org/pdf/2506.16542)). So a voice mock earns evidence only through its rubric, and delivery practice is its main job.

**AI mock interviews.** The pattern across products is the same. Voice tools (Speak, Duolingo's video call) give free-form delivery practice with light feedback. Paid human and peer tools (interviewing.io, Exponent) give the rubric scoring that gatekeepers use. We should do both: rubric-scored rounds as evidence, and voice for nerves.

---

## 7. Subversive ideas and quality of life

Ranked by value for cost. The top six are worth doing.

| # | Idea | Why it works | Cost |
| --- | --- | --- | --- |
| 1 | **"What could you teach a junior right now?"** as an onboarding question, then test-out that topic first | All 7 students asked could name one. It gives a proven card in the first minutes (M-02, under 10 minutes to first proof) and starts the trail with a head start (§5) | Low. CARD-12 test-out exists |
| 2 | **"Prove me wrong" button** on any card Plux rates low | Turns the system's doubt into a dare. It's the same test-out with better framing, and students like proving a machine wrong | Low |
| 3 | **The stop suggestion** (§3.4) | No other study app tells you to stop. It's kind, and pacing beats bingeing in Duolingo's own data | Low |
| 4 | **Calibration stat** (§3.2) | A number about *you* that's honest and improvable | Low, once the deck exists |
| 5 | **AI-proof map** on each journey: a card on the trail that sorts the journey's skills into "AI makes you faster" and "AI can't do this for you", with sources | 74% of Indian graduates in a 2025 CFA survey think AI will make jobs harder to find, while 93% feel confident in their skills ([Free Press Journal](https://www.freepressjournal.in/education/74-indian-graduates-fear-ai-will-make-jobs-harder-to-secure-turn-to-skills-and-certifications-cfa-graduate-outlook-survey), secondary). Fear and confidence sit side by side, so give agency. The SDE journey's Code review card becomes "reviewing AI's code" | Medium, content per journey |
| 6 | **Ghost run**: race your own best on a timed set ("Your best: 7 of 10 in 18 min") | Competition without a leaderboard (§3.5) | Low |
| 7 | **Semester in proof**: a Wrapped-style recap at semester end, downloaded as an image, with no network | A temporal landmark. The fresh-start effect: goal commitments rise after landmarks like a new term (Dai, Milkman & Riis 2014, [PDF](https://faculty.wharton.upenn.edu/wp-content/uploads/2014/06/Dai_Fresh_Start_2014_Mgmt_Sci.pdf)). Offer a fresh plan there | Medium |
| 8 | **Letter to future you**: one line typed at goal start, shown when the cup fills | A cheap emotional payoff at the end of the trail | Low |
| 9 | **"I'm stuck"** button: one entry point to the struggle protocol's hint ladder (STR-01, STR-03), plus a new "take 15 minutes" timer | Two students take breaks when stuck, and five ask AI. Give them both | Low |
| 10 | **Night-owl deck**: the deck appears when the student actually studies (from session times), not at 8 a.m. | The prototype already has a "late, short set before bed" | Low |
| 11 | **Interest radar**: "You keep opening Product cards on Sundays. Want a trial hand?" | Picks up interest and evidence pulling apart (EXP-09) as a nudge, not a report | Medium |
| 12 | **Plux's wardrobe**: cosmetics bought with points | A points sink with zero effect on proof | Medium (art) |
| 13 | **Student-written questions**: after proving a card, write one question for it. It goes to review before it enters the bank | The generation effect. It also grows the thin bank (D019). Needs the authenticity checks from the question-quality track | Medium, risky |

**Quality of life** (small, all P1): keyboard arrows on the deck; resume a lesson where you left it (LLM_v2 §4); a 5, 10 or 30 minute picker [prototype]; undo on any plan change; quiet hours; export my data; per-message language toggle.

---


---

## 8. What we don't copy from Duolingo and games, and why

- **Leaderboards and leagues.** Duolingo's leagues raised learning time by 17% ([Lenny's Newsletter, Mazal](https://lennysnewsletter.com/p/how-duolingo-reignited-user-growth)). But a semester-long course with a leaderboard and badges cut intrinsic motivation and exam scores against the same course without them (Hanus & Fox 2015, n = 71). Kota stress reporting names public ranking and fear of humiliation after results as triggers ([Tribune](https://www.tribuneindia.com/news/nation/kota-suicides-fear-of-aftermath-not-failure-pushes-students-to-end-lives-say-experts-462864)). Our one race is against your own past self (§7, idea 6).
- **Hearts, or energy that stops learning.** A limit on mistakes would put help and practice behind a price, which PRN-06 rules out. Mistakes cost nothing here but evidence strength.
- **Guilt notifications.** Duolingo leaned into them. We can't send push notifications anyway, since the product runs offline in Docker. And PRN-08 rules guilt out. Our return hooks are things waiting on the desk: a charged pack, a fresh deck, a proposed change.
- **Rewards for effort alone.** Expected tangible rewards undermined free-choice motivation in every form tested. Rewards for just taking part did the most harm, and rewards tied to performance the least (Deci, Koestner & Ryan 1999: d = −0.40 engagement-contingent vs −0.28 performance-contingent, [PubMed](https://pubmed.ncbi.nlm.nih.gov/10589297/)). So points-for-proof is the least harmful form, not a harmless one. That's why points stay a side layer and the readiness ring stays the scoreboard (PTS-13).

**On effect sizes.** A meta-analysis of gamification in education found g = 0.49 on cognitive outcomes, 0.36 on motivational and 0.25 on behavioural, with behavioural effects the least stable (Sailer & Homner 2020, from a secondary summary; check the full text before quoting). Gamification helps, modestly. The win is in pointing it at proof.

---


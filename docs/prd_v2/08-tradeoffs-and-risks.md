---
part: 08
title: Trade-offs and risks
owner: product-lead, tech-lead
read_when: "You weigh a trade-off, propose a cut, or run a pre-mortem"
---

# 8. Trade-offs and risks

The PS asks us to weigh "learning effectiveness, time, academic load, and content complexity" (§3). Each trade-off below names what we chose, what it costs, and what would change our mind. **No feature the product lead asked for is cut here.** Where we propose a smaller shape, it is listed in §8.3 with its cost and saving, for the product lead to decide.

## 8.1 Product trade-offs

| # | Trade-off | We chose | It costs | We'd change if |
| --- | --- | --- | --- | --- |
| T1 | Honest proof versus visible progress | "Not checkable yet" where the bank is thin; confidence-aware proof rule (Proof-3) | The demo shows fewer Proven cards than a looser rule would | An eval reports false Proven above 1%. Revert to `d017` |
| T2 | Breadth of goals versus depth | Depth per goal as `02` §2.3 now states (raised 2026-11-29), each declared only once its evidence passes | Higher studies and UPSC feel thinner than Software | Interviews or judges show they matter more, and the graph work fits in time |
| T3 | Extra electives for skills versus CGPA and load | One weekly hour budget across trunk and journeys, with a CGPA floor the student sets and a CPI runway (v0.2 CAL-07, R-142) | Some students get fewer goal hours in heavy semesters | The student lowers their floor or raises their hours |
| T4 | Gamification versus seriousness | Points only from proof; packs never sold, never hold what the goal needs; no leaderboards; playful but never guilty | Less raw pull than chance rewards or ranked leagues | Real use shows engagement too low; then test near-me comparisons |
| T5 | Help is free versus our internal brief's points-for-hints (not an Adobe rule) | Free on every goal card; points on optional cards only (Q-HINT) | A smaller points sink | The product lead prefers otherwise; PRN-06 would need rewriting |
| T6 | Character versus restraint | Plux is expressive in Just talk and quiet on the Board; one line of banter, then back to the plan | Less "fun chat" during lessons | Students say she feels cold in lessons |
| T7 | Voice everywhere versus reliability | A cascade with a reflex lane; text always works; voice is in scope, with the models and image contents pending (Voice-1, supersedes E14) | No true speech-to-speech | A CPU speech-to-speech model fits the image and our checks |
| T8 | Live generation versus speed and correctness | Generate, validate, cache, pre-generate the next two; stock fallback | First open of an uncached card waits about 3 s [estimate; measure on the judged hardware] | Cache hit rate is low in tests |
| T9 | Proactive to-dos versus noise | At most 3 open, grounded, eligibility-filtered, declinable | Some useful suggestions wait | Accept and return rates are high |
| T10 | A woman persona versus the stereotype trap | Competence first; firm refusals; no companion behaviour; tested with students | Risk of more abusive messages (ConvAbuse 2021) and mixed effects on some male students | Student tests show a real cost; then adjust the avatar and voice, not the competence |
| T11 | Interview-anchored profiles versus privacy | Perturbed profiles; counts and paraphrase only | Profiles are less vivid | Never: names never enter the repo |
| T12 | Model quality versus cost and latency | Terra by default (E10); planning effort floor; open-answer marking by code (E8); per-call defaults from the 12-cell benchmark | Some Plux turns are less eloquent | A judge's cell changes; the picker and probe handle it |

## 8.2 Risks: "It's demo day and it failed. Why?"

| # | Risk | Likelihood | Cheapest protection | Owner |
| --- | --- | --- | --- | --- |
| K1 | A fresh clone doesn't start | Was true on 16 Nov (I-503) | R-001's clean-clone CI job from slice S1 | 7 |
| K2 | A judge builds a student we don't serve and sees an empty plan | High without SCO-04 | Declared scope in the README; partial plans by design; JDG-03 rehearsed | 1, 6 |
| K3 | Most cards can never show Proven | High (D019) | Coverage work on the deep goals first (R-027); honest "not checkable yet"; item families | 4, 3 |
| K4 | A wrong answer key, or a question missing its figure, in front of a judge | About 1% wrong keys; about 9% not usable as is, 15% of past-paper items (`research/02` §5.4) | Only machine-checked items prove; `needs_figure` items never served (R-039); quarantine on two reports; quality reported per release (R-047) | 4, 2 |
| K5 | A generated lesson is wrong or slow on stage | Medium | Validate or fall back; pre-generate demo cards; stock scenes for every demo card | 6, 1 |
| K6 | Voice fails, or breaks the image budget | Medium | Measure speech model size and token cost (Voice-1). Text always works | 6, 7 |
| K7 | An outbound call slips in (fonts, telemetry, a model download) | Medium | Egress test in CI, with voice on; `HF_HUB_OFFLINE`, `LITELLM_LOCAL_MODEL_COST_MAP` | 7 |
| K8 | LiteLLM supply-chain compromise | Happened twice in 2026 | Exact pin by hash (R-004) | 7 |
| K9 | GPT-5.6 drops `reasoning_effort` with tools, so the effort picker does nothing on tool turns | Unknown | Probe at start-up; hide efforts that don't apply; report it | 6 |
| K10 | Plux is harassed in front of a judge, or says something flirtatious | Low but costly | Guard with fixed replies; abuse eval 20 of 20 | 6, 2 |
| K11 | The game layer reads as unserious | Medium | Lead the demo with the diagnostic and the plan; points only from proof | 1 |
| K12 | Too much scope before 6 Dec | High | Slices with P0 gates, ranked by priority; nothing is cut (product lead, 2026-12-02) | Both leads |
| K13 | Anonymity slips (a name, an institute domain, a faculty name) | Medium | `scripts/anonymity-check.sh` on every shipped file; images checked by eye | All |
| K14 | No timed transcripts, so no timestamp citations | Already true | Whole-video citations; timestamps only if data arrives (Q-DATA) | 4 |

## 8.3 Cuts we'd propose if time runs short (product lead decides)

**Superseded 2026-12-02: the product lead cuts nothing.** Work is ranked by priority only (`10b`). The list below is kept as history.

Listed in the order we'd take them. Nothing is cut until the product lead says so.

| Order | Smaller shape | Saves | Costs |
| --- | --- | --- | --- |
| 1 | UPSC stays as the README's "plan only" note, with no product surface | About 2 days of graph and copy work | Appendix A persona 3 gets words, not a screen |
| 2 | Voice only in the demo video; the judged build is text | The image-size risk and about 3 days | VOX rows; the "voice-native" story is told, not tried |
| 3 | Role plays limited to one character (the investor) | About 1.5 days | Founder and higher-studies modalities thinner |
| 4 | Packs without gold's boss challenge | About 1 day | Less monthly pull |
| 5 | The trail's peek and 404 as static art | About 1 day | Less delight |
| 6 | Proactive to-dos from the graph and calendar only, without people and opportunities seed data | About 2 days of data work | No professor matching; fewer "apply" and "join" to-dos |
| 7 | Generated lessons only for the Software and AI deep goals | About 2 days | Founder and Designer use stock and explain primitives |

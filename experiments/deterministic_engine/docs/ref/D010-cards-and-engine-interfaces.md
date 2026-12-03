---
id: D010
type: decision
date: 2026-11-11
owner: tech-2
status: proposed (needs the product lead's and the tech lead's yes; T007)
evidence: engine/, engine/tests/test_contracts.py, engine/data/cards.sample.json; docs/product.md 3, 6, 8.1, 8.6, Appendix A; D004; D009 section 4; kg/SCHEMA.md on wbs/4.1-skill-graph
---

# D010: How leaf skills roll up to cards, and the engine's first three interfaces

**Problem.** Stream 4's graph has 1,586 CSE leaf skills under course topics. `docs/product.md` has 37 cards in four journeys, and many of them (most of Founder and Designer) have no course behind them at all. D009 fixes the engine's function names but not how the two levels meet or what the functions take and return.

**Check.** `.venv/bin/python -m pytest -q engine/tests` runs 15 contract tests, on Riya and Kabir.

## 1. The mapping

| Question | Proposal |
| --- | --- |
| What does a card hold? | A list of graph **topic or leaf ids** (`topics`). They expand to leaves through `part_of`, the same way a topic expands in kg `requires`. Arrays maps to 3 topics and 16 leaves, and Recursion to 2 topics and 5 leaves. |
| A card with no course behind it (Customer interviews, Pitching, Mock rounds) | `topics: []`. It gets one synthetic leaf, `card:<id>`. Evidence is then always on a leaf, and the engine has a single code path. |
| A card in two journeys | One card id with one `journeys` row per journey. Each row has its own branch, weight and order: Search trees is core in Software engineer and support in AI engineer. Evidence counts for every journey the card is in. |
| Card prerequisites | **Derived, never written by hand.** Card A needs card B when a leaf in A `requires` a leaf in B that A doesn't contain. On the sample, Recursion needs Arrays and Search trees needs Arrays and Recursion, which is Riya's story with no extra data. |
| Where evidence lives | Per leaf (D009's default). A question tagged to three leaves writes one Evidence row per leaf, at the kg `tests` weight. |
| Where the bar sits | On the card. The default bar is 8.1's two strong passes on different items, one of them an unseen variant done alone. A card can name its own kind: `timed_set`, `rubric` or `milestone`. Those are graded elsewhere and arrive as strong evidence on the card's leaf. |

**Roll-up rule** (`engine/cards.py: card_state`). The proof states and readiness values are 8.1's, unchanged.

- No evidence → Not started. Claims only → You said so (never Proven).
- Bar met **and no leaf whose latest assessed result is a fail** → Proven (Review due once its date passes).
- Otherwise → Practising. A grade with nothing else lands here, with a test-out offered.
- Struggling: 2 of the last 3 assessed attempts on the card failed. This is a placeholder for EXP A6.

**The one rule I've added beyond the PRD: a failing leaf blocks Proven.** The obvious answer is to apply 8.1's bar as written. Two strong passes then prove a 16-leaf card even when the student just failed a third leaf on it. My sharper option is that the latest fail on any leaf holds the card at Practising until that leaf is passed again. The cost is that a card can take one more check to prove. It matters because the bar covers two items, not all 16 leaves, and the failing leaf is the one gap we actually know about. **Product lead: yes or no?**

## 2. The interfaces

All three are pure. The caller (the Professor turn or a worker) reads the store and passes the data in. The same input always gives the same output, and a test checks this.

```python
check(plan: PlanContent, req: PlanRequest, facts: Facts) -> list[Violation]
next_step(student: StudentSnapshot, minutes: int, cards: CardMap) -> Step
diagnose(card: CardDef, answers: Sequence[Answer], bank: Mapping[str, Item],
         mode: "test_out" | "placement" | "gaps" = "gaps", prior: Mapping[str, float] | None = None) -> Diagnosis
```

- **`check`** is the independent validator from planner phase 6. Its session is now split off: `validate(facts, req, plan)` is pure, and `validate_plan(session, ...)` loads the facts and calls it. An empty list means the plan is valid. The list is sorted.
- **`next_step`** follows D009's fixed order: a review that's due, then a struggling card on the path to the lead journey's next core card, then that core card. A core card is never offered before a prerequisite card that hasn't been started. The `Step` carries `kind` (review, unblock, learn, test_out, practise, outside, none), `support` (guided or free, per 8.3), the minutes, the leaves to target and a **reason code plus facts**. The Professor writes the sentence from those, and the claim check verifies it. Under 5 minutes, the step is `none`. With no lead journey (Meher), it falls back to the first journey listed; that's open below.
- **`diagnose`** does one step of an adaptive check. The caller loops: ask `next_item`, record the answer, call again. Elo per leaf is the default (EXP A3). The limits come from 8.1 and 8.6: test-out is 3 items of rising difficulty and stops at the first miss, placement asks 3 at most, and "find my gaps" stops by 12. `proven=True` means the caller records strong evidence. The engine never writes.

`Evidence`, `CardState`, `Step`, `Item`, `Answer` and `Diagnosis` are in `engine/types.py`. T010 can swap a strategy (A1, A3, A6) without changing any signature.

## 3. Who owns what (needs the tech lead)

| Piece | Proposed owner | Why |
| --- | --- | --- |
| The card list, names, bars and journey rows | Stream 1 (product lead) | These are product decisions (Appendix A) |
| `topics` on each card | Stream 4 (tech-1) | It's a reading of their graph. My sample picks are guesses for them to review |
| `engine/` (roll-up, next_step, diagnose, check) | Stream 5 (tech-2) | D009 |
| Where the real map lives | `kg/cards.json`, built and validated by `kg/build.py` (unknown topic id → fail) | It sits beside the graph it points into. `engine/data/cards.sample.json` is the stand-in until then |

## Open

1. **The failing-leaf rule** (section 1): product lead.
2. **No lead journey** (Meher): `next_step` takes the first journey listed. Should it rotate the journeys, or take the one with the most shared cards (5.4, "shared cards first")? Product lead.
3. **The two-failed-reviews rule** (8.1) needs review history on Evidence (`kind="review"` exists, but nothing counts it yet). That belongs to A1/A2, not here.
4. **Engine tests aren't in `make test` yet.** `pyproject.toml` testpaths belongs to stream 7; a note goes to its owner.
5. The sample covers Software engineer and Founder only. AI engineer needs maths topics that are in the AIDS graph, not the CSE one.

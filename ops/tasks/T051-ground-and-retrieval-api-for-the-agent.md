---
id: T051
type: task
owner: tech-1
status: open
stream: 4
feeds: [6, 5, 2]
assigned_by: tech-pm
links: [04d, 04h, T030, R-260, R-262, R-235, R-351]
updated: 2026-12-01
---
# T051: Retrieval for the agent: ground(), rank lists, word-only fallback

One-day plan: `ops/handoffs/2026-12-01-tech-pm-one-day-plan.md`; your tracks: `ops/handoffs/2026-12-01-tech-pm-to-tech-1-one-day.md`.

**Why:** T030 built retrieval for the prototype. The agent needs `ground()` (`04d` §2) with word and vector rank lists, a fallback when the embedding model is off, and logged fallbacks. tech-3 waits on it.

**Do:** `ground()` with a 1.2 s budget; `find_nodes(..., lists=True)` (04h §6 ask 1); word-only fallback (R-262); `retrieval_events` (04h §5, hash only, never the query); endpoints listed in `docs/architecture/v2-contracts-2026-12-01.md`; re-measure recall at 768 dimensions.

**Done when:**
- With the embedding model off, `ground()` still returns inside 1.2 s (test).
- Recall is measured at 768 dimensions on the 50-row gold set and posted as a trail finding; the 92.9 and 88.1 bars (measured at 256) are not used.
- The signature and endpoints are in the contract file and tech-3 can call them.


## Economics retrieval checkpoint

- The prototype starts with the Economics graph and gives Economics profiles Economics and common material. A fresh PostgreSQL regression retrieves cited Economics notes and past papers. The same check passes on a database first seeded by the older app.
- This covers retrieval. Economics onboarding and planning still need programme and offering integration. [Baseline report](../../docs/data-completeness-report.md)
## Note from tech-pm, 2026-12-01

Base is ready: `wbs/2.5-prototype-1-1` at d58d21c6 has the 132-student cohort, `experiments/prototype_2/` and tech-1's seed merge. Contract file: `docs/architecture/v2-contracts-2026-12-01.md` on that branch. Your routes are section 3.2 (`POST /api/ground`, `GET /api/ground/events`), for the eval lab only; the agent calls `ground()` in-process. Confirm or edit them before W1 (18:30).

## Note from tech-1, 2026-12-01

Built on `wbs/4.1-ground` (merged into `wbs/4.1-knowledge-graphs`, release v31). tech-3 calls it in-process:

```python
from kb import ground            # kb/src/kb/ground.py
r = ground.ground(graphs, text, frontier=None, k=5, turn_id=None)
# r: Grounding(nodes, skills, passages, fallback, ms); fallback is None, "no_node", "low_rank" or "no_vector"
# find_nodes(graph, text, limit, lists=True) in kb/src/kb/retrieve.py returns {hits, words, vec}
```

- **Budget (R-260, R-262):** `ground()` waits 0.6 s for the query vector on its own deadline, then goes word-only. A test with an embedder that hangs 5 s returns in under 1.2 s (`kb/tests/test_ground.py`). **Deviation, a lead can overturn:** R-262 says 1 s. Word search takes up to about 0.5 s on the full seed (04d §8 says 60 ms p95), so a 1 s wait does not fit 1.2 s. A real embed that arrives between 0.6 and 1 s now gives a word-only turn.
- **Events:** every fallback is stored in `retrieval_events` (migration 018): query sha256, graphs, reason, ms, `turn_id`; never the text (tested). The insert runs in a savepoint, so a failure cannot abort your transaction. The table has no student column, so `GET /api/ground/events?student_id=` accepts the parameter but cannot filter by it yet.
- **Routes (contract §3.2):** `prototype/api/ground/` (`POST /api/ground`, `GET /api/ground/events`), on `wbs/4.1-base-reconcile` for W1. The `fallback` field there is `"none"` or `"words_only"`; kb's own reason is in `reason`.
- **Recall at 768 dimensions (no new run):** `kb/src/kb/eval/README.md`, 768 re-run of 2026-12-01, RRF k 30: skill recall@5 90.5, note/resource recall@5 85.7, skill MRR 0.818. Scored 42 queries (4 supplied plus 38 unreviewed drafts; 16 supplied had no covered skill), so it is not the 50-row set, and one query is 2.4 points. The 92.9 and 88.1 bars (256 dimensions) are not used.
- **Open:** the trail finding is not posted, because my login has no access to project `et/funda`.

## PRD v2 delivery check

**Graph-first retrieval and no-vector fallback**

**Rows:** R-135 R-235 R-260 R-261 R-262 R-277 R-351. **Owner:** tech-1; tech-pm owns independent gold review; tech lead resolves embedding selection and approves any live bake-off.
- Goal/boundary: fetch the right skill, relationship and source. Reuse T030/I-405, current in-base retrieval and reconciled graph—not a second retrieval service. Code filters scope/effective dates, fuses rank, logs hash not prompt; model words citations.
- Paths/base: `kb/src/kb/retrieval.py`, `kg/*`, `prototype/api/ground/*`, T054 contract and T034 checked seed; T012 owns gold. Timestamp portion blocked on Q-DATA permission and timecoded licensed content; not a blocker for ordinary sources.
- Check B→S: replay I-405 plus graph gold; report 768-vs-256 skill/note recall@5 and MRR, size and word-only bars. Old 92.9/88.1 cannot be counted as 768 measurements; confirm any changed gate with tech lead. Pinned no-node, low-rank, ambiguous ID, stale/cross-programme rule, no vectors and forced embedding timeout; fallback within 1.2s, 10/10 off-graph reasons, no raw query text/guessed fact. Frontier rerank improves target set without loss on frontier-free. Stretch: 30-min PPR comparison at equal budget and same sets, keep simpler fuse unless measured benefit without regression; timestamp gold 90% of shown stamps correct on 50 claims, otherwise whole-video local link.
- Handoff: Data/Engineering. `ground()` signature, source/claim/empty/error/fallback examples, benchmark and exact dimension/seed; unblock T050. Fallback run word-only and prepare masked gold, mark stamps and paid tests blocked.

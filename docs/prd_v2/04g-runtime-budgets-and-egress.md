---
part: 04g
title: Runtime, call types, budgets and the egress rule
owner: tech-3 (stream 7, runtime), tech-lead (call types)
read_when: "You add a model call, set a timeout or a budget, add a service or a dependency, or check what happens when something is down"
depends_on: "04-system.md §4.6 and §4.7 (LLM ids); llm_v2/ §1, §3, §12, §15; 04c; 04d; 06 §6.4; docs/PS.md §5 and §6"
status: "Written 2026-11-21 under the product lead's delegation. Latency and cost numbers are [untested] until the trace measures them"
---

# 4g. Runtime, call types, budgets and the egress rule

## 1. Every model call, in one table

A call has a declared type, a prompt version, a schema, a timeout, a priority and a fallback (engineering skill). Chat calls default to Terra (E10, F1). The tune plan sets per-call effort and token caps, with overrides through `LLM_MODEL_BY_CALL` (LLM-03). The table includes earlier draft targets for tuning. Model names come from config.

| Call type | Where | Default | In / out cap (tokens) | Timeout | Output | Fallback |
| --- | --- | --- | --- | --- | --- | --- |
| `turn` | main and talk lanes (`04c`) | Terra (E10) | 50,000 (E4) / 220, 380 or 600 by the length preference | First chunk 8 s, turn 12 s | Streamed text and tools | The code-led reply (`chat.py`) |
| `side` | side lane | Terra (F1) | 5,000 / 220 | 8 s / 10 s | Streamed | "I'll have that in a moment." with a retry chip (NFR-04) |
| `roleplay` | roleplay lane | Terra (F1) | 6,000 / 300 | 8 s / 12 s | Streamed, no tools | A fixed line from the brief, then End |
| `narrator` | system lane, `session_start` and `checkpoint` only | Terra (F1) | 2,500 / 80 | 4 s | One to three sentences | The event's template |
| `onboarding_parse` | onboarding, typed or spoken step | Terra (F1) | 4,000 / 200 | 4 s | JSON, the step's schema | The step's normal control |
| `summary`, `session_note` | After-reply jobs (LLM_v2 §6, §8). Summary is a checked form (`04i` §3) | `LLM_MODEL_BY_CALL` or `LLM_MODEL` | 4,000 / about 2,000 (E6, `04i` §3) | 20 s | Checked JSON form | Code-only summary |
| `arc` | Semester arc (`03f` §3.4) | Terra (F1) | 4,000 / 200 | 20 s | JSON segment | Skip |
| `scene` | Board lesson (`04b` A.5) | Terra (F1) | 6,000 / 2,500 | 20 s, first beat streamed | Strict JSON command list | One repair, then the verified stock lesson |
| `todo_card` | to-do pipeline (`04b` B.4 step 4) | Terra (F1) | 1,500 / 200 | 6 s | JSON card | The candidate is dropped |
| `grade_open` | M5 to M9, after the code recipe has set the score (`04e` §9, E8). Feedback only | Terra (F1), with configured overrides | 3,000 / 300 | 15 s, async | Feedback text | The score still shows; feedback is a code template |
| `embed_query` | Message vector for graph search and memory (`04d` §3, F3) | `EMBEDDING_MODEL`, 768 dimensions (E10) | 1 query | `EMBED_TIMEOUT_MS`, default 2,500 ms. Memory uses `MEMORY_WAIT_MS` (150 ms, 2 Dec) | Vector | Word-only search |
| `stt`, `tts` | voice cascade (LLM_v2 §12) | The local speech service | 30 s clip / one sentence | 2× clip length / 700 ms | Text / WAV | Text only |

**Offline call types** run in the build or the eval lab, never in a student's request: `qgen`, `gate_solve`, `gate_judge`, `examinee` (`04f` §4), `red_team` (Q-SOL), `judge` (`06` §6.5). They carry the same wrapper, so cost and failures are logged the same way.

**Every call is wrapped** in the door (`llm/door.py`): retries only before the first chunk and honouring `Retry-After`; a circuit breaker that opens after 5 failures in 60 s and half-opens after 30 s [untested]; responses cached by (prompt version, model, input hash) for every type except `turn`, `side` and `roleplay`; temperature 0 where the answer should be stable (`onboarding_parse`, `summary`, `scene`, `todo_card`, `grade_open`, all offline types). Structured output is validated, then repaired once or replaced by the fallback, never re-prompted until it happens to pass.

## 2. Latency budgets

| Path | Target | Source |
| --- | --- | --- |
| Any tap acknowledged | Under 400 ms | Engineering skill |
| Code-only routes (Today, Plan, a check submit) | p50 65 ms today; a submit with a re-plan 0.4 s | I-503 A29 |
| Engine update per answer | Under 5 ms | `04e` §11 [untested] |
| Plux's first sentence | p50 under 2 s, p95 under 4 s | LLM_v2 §2 |
| `ground()` | p50 350 ms, p95 900 ms | `04d` §8 [untested] |
| Board lesson first beat | Under 3 s cold, under 300 ms cached | `04b` A.7 |
| Open-answer grade on screen | Under 10 s after submit, shown as a named wait | [untested] |

## 3. Cost per student [estimates, not measurements; prices from `06` §6.4, to re-check with the provider's price and date; measure on the final hardware with n, p50/p95 and the fallback share]

The original Luna estimate assumed 20 turns, three lessons and one open answer per active day. Re-measure costs with the Terra default (E10), the 50K ceiling (E4) and feedback after the code score (E8).

| Item | Per day |
| --- | --- |
| 20 turns on Luna | about $0.04 |
| 3 lessons (cached after the first student on a card) | up to $0.013 |
| 1 open answer (code score, optional feedback) | Measure feedback cost |
| Embeddings | under $0.001 |
| **Total with current defaults** | **Measure per active student-day** |

The 300,000-token student cap was never built (F2). The door defaults to `LLM_DAILY_CAP=500` calls a day and `LLM_STUDENT_DAILY_CAP=0` (student cap disabled). If the door reaches its cap, use the code-led reply: “Out of words for today. Your plan still works. Open it?” The admin cost view (`04` §4.8) shows spend per call type per day.

## 4. The egress rule (PS §5)

**Only the LLM provider, through LiteLLM.** The full allowlist the CI egress test enforces (`test_egress_no_outbound`, LLM_v2 §1):

| Host | Why |
| --- | --- |
| localhost, the compose service names (`db`, `api`, `web`, `speech`) | Our own services |
| The `LLM_API_BASE` host | Chat and embedding calls, through LiteLLM |
| Nothing else | No fonts, CDNs, analytics, video embeds, model downloads, telemetry or Langfuse in the judged build |

- Every image sets `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `LITELLM_LOCAL_MODEL_COST_MAP=True` and an empty `LITELLM_TELEMETRY_GROUPS`; LiteLLM is pinned by hash to a safe version (LLM-06); `litellm.disable_hf_tokenizer_download = True` (all from LLM_v2 §1 step zero, re-checked by its facts test on the pin).
- `litellm.token_counter` can fetch tiktoken encodings at first use, so the encodings are baked into the image at build with `TIKTOKEN_CACHE_DIR` set, and the egress test calls `token_counter` once [untested: confirm the fetch on the pin].
- Langfuse is off without keys and the submission carries none (D015). The egress test runs with tracing off.
- The dev MCP server (LLM-05) runs only under a compose profile that is off by default.
- Speech models are baked in at build; the speech container passes with `--network none` (LLM_v2 §12).
- **Exam papers, answer scripts and anything about a real student never go to any outside service**, the provider included, unless it is the student's own typed text in a turn (CLAUDE.md never-list). Board photos are parked (R-219).
- The egress test runs one fake-model turn of **every** call type in §1, with voice on.

## 5. Services and size

| Service | Image | Size |
| --- | --- | --- |
| `db` | `pgvector/pgvector:0.8.0-pg16`, no AGE (D013) | About 0.6 GB (I-401) |
| `api` | FastAPI: the MVP 1.1 backbone with Plux's backend wired in (`09` §9.1) | In today's 2.36 GB total (I-503 A5) |
| `web` | Next.js standalone (Q-FRONT) | As above |
| `speech` | Voice is back in scope. Speech model and image contents await the Voice-1 measurement (supersedes E14) | To measure |
| `mcp` | Dev profile only | Not in the judged build |

Images total under 5 GB with the database counted; **seed data and volumes together stay around 2 GB** (soft limit). CPU only, **`linux/arm64`** on the evaluation hardware (8 cores, 32 GB RAM), with `linux/amd64` also built for the team's machines; base images by digest, lockfiles with hashes. Every image, including speech models and any ONNX runtime, must have an arm64 build (settled 2026-11-29 from the organisers' endterm guidelines; Q-5GB closed, `10` §10.1c).

## 6. When something is down

| Down | What still works | What the student sees |
| --- | --- | --- |
| The LLM provider | Today, Plan, checks, grading of objective items, the engine, the planner, to-do candidates, stock lessons, templates | Plux's code-led replies; no error text (PRN-12, R-012) |
| Embeddings | Everything; search is word-only | Nothing different |
| Speech | Text everywhere | The mic button greys out with "Voice is off for now. Type it instead?" |
| A slow database (over 1 s) | Cached plan and state from the last good read | "Using your last saved plan. Try again in a minute?" |
| The bank has no item for a unit | Teach-back, outside practice, reading | DAT-02's honest card |
| Over the daily cap | As provider down | §3's line |

## 7. What `make check` runs

Unit tests; engine replay (`04e` §12); the egress test; the fake-model eval smoke (every suite, one run); `scripts/copy-lint.py` on the copy decks; `scripts/vocab-check.sh`; `scripts/context-budget.sh`; and, before a submission push, `scripts/anonymity-check.sh`. Real-model suites run k = 3 on demand and nightly from the eval lab (`06` §6.9).

## 8. Student-facing lines in this part

"I'll have that in a moment." · "Out of words for today. Your plan still works. Open it?" · "Voice is off for now. Type it instead?" · "Using your last saved plan. Try again in a minute?" All pass `scripts/copy-lint.py`; none is scored blind yet.

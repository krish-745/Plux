# Part 6: what LiteLLM gives us, and what we borrowed from other harnesses

Two reference tables. The first decides, feature by feature, what to use from LiteLLM instead of writing it. The second records which open-source harness each design choice in parts 2 to 5 came from, so a reviewer can check the source.

Evidence tags: **[pkg]** the symbol was found in an installed LiteLLM 1.108.4 (the app pins 1.109.1; re-check there). **[docs]** from docs.litellm.ai or the vendor's repository through a reading agent; open the page before coding. **[code]** read in our own branches.

## 6.1 SDK or proxy

**Decision PC-16. Stay on the LiteLLM Python SDK, called in-process through the one door. Do not add the proxy.**

| | SDK in the door (today) | Proxy as a service |
| --- | --- | --- |
| PS wording | "All LLM and embedding calls must go through the LiteLLM library." The proxy is named for stacks that are not Python | Allowed, not asked for |
| Containers and image budget | None added | One more image against the 5 GB cap, plus its database for keys and budgets |
| What it would add | - | Virtual keys, per-student budgets, hosted guardrails, an MCP gateway, pass-through routes [docs] |
| What we already have instead | Allowed-model list, daily cap, retries, cache, fake mode, cost and trace per call, all in `prototype/api/modeldoor/` [code] | - |
| Failure modes | One process | A network hop on every call and one more thing to be down in a judge's `docker compose up` |

The proxy becomes worth it when there are several services or teams sharing keys. One FastAPI process does not need it. A reading agent recommended the proxy for its per-student budgets; the door gets those in twenty lines (`LLM_STUDENT_DAILY_CAP`, part 2 §2.8).

## 6.2 LiteLLM features, one by one

| # | Feature | Evidence | Decision | Where |
| --- | --- | --- | --- | --- |
| 1 | One call shape across providers: `completion`, `acompletion` | [pkg] `main.py`; in use [code] | **Use** (in use) | door |
| 2 | Streaming: `stream=True`, `stream_options={"include_usage": True}` | [pkg] both option names present | **Use** | part 2 §2.7, §2.8 |
| 3 | `stream_chunk_builder(chunks, messages=…)` rebuilds one response from the pieces, with usage | [pkg] `litellm_core_utils/streaming_chunk_builder_utils.py` | **Use** for the log row, cost and thinking after a stream | part 2 §2.8 |
| 4 | Tool calling in one format: `tools`, `tool_choice`, `parallel_tool_calls` | [pkg]; A already calls it [code] | **Use** in the bounded loop | part 4 §4.2 |
| 5 | Capability checks: `supports_function_calling`, `supports_response_schema`, `supports_prompt_caching`, `supports_reasoning`, `supports_vision`, `supports_audio_input` | [pkg] `utils.py` | **Use** to switch features off per model instead of failing. This is how the "any provider" promise is kept | parts 2, 4 |
| 6 | Structured output: `response_format` with a JSON schema | in use [code] | **Use** (in use) for routing, summaries, extraction, onboarding fill. Not for streamed replies | part 2 §2.7 |
| 7 | Client-side schema validation: `enable_json_schema_validation` | [pkg] name present | **Skip**. The door already validates and repairs once | - |
| 8 | Reasoning controls: `reasoning_effort`; reading `reasoning_content` and `thinking_blocks` | in use [code] | **Use** (in use). Wire the dock's effort switch that B has and never calls | part 1 port map |
| 9 | Prompt-cache markers passed through: `cache_control` on a content block | [docs] docs.litellm.ai/docs/completion/prompt_caching; `supports_prompt_caching` [pkg] | **Use**, guarded by the capability check and an env switch | part 2 §2.8 |
| 10 | Automatic marker placement: `cache_control_injection_points` | [pkg] name present in `utils.py` | **Skip**. We place two markers by hand at known section ends | - |
| 11 | Cached-token counts in usage (`prompt_tokens_details.cached_tokens`, `cache_read_input_tokens`) | [pkg] both field names present | **Use**: new `cache_read_tokens` column, shown on the admin cost page | part 2 §2.8 |
| 12 | Model facts from a local map: `get_model_info`, `get_max_tokens`, `model_cost`; `register_model` for a model the map lacks | [pkg]; the image already sets the local-map flag [code] | **Use** for the context window. Fall back to `LLM_CONTEXT_WINDOW` | part 2 §2.5 |
| 13 | Token counting: `token_counter` | [pkg]. For some models it selects a Hugging Face tokenizer, which can mean a download | **Skip by default**. Use the character estimate corrected by real usage. Opt in with `LLM_TOKENIZER=litellm` | part 2 §2.5 |
| 14 | `trim_messages` | [pkg] | **Skip**. It trims oldest first with no notion of our sections | part 2 §2.5 |
| 15 | Cost: `completion_cost`, `_hidden_params["response_cost"]` | in use [code] | **Use** (in use) | - |
| 16 | Typed errors: `ContextWindowExceededError`, `RateLimitError`, `Timeout`, and others | [pkg] `exceptions.py`; the door matches by name [code] | **Use**: one tighter re-assemble on a window error | part 2 §2.5 |
| 17 | `drop_params` | in use [code] | **Use** (in use) | - |
| 18 | Retries inside LiteLLM: `num_retries`, `RetryPolicy` | [pkg] | **Skip**. The door owns retries so that each attempt is logged and `Retry-After` is honoured (`num_retries = 0` today) | - |
| 19 | Router: load balancing, `fallbacks`, `context_window_fallbacks`, cooldowns | [pkg] `router.py` | **Skip for now**. The PS gives one `LLM_MODEL`. If the leads want a backup model, add `LLM_FALLBACK_MODEL` to the door's allow-list first | - |
| 20 | Response cache: `litellm.Cache` (memory, Redis, disk, semantic) | [docs] | **Skip**. The door's SQLite cache is exact-match, auditable and already there. A semantic cache could return another student's answer | - |
| 21 | Testing aids: `mock_response`, `mock_tool_calls` | [pkg] | **Use in tests** of the tool loop where the real LiteLLM path should run. Keep `LLM_FAKE` and `completion_fn` as the main fakes | part 4 |
| 22 | Embeddings: `litellm.embedding` | in use in `app/llm/client.py` [code] | **Later**, only if session notes get vectors | part 3 §3.3 |
| 23 | Speech to text: `transcription`, `atranscription` | [pkg] `main.py` | **Skip**. Speech runs on local models (part 5 v2 input, v3 output) | part 5 §5.1 |
| 24 | Text to speech: `speech`, `aspeech` (whole clip, no audio stream) | [pkg]; the limit is [docs] | **Skip**, same reason | part 5 §5.1 |
| 25 | Custom provider: `CustomLLM`, `custom_provider_map` | [pkg] `llms/custom_llm.py` | **Skip**. It was for Sarvam speech, which v2 drops | part 5 §5.1 |
| 26 | JSON-defined OpenAI-compatible providers, including `sarvam` (chat only) | [pkg] `llms/openai_like/providers.json` | **Note**. Sarvam chat works as `sarvam/<model>`; its listed window is 8,192 tokens | part 2 §2.5 |
| 27 | Realtime sockets | [pkg] `realtime_api/`; providers [docs, page not read] | **Skip**. Tier 2 speech is local too | part 5 §5.5 |
| 28 | Responses API with `previous_response_id` | [pkg] `responses/` | **Skip**. It keeps conversation state at the provider, which hides the context we must justify, and differs by provider | - |
| 29 | Provider-side compaction and context editing passed through | [pkg] `llms/compaction.py` dispatches Anthropic's native compaction; context editing is [docs] | **Skip**. Works on one provider family. Ours must work on any | part 2 §2.6 |
| 30 | MCP: `experimental_mcp_client.load_mcp_tools` in the SDK; a gateway in the proxy | [pkg]; [docs] | **Skip in the product**. See part 4 §4.2 | - |
| 31 | Langfuse callback | [docs] | **Skip**. D015: the door writes its own observations | - |
| 32 | Message redaction in LiteLLM's own logging: `turn_off_message_logging` | [pkg] name present | **Set it** as a belt-and-braces default, since no LiteLLM callback should see content | door init |
| 33 | Guardrails, virtual keys, per-customer budgets, pass-through routes | [docs], proxy only; some are paid | **Skip** with the proxy | §6.1 |
| 34 | Web search, vector stores, files, batches, agent-to-agent | [docs] | **Skip**. Each is an outbound call or a second store | - |

Of the 34: 15 to use or keep, 2 noted for later, 17 reasoned skips. Rows 23, 24, 25 and 27 became skips when speech moved to the browser (part 5 v2).

**Supply chain.** A reading agent reported a compromised LiteLLM release on PyPI in March 2026 (two versions, credential theft) [docs: snyk.io/articles/poisoned-security-scanner-backdooring-litellm; not verified here]. Whatever the details, the practice is the one the repo already follows: an exact pin in `prototype/api/requirements.lock`. Add `--require-hashes` to the image build, and check the pinned version against the advisory before the submission build.

**Licence.** The package metadata says MIT, with a separate licence for an `enterprise/` folder if present [pkg]. Nothing in this plan uses enterprise features.

## 6.3 What each harness contributed

| Source | What it does | What we took | Where |
| --- | --- | --- | --- |
| **Claude Code** [docs: code.claude.com/docs/en/interactive-mode, /context-window, /memory, /prompt-caching, /sessions] | `/btw` asks a side question that sees the conversation, has no tools, can run during a turn, and never enters history. Compaction replaces history with a summary and rebuilds standing context from disk. Memory is an always-loaded index plus on-demand entries. Mid-session edits to standing context wait for the next compaction so the cached prefix holds. Sessions are append-only transcripts that can be resumed or branched | The aside's semantics. "Rebuild from records, do not trust the summary" for goal, plan and evidence. Index plus bodies. The frozen S3 snapshot. Session notes in place of transcript resume | part 2 §2.1, §2.4, §2.6; part 3 §3.7 |
| **Claude API** [docs: platform.claude.com/docs/en/build-with-claude/compaction, /context-editing, /prompt-caching; /agents-and-tools/tool-use/memory-tool] | Server-side compaction and tool-result clearing; a client-stored memory tool with file commands; up to four cache breakpoints, invalidated in the order tools, system, messages | Only the cache ordering rule (it fixed S0 to S4). The rest is one provider's feature | part 2 §2.1, §2.8 |
| **Pi** [docs: github.com/badlogic/pi-mono; mariozechner.at/posts/2025-11-30-pi-coding-agent] | A small agent with a system prompt under about a thousand tokens. Sessions are append-only entries. Compaction triggers on window minus a reserve, keeps a recent tail by tokens, stores the summary as a new entry with a cut point, and uses fixed headings. Separate queues for steering and follow-up messages | A small fixed S0. Trigger from a reserve, not a fixed count. The summary as a cut point over untouched raw turns. Fixed summary headings. Follow-up queueing in the dock | part 2 §2.2, §2.5, §2.6 |
| **oh-my-pi** [docs: github.com/can1357/oh-my-pi, docs/memory.md, docs/compaction.md, docs/ttsr-injection-lifecycle.md] | A fork of Pi. Memory in two phases (extract per session, consolidate under a lock) injected under a token cap. Idle and speculative compaction. Rules that watch the output stream and abort and retry on a match. Model roles by cost | Extract at close, tidy as a locked job, cap what is injected. Compaction after the turn. The sentence gate on the stream. A cheap effort for summaries and extraction (already in `LLM_EFFORT_BY_CALL`) | part 2 §2.6, §2.7; part 3 §3.5, §3.8 |
| **T3 Code** [docs: github.com/pingdotgg/t3code, docs/internals/overview.md and apps/server/src/orchestration-v2/] | A web and desktop UI over coding agents. Commands become events and projections in one transaction with an outbox for side effects; commands carry ids so retries are safe. Threads per project. Side chats start from a capped, deterministic handoff. Live streams replay from a buffer on reconnect | `client_turn_id` receipts. The jobs table written in the turn's transaction. Threads as the unit the UI lists. The refetch-on-reconnect rule. Its side-chat handoff was considered and not used | part 2 §2.2, §2.4, §2.9 |
| **OpenCode** [docs: opencode.ai/v2/docs/compaction; source not reachable when read] | Auto-compaction at a buffer below the window, a kept tail, pruning of old tool output before summarising | Prune large tool results before folding, when the tool loop exists | part 4 §4.2 (the 1,500-token cap) |
| **Codex CLI** [docs: github.com/openai/codex, codex-rs/core/src/compact.rs, codex-rs/app-server/README.md] | Compaction with one retry on overflow; a thread, turn and item protocol between UI and agent | The one-retry-then-fallback rule on a window error. Thread and turn as the two ids on every event | part 2 §2.5, §2.7 |
| **Letta**, **mem0**, **Zep**, **LangMem** | Memory systems | See part 3 §3.1 | part 3 |

What does not transfer from single-user coding tools to a web product with many students: sessions as files in a project folder; checkpoints as git refs; memory as markdown files found by walking directories; timers and queues held in memory; provider keys on the user's disk; trust in the one user at the keyboard. Each has a database-backed equivalent in parts 2 and 3.

## 6.4 Model cost notes for choosing the tuned model

The door is model-agnostic and the PS requires that. For the report's cost line, a reading agent collected list prices on 2026-11-17 [docs: platform.claude.com/docs/en/about-claude/pricing; aistudio.google.com/docs/pricing; the OpenAI page could not be read]. Treat them as leads, re-read the pages, and report what `GET /api/admin/cost` measures on the model actually tuned (`.env.example` names it). Two facts that matter for design, whatever the model:

- Cached input is billed at a small fraction of fresh input on the providers that cache, and some require a minimum prefix length before caching starts. That is the case for the stable prefix in part 2.
- The cheap tier of every family is enough for routing, summaries, extraction and onboarding fill. Those call types already default to low effort; `LLM_MODEL_BY_CALL` can also send them to a cheaper model from the allowed list [code].

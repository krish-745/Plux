# PRD v2 research, track 4: voice, LiteLLM, model picker, generative Board, timestamp retrieval

Date: 2026-11-19. Research input for PRD v2, not a decision. Ownership: this track owns the speech stack, the LiteLLM audit, the picker, the Board's generative UI and the **retrieval technology** for lecture timestamps. The knowledge-graph thread owns **when** to cite. The scene schema itself belongs to T008 (stream 6 with stream 7 and the product lead), so section 5 proposes and does not decide.

Numbers come from the repo (decisions, insights, code) or from a cited source. Anything else is marked [untested].

## 0. The short version

1. **True speech-to-speech is ruled out** by no GPU and a 5 GB total for every image (PS §6, I-401), and it would replace GPT-5.x as the brain. We build a **streaming cascade with two lanes**: an instant reflex lane that only says lines true whatever the answer, and the thinker lane (Luna, tools, checks).
2. **Speech-to-text is the open risk.** The demo's browser recognizer is banned, and Whisper small scores 38.4% word error on Hindi. A 1-day spike decides.
3. **Indus TTS is fast on CPU but has one voice, no cloning, no expressive controls, and weak English.** It reads Devanagari as Hindi and Latin as English, which gives us a clean code-mixing rule.
4. **LiteLLM's urgent gap is the unpinned version** (`litellm>=1.70` on 6.1; 1.107.0 shipped malware). Tools already exist in the backend. MCP only as a dev tool.
5. **Board: two tiers** (checked kinds that can ask, explain primitives for any course), the existing pencil as a HeyClicky-style pointer, no Manim. **No transcript files exist on any branch**, so timestamp retrieval waits on data.

## 1. Constraints that shape everything here

| Constraint | Source | What it rules out or forces |
| --- | --- | --- |
| No GPU, linux/amd64, starts in a few minutes | `docs/PS.md` §6 | GPU speech models, vLLM-only models (Qwen3-ASR streaming) |
| Total image size under 5 GB; the organisers' written answer says only the data volume is outside it | PS §6, I-401 (D003 still says the database is outside; I-401 supersedes it in practice) | Every speech model competes with the app. Postgres can drop to 626 MB (I-401) |
| Every model call through LiteLLM; config by env only; no model names in code | PS §5, brain fact `constraints.ai.gateway` | Picker must read env; speech through `litellm.transcription`/`speech` to a local server |
| No outbound calls except the model provider | PS §6 | Browser speech recognition, YouTube embeds, CDN fonts or math libraries, Hugging Face downloads at runtime |
| Audio never traced, prompt text off by default | D015 | Voice eval sets must be synthetic or team-read, never students |
| Answers on the Board are computed by code, graded on the server | BRD-12, T008 note | Free-form generated visuals cannot carry graded asks |
| A spoken "yes" never approves a plan change | `05-speech.md` §5.4 on `wbs/3.1-kb-ingest` | Voice can propose; a tap approves |

## 2. Voice

### 2.1 What exists today

- **Demo** (`origin/wbs/6.2-voice-tts-demo`): four CPU TTS engines, 16 language and model combinations, an image of about 3.3 GB with all four. Indus is the only engine that streams. It calls OpenRouter directly, uses `openai/gpt-5.6-luna` with effort none and 200 max tokens, and splits sentences early at a comma after 24 characters. It records `llm_ttft`, `tts_first` and `rtf` per turn but saves none of them.
- **Specs**: LLM_v2 §12 chose a push-to-talk cascade behind `VOICE_ENABLED=0` with a spike pass bar. `05-speech.md` on `wbs/3.1-kb-ingest` adds a `SpeechPort` with off, LiteLLM, Sarvam and local adapters, and decision PC-15: text and audio are separate streams, the text is the truth, audio is fetched per sentence by `(turn_id, n)`, and the spoken form is made by code (`speakable()`).
- **Measured latency**: model-written replies took 1.5 to 3.8 s across 13 messages, and rule replies 16 to 141 ms (I-503, A30).

Both specs are sound. What changes is the ambition: a live conversation you can interrupt, and voice as a pillar (mock interviews, role play, yap mode).

### 2.2 Ways to read "dual stream, like OpenAI Realtime"

| Option | What it is | Fits the constraints? | Cost | Verdict |
| --- | --- | --- | --- | --- |
| A. Open speech-to-speech model in Docker | Moshi, Qwen3-Omni (thinker-talker), GLM-4-Voice | No. GPU, size, and the brain is no longer GPT-5.x, so no tools or validators | Weeks | Rejected |
| B. Provider realtime model through LiteLLM | `gpt-realtime` over the LiteLLM proxy's `/v1/realtime` | Partly. It is the configured provider, but it needs a hard-coded realtime model, a second service, and it bypasses our validators unless it hands every factual turn to the text model | 1 to 2 weeks | P2 experiment only, off by default |
| C. Streaming cascade, one lane | Streaming STT, then the normal turn, then sentence-by-sentence TTS | Yes | About a week on top of LLM_v2 W1 [untested] | The base |
| **D. Streaming cascade with a reflex lane** | C plus an instant first line in the persona's voice while the thinker runs | Yes | C plus 2 to 3 days [untested] | **Recommended** |

Option D is the same shape as the "chat supervisor" pattern in OpenAI's realtime agents examples, where a fast voice model handles small talk and hands real work to a stronger text model with tools [from memory, not re-fetched]. Qwen3-Omni's thinker-talker split is the research version of the same idea (arXiv 2509.17765).

### 2.3 Recommended design: two lanes, one brain

```
mic (AudioWorklet, 16 kHz PCM) -> WebSocket -> speech service
   VAD (Silero, MIT) + turn-end check -> streaming STT partials -> final transcript
                                   |
              +--------------------+---------------------+
              v                                          v
   REFLEX lane (code, < 400 ms target [untested])   THINKER lane (the normal turn, LLM_v2 §2)
   picks a line from a cached phrase bank by          guard -> context -> GPT-5.6 Luna + tools
   intent; already synthesised, plays at once         -> validators per sentence -> ledger
              |                                          |
              +---------> one audio queue <--------------+  sentence n -> speakable() -> TTS stream
                                   |
              barge-in: VAD fires while playing -> stop audio, cancel queued TTS,
              let the text turn finish, store spoken_upto
```

**Drift to flag (tech lead):** LLM_v2 §12 and `05-speech.md` send speech through the LiteLLM door as whole clips, and `05-speech.md` puts live interruptible speech after the submission. Live streaming needs the browser to talk to the speech service directly. Proposed order: push-to-talk through the door first, streaming second.

Rules for the reflex lane, so it can never say something wrong:

- **It only says lines that are true whatever the answer is.** "Achha, let me pull up your plan." "Good question, one second." "Hmm, ek minute." It never states a fact, a number, a course or an opinion.
- **Start with code, not a model.** A phrase bank (about 40 lines per persona and language [untested]) picked by the intent the router already computes, pre-synthesised at build, so it costs nothing at run time. Narrator templates are already cached this way in LLM_v2 §12.
- **Upgrade only if evals show a gap**: a second LiteLLM call (Luna, effort none, no tools, one short sentence) through the same validators, at one extra call per spoken turn.
- **Silence is still allowed.** BRD-16 says the Professor speaks rarely. The reflex lane fires only when the thinker has not produced audio within a threshold (start at 700 ms [untested]).

Latency targets. Industry write-ups put a natural conversation at about 800 ms from end of speech to first audio, with p95 near 1.5 s (twig.so), and one tuned cloud stack at 680 ms p50 (ElevenLabs). Our cloud model's first token is the biggest unknown. Proposed budget [untested]: turn-end detection 200 ms, STT tail 150 ms, first reflex audio by 400 ms, first thinker audio by 1.5 s p50 and 3 s p95. The demo's timing dict already measures most of these; save them per turn into the trace.

### 2.4 Speech-to-text: the spike that decides

| Candidate | Hindi evidence | CPU | Licence | Notes |
| --- | --- | --- | --- | --- |
| faster-whisper `small` or `medium`, int8 | Whisper FLEURS Hindi WER: small 38.4%, medium 26.8%, large-v2 21.5% (Whisper paper, Table 13) | small int8 transcribed 13 min of audio in 1 min 42 s on an 8-thread desktop i7 (faster-whisper README) | MIT | Not truly streaming; use a sliding window. Medium is about 769M parameters |
| AI4Bharat IndicConformer 600M (ONNX int8) | Hindi WER about 12 to 15% on Kathbath and FLEURS, community ports, GPU numbers [untested] | No CPU number found | Check the card | Best Hindi accuracy found; how it spells English words in Hinglish is unknown |
| Qwen3-ASR 0.6B or a Hinglish fine-tune (Srota) | Srota reports HiACC conversational WER 24.5% down to 14.2% | Card is GPU-oriented; streaming needs vLLM | Apache-2.0 | Only if it runs on CPU in the spike |

Ruled out: Kyutai STT (English and French only), Parakeet and Canary (25 European languages), Moonshine (English only).

**Spike pass bar** (extends LLM_v2 §12, all must hold on a 4 vCPU machine with no GPU):

1. 30 team-read sentences, 10 each in Indian English, Hindi and Hinglish, heavy in course codes and technical terms. No student or interview audio, ever.
2. Word error at most 20% on Hinglish and 15% on Indian English [untested bars; set after the first run].
3. Real-time factor at most 0.5, and the final transcript within 300 ms of end of speech.
4. The speech image adds at most 1.5 GB [untested], and the total stays under 5 GB.
5. Runs with `--network none`, weights baked in, licence recorded with its URL.

Show the transcript before sending, editable for 1.5 s (`05-speech.md` §5.4), because course codes are where recognizers fail.

### 2.5 Text-to-speech: Indus, and a script convention for code-mixing

What the Indus card says (all vendor claims [untested on our hardware]): a fine-tune of Kyutai pocket-tts on about 90 hours of single-voice Hindi and Hinglish customer-service speech, CC-BY-4.0 weights, 24 kHz streaming, first chunk 51 ms p50 at int8 on one EPYC thread, loads in 3 to 6 s. One voice (Inaya). Cloning disabled. No emotion or style controls. Its normaliser reads numbers, dates and percentages in Hindi words; IDs can be read in English with `ID_DIGITS=en`; strings of 9 or more digits can slur. **It expects Devanagari and reads romanised Hindi as English.**

This suggests a rule, to be settled by a listening test of both demo settings (English in Latin script, or everything in Devanagari). **Canonical spoken text is mixed-script: Hindi words in Devanagari, English words and every technical term in Latin script.** Then:

- The TTS says Hindi words in Hindi and English words in English, in one voice, with no language switch per clause.
- The model writes this form directly (one line in the voice prompt). Code checks it: every Devanagari run must be Hindi, technical terms from the knowledge graph must stay in Latin script.
- The display can show the student's choice. Devanagari to Roman is a deterministic rule-based transliteration [untested library choice]; Roman to Devanagari is not, which is why the canonical form is mixed-script and not romanised.
- `speakable()` (code) still strips markdown, citation markers and code, reads course codes letter by letter, and says "the formula on screen" for anything past simple maths.

The mismatches to raise with the product lead:

| Brief asks for | Indus gives | Options |
| --- | --- | --- |
| Teaching in English | English is off-domain (our demo's own note) | Spike: team rates 20 English teaching sentences. If poor, use Mithi (Apache-2.0, has Indian voices, not streaming) for English-only turns and accept a voice change between modes |
| Expressive persona | No controls | Expression through words and punctuation, plus short non-speech earcons; section 2.7 |
| Distinct interviewer or founder voices | One voice, no cloning | Kyutai pocket-tts (MIT) supports cloning from a WAV, English-first. A second voice needs a voice sample we have rights to; a teammate's voice is personal data, so it needs consent and must stay out of anything that names them |
| Fine-tuning on our phrases (brief) | Possible in principle | Not before the submission. The cheaper path is the normaliser and a pronunciation lexicon for course terms |

### 2.6 Language policy

- **Mirror the student.** Detect the script and language mix of each student turn (code, per word) and reply in the same mix. Store the preference as a memory row with source "you said" or "observed".
- **Teaching content stays English** (brief), so terms, Board text and citations are always English; the chat around them can be Hinglish.
- Research says models are weaker on code-mixed text than on English (CodeMixBench, EMNLP 2025), and humans write Hinglish mostly in Latin script while models drift into Devanagari (arXiv 2601.07153). So build a 50-item Hinglish set, rated by the team, before trusting any model or prompt.
- Other Indic languages: Indus is Hindi only. Indic Parler-TTS covers about 20 Indic languages with style set by a text description, but it does not stream. Treat other languages as text-only for v2 unless a spike says otherwise.

### 2.7 An expressive persona within these limits

The evidence says warmth in the words matters more than voice quality. A meta-analysis of 43 studies found a small but real learning gain from pedagogical agents (Schroeder, Adesope and Gilbert), and modern synthetic voices now get persona ratings close to human ones without changing learning outcomes (Craig and Schroeder, 2017 and 2019). So:

- **A persona bible** in one file: name, three traits, how it jokes, what it never does (sarcasm about marks, fake urgency), fillers by language ("achha", "chalo"), and how YOU-05's Warm, Crisp and Strict shift each. The system prompt and the reflex phrase bank are generated from it.
- **Prosody through text** (short sentences, commas for pauses) and **earcons** for "thinking", "correct" and "try again", which never say anything wrong.
- **Persona consistency is a taste call** for the blind fresh-eyes reviewer, not a model grader.

### 2.8 Voice mock interviews and role play

- A **scenario card**: role (interviewer, UPSC interview board, founder, product manager), 3 to 5 rubric criteria with anchors, the skills tested (from the knowledge graph), time per answer, at most two follow-up probes per question.
- **Code owns** the timer, the next question and score totals. **The model owns** follow-up wording and a per-criterion judgement as strict JSON quoting the student's answer. Grade three times and count what agrees (as BRD-13).
- **The report** marks rubric moments on the transcript, reusing the citation chip from section 6. Spoken answers feed mastery as their own, weaker evidence type; the mastery thread sets the weight.
- **Text mode must work too**, since judges may have no microphone.
- Reference: Google's Interview Warmup gives feedback on job terms, talking points and filler words, with no score; a CompTIA review says AI practice should sit beside human practice. We found no controlled study of learning gains from AI voice role play.

### 2.9 Image budget [untested until built]

| Piece | Size evidence |
| --- | --- |
| Postgres (pgvector, AGE) slim | 626 MB (I-401) |
| Frontend standalone | about 40 MB plus a Node base (D011) |
| onnxruntime | 27.8 MB wheel (PyPI) |
| Silero VAD | about 2 MB (README) |
| Indus | 0.1B parameters (card). Runs on torch today (demo Dockerfile), and CPU torch is large; an ONNX export would save the most [untested] |
| STT model | 244M (Whisper small) to 769M (medium) parameters, or 600M (IndicConformer) |

Build the speech image once in the spike and record its size with `docker images` before anyone commits to voice in the judged build.

## 3. LiteLLM audit

### 3.1 What we have and what we lack

Status columns come from `professor/` on `origin/wbs/6.1-integration` and LLM_v2 §15. LiteLLM facts come from docs.litellm.ai (fetched 2026-11-19).

| Feature (exact parameter) | Today | Gap and recommendation | Priority |
| --- | --- | --- | --- |
| Version pin | `litellm>=1.70`, unpinned | 1.107.0 shipped a credential stealer on 2026-10-21 (LiteLLM's own post). Pin an exact version installed by hash, chosen from the maintainers' advisory on the day. The brain says 1.106.2, LLM_v2 says 1.109.1, PyPI's latest is 1.110.1; pick none of these blind. Cosign verification exists from 1.111.0-dev.3 | P0 |
| Tools: `tools`, `tool_choice`, `parallel_tool_calls` | Seven tools in `agent.py`; the MVP frontend does not call them | Wire the student route (LLM_v2 W1). Allow parallel calls only for read-only tools | P0 |
| Capability checks: `supports_function_calling`, `supports_response_schema` | Planned (LLM_v2 §15 #16) | Needed so a judge's other model degrades cleanly | P0 |
| Streaming: `stream=True`, `stream_options={"include_usage": True}`, `stream_chunk_builder` | Not streaming | Required for voice; test parallel tool calls in streams end to end | P0 |
| Structured output: `response_format` json_schema with `strict` | Planned `complete_json` | Use for scenes, rubric grading, onboarding parse | P0 |
| Effort: `reasoning_effort` (none, minimal, low, medium, high, xhigh, max, default) | `effort_for(call_type)`, `LLM_EFFORT_BY_CALL` | Add a per-request override for the picker. The Luna page lists none to max; test each tier | P1 |
| `verbosity` (low, medium, high) | Not used | Low for voice turns; OpenAI's example went from 560 to 1288 output tokens between low and high | P1 |
| Responses bridge | Not used | LiteLLM's docs say effort plus tools on gpt-5.4 and later routes through the Responses API on its own. Add it as an assertion in `test_litellm_facts.py`, since one doc read is not proof | P1 |
| Prompt caching: `prompt_cache_key`, `cached_tokens` | Trace planned | One cache key per student and lane; keep the stable prefix first (LLM_v2 §7) | P1 |
| Retries and fallbacks: Router `num_retries`, `retry_policy`, `fallbacks` | Door has its own retry; LLM_v2 says no Router | Keep our door, but add an optional `LLM_FALLBACK_MODEL` from `LLM_MODELS` on rate limits. The rubric scores graceful handling of rate limits | P1 |
| Langfuse: `success_callback = ["langfuse"]` | D015, off unless keys are set | LiteLLM's page says it needs `langfuse>=4.7,<5` and a server at 3.63.0 or later; 6.1 pins 4.18.0 | P1 |
| Speech: `litellm.transcription`, `litellm.speech` with `api_base` | Planned | Keeps speech "through LiteLLM" to our local server. `api_base` support is only implied on the docs page, so it stays in the step-zero facts test. LiteLLM's speech call returns a whole clip, so the browser streams from our speech service directly and the door handles the non-streaming path [untested split] | P1 |
| MCP: `litellm.mcp_client.load_mcp_tools`, `call_openai_tool` | Not used | `experimental_mcp_client` is now a deprecated alias. See 3.2 | P1 (dev only) |
| Realtime: proxy `/v1/realtime` | Not used | Option B in 2.2 only | P2 |
| A2A, vector stores, rerank, guardrails, budgets | Not used | Not needed: one agent, Postgres, our own guard and daily cap | No |

So the backend has tool calling; the product just does not reach it yet.

### 3.2 MCP

- **In the judged build: no.** Our tools are in-process Python. MCP adds a process and a protocol, and a remote MCP server would be an outbound call. LLM_v2 §15 reached the same view.
- **For the team: yes, a dev-only MCP server** inside compose, under a profile that is off by default. It wraps the admin and eval API: create and edit profiles, advance the semester, run an eval set, read a trace. Claude Code can then run experiments and hill climb against the real system, which is the "GAN-like" loop the brief wants. It never ships in the judged path, so the egress test is unchanged.
- **Option not taken, your call:** an in-compose MCP server for the Professor's own tools, so chat, voice and an admin agent share one tool surface. Cost: a process and a protocol for no gain in the judged path. Listed in Questions.
- If we ever expose MCP through the LiteLLM proxy, stdio servers stay off unless `LITELLM_ENABLE_MCP_STDIO=true` is set.

## 4. Model and effort picker

- GPT-5.6 launched on 2026-07-09 as Sol (strongest), Terra and Luna (fastest) (Axios). Sources disagree on prices, so we quote none.
- OpenAI says the lowest effort gives the fastest first token but should be avoided for planning and tool-heavy work; medium is the default (cookbook). High effort used about 23 times the tokens of minimal for a small gain over medium (Artificial Analysis).
- GPT-5's hidden router without a picker drew a backlash and the picker returned within days (TechCrunch). Claude.ai shows model and effort separately; Kiro hides effort for models that lack it.

**Proposal:**

| Surface | What it shows | Rules |
| --- | --- | --- |
| Student, in the dock | Speed: Quick, Balanced, Deep. A model menu only if `LLM_MODELS` lists more than one | The labels map to efforts through env (`LLM_EFFORT_LABELS`, default none, low, medium [untested]). Per student, remembered |
| Admin and Lab | Every model in `LLM_MODELS` by every effort it accepts, per call type (`LLM_EFFORT_BY_CALL` exists) | Each eval run records model and effort; run one eval set across the matrix |
| Floors, in code | Grading, plan proposals and scene generation never go below the floor set in env | A student's "Quick" applies to chat, not to grading |
| Voice | The thinker lane is capped at low effort [untested] | Latency comes first in voice |

- **No names in code.** Labels come from env aliases; the default comes from `LLM_MODEL` (the brief says Luna at low effort).
- **Probe at start-up.** Send one tiny call per model and effort, cache which ones work, and hide the rest. If a judge sets `LLM_MODEL` to another provider, the picker shrinks to one model and the efforts that model accepts.
- **Show a speed hint from our own traces** ("usually about 2 s"), not a price.

## 5. Generative Board

### 5.1 What exists

On `origin/wbs/1.1-ui-prototype` (the same on 6.1): `frontend/src/scenes/types.ts` defines a Scene: kind, data, 3 to 12 beats with exactly one ask as the last beat, a chalk rule of at most 9 words, an unseen variant and a say-back checklist. Eight kinds: tree, funnel, stack, table, equation, contrast, schedule, matrix. Components lay themselves out in a 640 by 380 frame and compute every answer in code; `validate.ts` rejects a claimed answer that code disagrees with. Ten hand-written stock scenes cover cards, not courses. `source.ts` takes an optional `generate`, retries twice, then falls back to stock (BRD-11, BRD-14). A `pencil` element already moves on the board. Animation uses `motion` 14.10.1; speech is a 52 ms-per-word typewriter.

This is already the right design: declarative JSON, no coordinates from the model, answers by code. The job is to widen it to any course without losing BRD-12.

### 5.2 Why not Manim, and what the field converged on

- LLM-written Manim needs a render loop: TheoremExplainAgent reached 93.8% success with o3-mini on 240 theorems, with most videos still showing layout problems (arXiv 2502.19400); ManiBench lists API hallucinations, LaTeX errors and layout collisions. Manim also renders server-side and needs LaTeX and ffmpeg in the image.
- Generative UI converged on one pattern: a component catalog with schemas, a flat element list by id, streamed patches, validation before render, events back to the agent (A2UI, json-render, Tambo). AG-UI and MCP Apps are transports, not scene formats.
- So: **our own small library on this pattern**, not a third-party runtime. Avoid tldraw (paid licence since SDK 4.0). Bundle KaTeX locally (D011).

### 5.3 Two tiers

| Tier | What | Can it ask a graded question? | Examples |
| --- | --- | --- | --- |
| **Checked kinds** | Components whose code computes every answer | Yes (BRD-12) | Today's eight, plus proposals: graph traversal, supply and demand (equilibrium computed), timeline ordering (UPSC: order events by date in data), balance an equation (matrix null space), truth table, probability tree, number line, sorting trace [untested which come first] |
| **Explain primitives** | General building blocks for any subject | No. They explain; the ask comes from a checked kind or the question bank | text, math (KaTeX), plot (function or points), diagram (nodes and edges, auto layout), table, timeline, flow, two-column compare, callout, code block with highlighted lines, image placeholder |

- A scene picks a **layout template** (single, split, top and bottom, 2 by 2), never pixel positions.
- A checked kind can sit inside a primitive layout, so a UPSC lesson can show a timeline primitive for context and a timeline-ordering kind for the ask.
- New checked kinds come from evidence: add one when two course families need it (from the knowledge-graph thread's readiness audit).

### 5.4 The pointer: HeyClicky's idea, on our Board

HeyClicky is a desktop helper that looks at your screen, answers out loud and "points to exactly where to click and draws on your screen" (heyclicky.com). On the Board we can do better because we know every element's id.

- **Beat actions** target ids: `point`, `circle`, `underline`, `arrow(from, to)`, `write(text, near)`, `clear`. The pencil moves on an eased path and arrives before the words that refer to it.
- **Sync per sentence or beat, not per word.** No source confirmed word timestamps from Indus or LiteLLM. Word reveal can be spread over the clip length (LLM_v2 §12).
- **Lint**: every target exists, at most one pointer action per sentence, no pointing at a `secret` part before the answer.
- **Evidence**: a meta-analysis found signalling helps learning (d = 0.38, Alpizar, Adesope and Wong 2020 [secondary source]). A study with an on-screen agent found pointing at the specific part being narrated beat general pointing [secondary source]. A video-lecture study found no clear gain from showing a teacher's gaze or mouse cursor (Utrecht). Read together: point specifically and rarely, tied to the words. Test it with students in a 30-minute spike.
- **Point to ask (new)**: the student taps any element and asks about it. The side lane gets the element id and the scene, so "what is this?" has exact context.

### 5.5 Generation pipeline

1. Pick candidate kinds in code from the card's skill tags and course family; the model chooses among at most three.
2. Generate with `response_format` json_schema and `strict`, with the schema generated from `types.ts` so the two never drift.
3. Stream the scene as patches: data first (so code can compute answers), then beats one at a time, so beat 1 draws while the rest arrives.
4. Validate: schema, lint (targets exist, text fits, at most N elements), answers by code, the variant differs (exists in `validate.ts`).
5. On failure, one repair call with the error list, then stock (BRD-11, BRD-14).
6. **Pre-generate** the next two cards in a plan when the plan is made, and cache by card, kind and level, so most lessons open instantly [untested hit rate].

### 5.6 System prompts that work for any course

Layers, each built from a file: (1) **the catalog**, generated from the schema, one tiny example per kind; (2) **teaching rules**: signalling, segmenting, no decoration, one idea per scene, the student's turn last; (3) **Board idioms per course family** from the knowledge graph: CS (traces, trees, arrays), economics (curves, equilibrium), chemistry (equations, reaction arrows), UPSC (timelines, cause and effect), design (contrast, grids); a family with none uses primitives only and is flagged in the readiness audit; (4) **the student block**; (5) **the card's notes with citation ids**, so a scene can say "see lecture 7 at 12:34".

### 5.7 Board evals

Per course family, 20 cards [untested count]: first-pass validity rate, repair rate, stock fallback rate, time to first beat, and a blind fresh-eyes taste score. Plus a bundle check that no Board answer ships in the frontend bundle (T008 note).

## 6. Timestamp retrieval (technology only)

**Data first.** No `.vtt`, `.srt` or transcript files exist on any remote branch. The knowledge graph holds 604 video resources (`EXTERNAL_DATA_NEEDS.md` on `wbs/3.1-kb-ingest`) with `duration_s` for the whole video and a transcript summary, but no segments.

**Proposed design:**

- **Table** `media_segments(id, resource_id, video_id, start_s, end_s, text, lang, chapter, source_kind, tsv, embedding)`, where `source_kind` is caption, aligned or summary-only.
- **Ingest at build time only.** No YouTube calls at run time.
  - Timed captions (SRT or VTT): repair sentence boundaries, then merge into windows of about 45 to 60 s with about 15% overlap [untested; tune on our eval].
  - Untimed NPTEL text: forced alignment needs audio (WhisperX, MFA). **Cheaper option**: when both an untimed clean transcript and timed auto-captions exist for the same lecture, align the two texts with sequence matching and carry the times over. No audio needed [untested].
  - Two granularities: windows for citing, chapters for context.
- **Contextual header per window**: one LiteLLM call at build time ("Lecture 12 of a data structures course, about AVL rotations"). Anthropic measured top-20 retrieval failures falling from 5.7% to 2.9% with contextual embeddings plus contextual BM25, and to 1.9% with a reranker.
- **Search**: reuse `kb/src/kb/retrieval.py` on 3.1, which already fuses Postgres full-text and pgvector by RRF with k = 60, and add segments as a source. Keyword-only when `EMBEDDING_MODEL` is unset (brain rule). Note that Postgres `ts_rank` is not true BM25. Normalise Hinglish queries (one script, plus a small synonym list from course terms).
- **Citations**: the model cites segment ids (`[V3]`), never URLs. Code builds the link (`youtube.com/watch?v=ID&t=<start_s minus a few seconds>s`) and extends `check_citations` in `ask.py`. A cheap overlap check between the sentence and the cited window drops weak citations and falls back to a note-level citation.
- **Links, never embeds.** An embedded player is an outbound call from our page.
- **Eval**: 50 questions per course with gold moments. Score which video first, then which moment (MedVidQA's split), with "within 10 s" and "within 20 s" of the gold start. Allow several correct moments (QVHighlights).
- **Proposal to the knowledge-graph thread** on when to cite: a timestamp for definitions, derivations and worked examples when retrieval is strong; the whole video for overviews; nothing when retrieval is weak. Their call.
- **Terms**: NPTEL's FAQ allows downloading for personal offline viewing. It does not clearly allow shipping transcripts or derived timestamps. Check before the submission.

## 7. Further ideas from this track

1. **Explain it back, out loud**: the say-back (BRD-08) as a spoken check on the same checklist, so voice yields mastery evidence.
2. **Scenes as a question factory**: checked kinds make endless variants with code-computed answers, easing the "too few questions" problem. For the mastery thread.
3. **Lecture moments inside lessons**: a beat can link a cited lecture moment.
4. **Commute mode**: audio-only daily-card revision by voice; plan changes still need a tap.
5. **Round-trip voice test**: Indus speaks the team's Hinglish set, our STT transcribes it, CI tracks the error. Biased but free of human audio.

## Recommended decisions

- **Voice shape:** streaming cascade with a code-only reflex lane (option D), because it keeps GPT-5.x, tools and validators, and fits no GPU and 5 GB.
- **Voice in the judged build only if the STT spike passes**, because a broken mic costs more than no mic. Text mode stays complete either way.
- **STT:** run the three-candidate spike before naming a model, because no CPU Hinglish number exists.
- **TTS:** keep Indus for Hinglish and Hindi; pick the script convention by listening test, because it streams fast on CPU and reads Devanagari as Hindi and Latin as English.
- **English teaching voice:** decide after a 20-sentence listening test, because our demo marks Indus English as off-domain.
- **LiteLLM:** pin an exact, hash-checked version from the advisory now, because 6.1 is unpinned and 1.107.0 was malicious.
- **MCP:** dev-only server for Claude Code hill climbing, off in the judged build, because runtime MCP adds nothing and risks egress.
- **Picker:** env-driven, probed at start-up, three speed labels for students and a full matrix for admins, because the PS bans model names in code.
- **Board:** two tiers, checked kinds and explain primitives, because it keeps BRD-12 while covering any course.
- **No Manim in the image**, because of render failures, server-side rendering and image size.
- **Pointer:** element-id targets, synced per beat, because no word timestamps are available.
- **Timestamps:** build-time segment table on the existing hybrid search, links never embeds, because it reuses `retrieval.py` and makes no run-time calls.

## Requirements

| ID | Priority | Requirement | Acceptance criterion a judge could check |
| --- | --- | --- | --- |
| LLM-01 | P0 | LiteLLM pinned to one exact version, installed by hash | The lockfile shows one exact LiteLLM version with a hash, and it is not 1.82.7, 1.82.8 or 1.107.0 |
| LLM-02 | P0 | The Professor's tools reach the student through a streaming route | Asking "what should I improve?" in the dock streams text and shows a card made by a tool |
| LLM-03 | P0 | The product degrades cleanly on a model without tools or JSON schema | With `LLM_MODEL` set to a model that lacks them, chat still answers and the trace shows the fallback path |
| LLM-04 | P1 | A rate limit falls back to another listed model or a code-led reply | With a forced rate-limit error, the student gets a reply within the turn deadline |
| PICK-01 | P1 | Students choose Quick, Balanced or Deep; the choice changes effort | Switching to Deep changes the effort recorded in that turn's trace |
| PICK-02 | P1 | Only models from `LLM_MODELS` and efforts that model accepts are shown | Setting `LLM_MODELS` to one model hides the model menu; no model name appears in source outside `.env.example` |
| PICK-03 | P1 | Grading and plan changes never run below the floor effort | A Quick student's grading call shows the floor effort in the trace |
| VOX-01 | P0 | No speech leaves the compose network | The egress test passes with voice on, and the speech container runs with `--network none` |
| VOX-02 | P1 | Spoken input in Indian English, Hindi and Hinglish | On the team's 30-sentence set, word error is within the spike's bar; the transcript is shown before sending |
| VOX-03 | P1 | First audio arrives fast | End of speech to first audio is under 1.5 s at p50 in the trace report [untested target] |
| VOX-04 | P1 | The student can interrupt | Speaking during playback stops audio within 300 ms and the stored reply ends where the audio stopped |
| VOX-05 | P1 | A spoken yes never approves a plan change | Saying "yes" to a change card leaves it proposed until tapped |
| VOX-06 | P2 | Voice mock interview with rubric feedback | A 5-question mock produces a report with a score per criterion and a quoted answer for each; it also runs in text mode |
| LANG-01 | P1 | Text replies mirror the student's language, no voice needed | A typed Hinglish question gets a Hinglish reply with technical terms in English |
| VOX-07 | P2 | Spoken reply language mirrors the student | A Hinglish question gets a Hinglish reply with technical terms in English |
| GEN-01 | P0 | Every generated scene passes validation or falls back to stock | No lesson ever shows a broken scene; the trace shows a repair or a fallback when one happens |
| GEN-02 | P0 | Graded answers are computed by code | A scene whose claimed answer is wrong is rejected; no Board answer is in the frontend bundle |
| GEN-03 | P1 | Lessons can be generated for every supported course family | For each family, at least one generated lesson opens and passes validation |
| GEN-04 | P1 | The pointer points at what is being said | In a generated lesson, each pointer action targets an element named in the same beat |
| GEN-05 | P2 | Tap an element to ask about it | Tapping a node and asking "what is this?" gets an answer about that node |
| RET-01 | P1 | Lecture answers cite a moment when one supports them | A definition question about an indexed lecture returns a link with `t=` within 20 s of the gold moment |
| RET-02 | P1 | Citations are built by code and checked | No reply contains a URL the model wrote; an unsupported citation is dropped |
| RET-03 | P1 | Retrieval works without embeddings | With `EMBEDDING_MODEL` unset, the same question still returns a cited segment |
| RET-04 | P0 | No video loads from outside | The page never embeds a player; the egress test sees no video host |
| DEV-01 | P1 | A dev-only MCP server drives the admin and eval API | Claude Code can create a profile, run an eval set and read the trace through it; the judged compose does not start it |

## Questions for the person

1. **Where is the NPTEL and YouTube transcript data?** None is on any branch. Timed captions or plain text decide the ingest path.
2. **Is a fast cascade with a reflex lane what you mean by "voice-to-voice"?** True speech-to-speech needs a GPU. A provider realtime model is possible as an off-by-default experiment, but it bypasses our checks.
3. **Should voice be in the judged image, or shown in the demo video only?** It depends on the STT spike and the 5 GB total.
4. **Is Indus's English good enough to teach in?** Our own demo calls it off-domain. A 20-sentence listening test by the team would settle it.
5. **Is one voice acceptable for every role, and can we choose one that does not read as a gender (T235)?** or do interviews need a second voice (which needs a voice sample we have rights to)?
6. **Is the picker for students or for the admin page only?**
7. **Has anyone confirmed the 5 GB rule in writing?** D003 and I-401 disagree.
8. **MCP inside the product, or dev-only?** I recommend dev-only (section 3.2).
9. **Can we ship NPTEL transcript text and derived timestamps** under NPTEL's terms?

## Sources

Repo: `docs/PS.md` §5, §6; on `origin/main`: D003, D011, D015, I-401, I-402, I-503, T008; LLM_v2 spec §2, §12, §15; on `origin/wbs/3.1-kb-ingest`: `docs/architecture/professor-conversation/05-speech.md`, `kb/src/kb/retrieval.py`; on `origin/wbs/6.1-integration`: `frontend/src/scenes/`, `professor/`; on `origin/wbs/6.2-voice-tts-demo`: `professor/voice-tts-demo/`; `docs/product/surfaces.md`, `scope.md`.

Voice: https://arxiv.org/abs/2509.17765 · https://kyutai.org/2025/05/22/unmute.html · https://github.com/kyutai-labs/unmute · https://github.com/kyutai-labs/pocket-tts · https://huggingface.co/Indus-Labs/indus-pocket-tts · https://arxiv.org/abs/2212.04356 · https://github.com/SYSTRAN/faster-whisper · https://huggingface.co/ai4bharat/IndicConformer · https://huggingface.co/Qwen/Qwen3-ASR-1.7B · https://huggingface.co/Surajgameramp/srota · https://github.com/snakers4/silero-vad · https://www.daily.co/blog/announcing-smart-turn-v3-with-cpu-inference-in-just-12ms/ · https://pypi.org/project/livekit-plugins-turn-detector · https://docs.pipecat.ai · https://huggingface.co/ai4bharat/indic-parler-tts · https://www.twig.so/blog/voice-ai-agents-latency-budget-800ms · https://elevenlabs.io/blog/voice-agent-latency-optimization · https://arxiv.org/abs/2507.18791 · https://arxiv.org/abs/2601.07153 · https://link.springer.com/content/pdf/10.1007/s10639-022-11255-6.pdf · https://9to5google.com/2022/05/17/google-interview-warmup/ · https://comptia.org/blog/ai-interview-tool-review

LiteLLM and models: https://docs.litellm.ai/docs/mcp · https://docs.litellm.ai/docs/completion/function_call · https://docs.litellm.ai/docs/completion/json_mode · https://docs.litellm.ai/docs/reasoning_content · https://docs.litellm.ai/docs/realtime · https://docs.litellm.ai/docs/text_to_speech · https://docs.litellm.ai/docs/completion/prompt_caching · https://docs.litellm.ai/docs/routing · https://docs.litellm.ai/docs/observability/langfuse_integration · https://docs.litellm.ai/blog/security-incident-oct-21-2026 · https://github.com/BerriAI/litellm/releases · https://axios.com/2026/07/09/ai-openai-gpt-release · https://the-decoder.com/openais-gpt-5-6-launches-thursday-after-a-delay-forced-by-the-u-s-government/ · https://developers.openai.com/cookbook/examples/gpt-5/gpt-5_new_params_and_tools · https://artificialanalysis.ai/articles/gpt-5-benchmarks-and-analysis · https://techcrunch.com/2025/08/12/chatgpts-model-picker-is-back-and-its-complicated/ · https://support.claude.com/en/articles/8664678-change-the-model-effort-and-extended-thinking-settings

Generative UI: https://www.heyclicky.com · https://arxiv.org/abs/2502.19400 · https://arxiv.org/abs/2510.01174 · https://arxiv.org/abs/2603.13251 · https://github.com/google/A2UI · https://github.com/vercel-labs/json-render · https://modelcontextprotocol.io/seps/1865-mcp-apps-interactive-user-interfaces-for-mcp · https://tldraw.dev/sdk-features/license-key · https://github.com/ManimCommunity/manim · https://dspace.library.uu.nl/bitstream/1874/423929/1/What_is_my_teacher_talking_about_Effects_of_displaying_the_teacher_s_gaze_and_mouse_cursor_cues_in_video_lectures_on_students_learning.pdf

Retrieval: https://www.anthropic.com/news/contextual-retrieval · https://arxiv.org/abs/2409.04701 · https://github.com/m-bain/whisperX · https://arxiv.org/abs/2406.19363 · https://arxiv.org/abs/2305.14627 · https://arxiv.org/abs/2107.09609 · https://arxiv.org/abs/2412.11056 · https://archive.nptel.ac.in/noc/noc_faq.html

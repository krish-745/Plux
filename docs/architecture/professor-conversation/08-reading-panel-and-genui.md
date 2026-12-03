# Part 8: the reading panel and generative UI

Split out of part 4 v2 on 2026-11-19 so each file stays loadable. Part 4 v2 holds the plan-change rules, the change log and putting a change back; this part holds the two features that open references and draw components in the Professor's replies, plus the check that GPT-5.x through OpenRouter can carry them. Evidence tags are defined in part 1; **[research]** marks a finding from this round's reading agents that they opened at the source.

## 8.1 The reading panel: opening a reference to study it

What exists [code]. Sources come from `prototype/api/sources.py` in one shape (`kind, label, course_code, exam, year, number, pages, url, licence, graph, recorded, from, doc_sha`); labels are built only from course code, exam, year, number and pages, never `documents.title`, which can name the institute. `rag.passages` returns `{id, text, note_id, graph, pages, rank, sources}` from `kg_notes` (`note_text`, `name`). A passage is a chunk of one note: `rag._chunks(note_text)` splits on blank lines into pieces of about `CHUNK_CHARS`, and the id is `"{note_id}#{chunk index}"`. The chunking is deterministic, so the id stays valid while the note text is unchanged; the `text` sent to the model may be cut short to fit the budget. The dock's `source-chip.tsx` opens a small dialog with the label and pages. Nothing serves a note's full text or a page image; page renders live outside Git and the image (`KB_WORK_DIR`).

**Decision PC-18. A citation opens a reading panel that shows the note's text with the cited passage highlighted, beside the conversation, with three study actions. Text only in v1.**

| Piece | Design |
| --- | --- |
| Entry | Every `[N1]` mark and source chip opens the panel on tap or click (never on hover only). On desktop, a hover shows the quoted line first |
| Layout | Desktop (1024 px and up): a right side panel, with the dock still open beside it. Smaller screens: a bottom sheet at half height that drags to full. Focus moves into the panel, Esc closes it, focus returns to the chip |
| Header | The `sources.py` label ("CS201 notes · p. 4"), the course code, and "From your course notes" |
| Body | The note's text from `kg_notes.note_text`, scrolled to the passage, with the cited span highlighted. Pages shown as a chip; no page image in v1 |
| Next and previous | When a reply cites several passages, arrows step through them in citation order |
| Actions | Ask about this · Explain it back · Practise this topic (below) |

Endpoint: `GET /api/students/{sid}/notes/{note_id}?chunk=<chunk index>` returns `{label, course_code, pages, text, spans: [{start, end}]}`. It enforces the same visible graphs `rag` uses for that student, returns `recorded: false` with "Source not recorded" when the label cannot be built, and never returns `doc_sha`, titles or paths. The span is found by re-running `rag._chunks(note_text)`, taking that chunk, and locating each of its paragraphs in `note_text` (the chunker strips and re-joins paragraphs, so the chunk itself is not a verbatim substring). If a paragraph is not found, or the chunk index is out of range because the note changed, the panel highlights nothing and opens at the note's top. The passage text is never paraphrased in the panel.

The three study actions follow retrieval practice and self-explanation, and none of them writes evidence:

- **Ask about this.** Opens an aside on the current thread (part 2 §2.4) with the passage pinned in V as `[N1]`. The student types the question.
- **Explain it back.** The student writes the idea in their own words. One wording call compares it to the passage against a short checklist the model drafts from the passage (BRD-13's method). It answers "You covered A and B; the passage also says C", showing the span for C. It is marked practice and never counts as proof.
- **Practise this topic.** Opens the existing practice screen for a skill that `covers` the note: the reverse of the lookup `retrieve.skill_materials` already does (`m.type = 'covers'`). When several skills cover it, use the one in this week's plan, else the first by id. Practice writes evidence the normal way, on that screen.

Why this shape: products that jump from a citation to its source passage (NotebookLM, Acrobat's assistant) make checking cheap, and per-claim links in a 2025 study (arXiv 2510.00361) led people to open sources faster [research]. Citations also raise trust when they are wrong (Ding et al., arXiv 2501.01303) [research], so the panel shows the exact span and never a summary of it.

Tests first: the endpoint refuses a note outside the student's graphs; the label never contains a document title (checked against `documents.title` for every note in the seed KB); the spans cover exactly the paragraphs of the cited chunk; Explain it back writes no evidence row; keyboard-only open, step and close work.

Note bodies can also name the institute. The panel shows the same text `rag` already sends to the model, so it adds no new path, but it puts more of a note on screen: run the anonymity term list over `kg_notes.note_text` once before the demo.

Later, once stream 3 serves page renders from inside compose: a page image tab beside the text, with the span's box drawn on it.

## 8.2 Generative UI with the Professor, and whether GPT-5.x can carry it

### 8.2.1 What the PRD already says

PROF-03 already lets a reply be "a small scene from the Board's component library". BRD-11 says the model writes a lesson as a scene from a fixed library. BRD-12 says every exercise's correct answer is computed by the component's own code, never taken on the model's word. So generative UI here means one thing: the model picks components from our catalogue and fills their props, and code checks and renders them. It never writes HTML or JavaScript. Research agrees for a small team with a design system and a fact check: a typed catalogue gives full design control, no code execution, and a natural validation point, and Google reports model-written interactive pages can take a minute or more to generate [research].

Two gaps first. The MVP dock has no scene renderer. The component lists disagree in three places (BRD-11 in `surfaces.md`, `genui-scenes.md`, and `scenes/types.ts` `KINDS` in the stream 1 app); stream 1 should settle one list before the dock renders any scene.

### 8.2.2 Ideas, in the order to try them

Each reply component is a JSON object `{"type": "<kind>", ...props}`, validated against a Pydantic model on the server before it reaches the client. Numbers, answers and plan facts come from code; the model supplies only choices and short wording that passes the fact check.

| # | Component | What the model decides | What code supplies | Fits |
| --- | --- | --- | --- | --- |
| 1 | Plan diff card | The one-line reason | The preview delta (part 4 §4.3) and the surprise rules that fired (part 4 §4.7.1) | Exists as `ChangeCard`; the model only words it |
| 2 | Compare the options | Which 3 to 4 rows matter for this student, and a one-line framing | `Buddy.options(sid)`: each option's cost and the evidence behind it, as the engine returns them (T4) | "Should I take option A or B?" |
| 3 | Reference card | Which passage to show | The reading panel data (§8.1) | Any cited answer |
| 4 | Prerequisite map | Which node to centre on and which 6 to 10 to show | Nodes and edges from the graph's prerequisite links, with states | "Why do I need X before Y?" |
| 5 | Worked-example stepper | The steps' wording, each with a passage id | Any numeric result, recomputed by the equation component (BRD-12) | "Show me how this is solved" |
| 6 | A Board scene in the dock | The component (tree, array, table, equation) and its starting values | The correct answer, computed by the component | "Show me where 7 goes" |
| 7 | This week at a glance | Which step to highlight and why | The week from the plan | "What's my week?" |

Ideas 1 to 3 need no new model ability and little new UI, so start there. 4 and 7 are views over data we have. 5 and 6 wait for the Board renderer from stream 1. A quiz where the model writes the answer key is ruled out by BRD-12; quizzes come from the question bank and the Board's components.

How the model emits them: a reply's `components` field, as a list of a discriminated union (`anyOf` over objects, each with a `type` literal). It is filled through the strict `response_format` of the wording call or through the `show` tool (part 4 §4.2). Server checks before render: the type is in the catalogue; every id (passage, course, node, version) exists in this turn's facts; every text prop passes `N.check` and the guilt-word check; counts are capped (at most 2 components per reply, 10 nodes, 6 steps). A failed component is dropped and the words remain. Fake mode returns fixed components so the UI can be built without a model.

### 8.2.3 Can GPT-5.x through OpenRouter carry this?

The brief: only GPT-5.x models, through OpenRouter, and every call goes through LiteLLM.

- **Structured output and tools.** OpenAI's model page for GPT-5.2 lists structured outputs, function calling, streaming and reasoning effort from none to xhigh, with a 400k context [research]. LiteLLM 1.109.1 lists `response_format`, `tools`, `tool_choice`, `parallel_tool_calls` and `reasoning_effort` as supported for the OpenRouter provider [pkg]. OpenRouter documents structured outputs as `response_format` with `json_schema` and `strict`, notes that support is per endpoint, and offers `provider.require_parameters: true` to route only to endpoints that support every parameter sent [research]. Whether LiteLLM forwards a `provider` object into the request body was read in the source but not run; test it with a mock transport in WP 0 before relying on it.
- **Schema limits** (OpenAI's structured outputs guide) [research]: the root must be an object, not `anyOf`; every field is required (optional means nullable); `additionalProperties: false` on every object; `anyOf` is allowed below the root; no `allOf`, `not`, `if`/`then`; at most 10 levels of nesting. The component union above fits: a root object with a `components` array whose items are an `anyOf` of flat objects.
- **Capability lookup: this needs a fix, verified on the pinned package.** The MVP pins `LITELLM_LOCAL_MODEL_COST_MAP=True` (`config.py`, `modeldoor/door.py`, compose, Dockerfile) so LiteLLM never downloads its price map. The bundled map has no `openrouter/` entries at all. With that setting, `litellm.supports_function_calling`, `supports_response_schema` and `get_model_info` return false or nothing for `openrouter/openai/gpt-5.x` ids, while the bare id (for example `gpt-5.4-mini`) reports tools, schema support and a 272k window [pkg, run on 1.109.1]. As written, PC-11 would switch the tool loop off and part 2's budget would fall back to an 8,192-token window. Fix: a new `modeldoor.capabilities(model)` that tries the configured id, then, for `openrouter/<vendor>/<name>`, the bare `<name>`; `LLM_CONTEXT_WINDOW` and a new `LLM_SUPPORTS_TOOLS` override both. It runs once at start and shows its answer in the admin view. Unit test: under the local map, `capabilities("openrouter/openai/gpt-5.4-mini")` reports tools and a 272,000 window.
- **Which tier for which job.** The PS allows one configured model (`LLM_MODEL`), so the plan does not route between models. Per-call `effort` (already in the door) does the work: low for wording, `onboard_fill`, components and the Explain-it-back check; medium for the tool loop and compaction. A mini-size GPT-5.x model is the right default for latency. Third-party measurement puts GPT-5 mini's first token at about 0.9 s with minimal reasoning [research, secondary source]. The full model is worth testing only if the proposal and component evals miss their bars.
- **Reliability.** No public benchmark measures UI-spec validity for these models. Measure our own in `evals/components/`: strict-schema pass rate, catalogue violations and fact-check rejections over 50 scripted turns; bar 98% valid, zero unknown ids rendered.

One drift to settle: `ops/insights/I-503` on main (line 181) records that `prototype/.env.example` sets `LLM_MODEL` to a GPT-6 model through OpenRouter as the tested default, while the brief says GPT-5.x only. The tech lead should settle which is current; nothing in this part depends on a specific id.

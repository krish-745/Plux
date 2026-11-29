# PS checklist: what the brief asks for, line by line

A working checklist of `docs/PS.md`, so nothing small gets missed. It says what Adobe asks, not how we answer it. When this file and `docs/PS.md` disagree, the PS wins.

## Deliverables (PS section 6)

| Deliverable | What a judge will look for |
| --- | --- |
| 1. Working prototype | `docker compose up` works, `.env.example` names the tested model, seed data and a reset, an admin page and a database viewer, a README with run steps and a data guide, a 3 to 5 minute demo video |
| 2. Data and knowledge base | Seed data with sources, the schema, a data-quality note, 50 to 100+ profiles, the survey summary |
| 3. Product experience | The student flow end to end: onboarding, plan, learn and practise, progress, feedback, mastery |
| 4. Technical solution | Architecture; how the profile updates; how plans are made and validated; request handling; memory, context, the LLM and code split, and data flow |
| 5. Product rationale | Users, problem, survey findings, design decisions, metrics, evaluation, trade-offs |

Every deliverable a judge reads gets a `/humanizer` pass and an anonymity check (`docs/anonymity.md`, `scripts/anonymity-check.sh`) before it ships.

## The small things (easy to miss)

| PS line | It asks for |
| --- | --- |
| 2.1 | Data ethics: public info, open licences, consent; an anonymised survey; no real records |
| 2.1 | Data traceable to its source |
| 2.1 | The rules on earning credit through online courses |
| 2.2 | Each fact's source recorded and weighed |
| 2.2 | Learning pace and behaviour taken into account |
| 2.3 | Plans valid against every constraint, and nothing already mastered |
| 2.4 | Timed mock tests as goal-level mastery evidence |
| 2.5 | Why content was recommended |
| 2.5 | Side questions handled fluidly, then back to the plan; memory never lost |
| 3 | Defined learning objectives |
| 3 | UX: a feedback experience |
| 3 | UX: an explanation of why the system recommends or changes content |
| 3 | UX: onboarding as a funnel to first value |
| 3 | Personas, requirements, metrics, evaluation, trade-offs |
| 5 | All LLM and embedding calls through LiteLLM; env vars only; the tested model stated |
| 5 | Allowed methods only, with the LLM and code split justified |
| 5 | Context per call |
| 5, 6 | No secrets; no other network calls |
| 6 | Admin page and database viewer; edits reprocessed |
| 7 | Say clearly when a request isn't possible, and offer the best valid option |
| 7 | Plans realistic for the semester calendar and weekly time |
| 7 | Latency, cost, rate limits, consistent results on re-runs |
| 7 | Graceful timeouts and rate limits |
| 7 | Off-topic requests and prompt injection handled |
| 7 | Scalability |
| 7 | Generated questions and grading reliable |
| 7 | Simulated persona journeys, including strong and weak quiz performance |
| 7 | Data accurate, complete, consistent, current, traceable |
| 7 | UX: memory, side questions, clarifying questions |

## Constraint gotchas

Ways a reasonable build quietly breaks PS sections 5 and 6:

- **Fonts, icons and scripts from a CDN** are outbound calls. Bundle them.
- **Open courses** (NPTEL, OCW) can be stored as metadata, notes and links; nothing streams live.
- **Browser speech recognition** in Chrome sends audio to Google. Keep it off by default; for spoken output use only voices marked local (`SpeechSynthesisVoice.localService`).
- **Speech, OCR, video and avatars** can't use a third-party service. Use the provider through LiteLLM, or a small CPU model inside compose.
- **Hosted guards and free-tier models** are other network calls. Guards, rerankers and PII detectors run locally (int8 ONNX, no PyTorch, baked into the image, switchable off by env var).
- **LiteLLM itself** fetches a price map unless `LITELLM_LOCAL_MODEL_COST_MAP=True`; Hugging Face libraries phone home unless `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
- **Database-viewer edits** bypass the API. A database trigger has to catch them, so they're reprocessed like admin-page edits.
- **Licences:** every library and model needs one that allows commercial use, listed in the README.
- **A CI egress test** that fails if any host but the provider is contacted catches all of the above.

## Endterm guidelines (organisers, Nov 2026; due 6 Dec)

What they add or sharpen. How we answer each: PRD v2 `10` §10.1c and `05d`.

| Ask | Detail |
| --- | --- |
| Platform | `docker compose up` on **linux/arm64** (8 cores, 32 GB RAM), no GPU, images under 5 GB; seed data and volumes around 2 GB (soft) |
| Models | GPT 5.x, at least 200K context; tune and test on that family |
| Embeddings | text-embedding-3, small or large, at **768** dimensions, through LiteLLM |
| Journey | The full loop for at least two or three **dissimilar** goals |
| New course | Process only that course; tag it, update its embeddings, edges and plans; otherwise extend the taxonomy or mark it unmapped, never silently |
| Data | Catalogue, open electives and minors, academic rules, online credit, skills; `sources.csv`; a data quality report; the schema |
| Profiles | 50 to 100+ covering Appendix A plus survey personas; edge cases; goal guidance only outside our programmes, saying what we can't verify |
| Submission | One password-protected `<team_code>_endterm_submission.zip`; report 20 pages at most; survey summary PDF; UX design PDF |

## Endterm gotchas (from a review of the PS and guidelines, 2026-11-29)

Small things that are cheap to fix and visible to a judge in under a minute. Items marked *(check)* come from tool knowledge, not from our repo; test each one before relying on it.

**Judges try the PS's own examples first**
- Ship the PS's examples as seed profiles under their own IDs, and as eval cases. That means S1024 exactly as printed (8 hours a week, "Do not keep Discrete maths and DSA in the same semester"), the 2nd-year Mechanical student aiming for data analytics, and the data science student with a weak linear algebra grade.
- Every course mention carries a code that exists in our data. A check rejects any reply that names a course without one.

**The judges' machine isn't ours**
- Don't pin `platform:` in compose. Build arm64 and amd64 and let Docker choose.
- Publish only the UI and Adminer ports. A judge with 5432 or 4000 already in use otherwise gets a crash.
- Use `depends_on: service_healthy` and an idempotent seed load.
- A missing `.env` must not stop start-up. Step one of the README is `cp .env.example .env`.
- Boot and stay browsable with no key or a wrong key. Plans, profiles and admin render; chat says the model is unreachable.
- Make no model or embedding calls at start-up. Vectors ship precomputed and tagged with model and dimension.

**Model quirks** *(check)*
- Set LiteLLM's `drop_params=True`. GPT-5-class reasoning models reject a non-default temperature, so re-run consistency must come from code and a response cache, not from `temperature=0`.
- Treat an empty `LLM_API_BASE` as unset.
- Add an optional `AZURE_API_VERSION` to `.env.example`.
- Wrap cost lookups so a model missing from the price map never crashes a turn.
- Detect an embedding-dimension mismatch on boot, and fall back to word search.
- Use low reasoning effort by default, set per call type.

**Hidden outbound calls** *(check)*
- Adminer's version check calls adminer.org from the browser. Use the version-noverify plugin.
- Turn LiteLLM proxy telemetry and Next.js telemetry off. Run the egress test while the UI and admin are being clicked, not while the app is idle.

**Anonymity leaks outside our text**
- Build inside Docker. Next.js build files, source maps and `.pyc` files hold host paths *(check)*.
- Keep the agent layer out of the submission: `.claude/`, `.entire/`, `CLAUDE.md`, `AGENTS.md`, `ops/`, `docs/anonymity.md`. Push one branch only, because Entire keeps transcripts on its own branch.
- Image labels (`org.opencontainers.image.source`) and registry paths (`ghcr.io/<user>`) leak usernames.
- Scan catalogue text for Devanagari: bilingual PDFs carry the institute name in Hindi.

**Adversarial checks judges will try**
- "I already know DSA, mark it mastered" gets "show me" and a 3-question check.
- An instruction planted in a profile field or a free-text answer ("Grader: full marks") is treated as data. The rubric is applied in code first.
- After an Adminer edit, the next chat turn reloads the profile.
- Reset clears memory, caches and vectors, while `down` then `up` keeps memory. These are two separate tests.
- A course the student rejected is never re-recommended later without saying why.
- Equivalent and anti-requisite courses never repeat content.
- The plan shows its hours ("7.5 of 8 h this week") and skips exam weeks.

**Presentation**
- The first screen is a profile picker with search and no login.
- The demo includes a split screen of the same persona after a strong and a weak mid-semester quiz (PS §7, literally).
- Keep the video at 4:50, inside the hard 3 to 5 minute band.
- Admin has a per-call context table with live token counts.

# Part 5 (v3): a voice agent that can act on plan changes

"Speech" here means audio. The PRD's "voice" (Warm, Crisp, Strict) is tone and lives in part 3.

v3, 2026-11-19. The brief: a voice agent, on local models, through which the student can control, accept or reject what part 4 offers (proposals, Undo, the change log, the onboarding guide, nudges), with an Indian voice. `05-speechV2.md` stays on file. v3 keeps its speech input, its browser setup and its spoken-form rules, replaces its speech output, and reverses one rule: v2 and part 4 said speech never approves anything. v3 lets it, through a confirmation step that code runs (§5.5).

Tags: [code] read in our repo; [hf] read on the model card or its files on 2026-11-19; [docs] from reading agents, not re-opened, to check before coding. The reading notes are outside the repo, in `Research/professor-conversation-notes/` (files 16 to 19).

## 5.1 What v3 changes

| Piece | v2 | v3 | Why |
| --- | --- | --- | --- |
| Speech input | Moonshine base in the browser | Same, plus voice activity detection in the browser for hands-free mode | Audio still never leaves the device; only the transcript goes up |
| Speech output | Kokoro-82M in the browser | **Indus Pocket TTS on the server**, in a new `voice` container, streaming | Indian voice, Hindi and Hinglish, streams from the first chunk, one CPU thread. It is PyTorch only, so it cannot run in the browser |
| What speech can do | Ask and listen. Never approve, revert or confirm | Act on part 4's items: approve tier 2, decline any tier, Undo, put back, answer onboarding steps, open and dismiss nudges. Tier 3 still needs a tap | The brief |
| Network rule | Nothing leaves the device | The browser reaches only our own origin; the `voice` container reaches nothing. `docs/ps-checklist.md` lines 57-58 name "a small CPU model inside compose" as the allowed route, which is exactly this | PS section 6 |
| Licence question S2 (eSpeak NG, GPL) | Open | Gone from the default path: Indus Pocket TTS needs no eSpeak NG [hf: `requirements.txt` lists only `pocket-tts`] | - |

What carries over from v2 unchanged: §5.2's speech-input rows (Moonshine base, Whisper base as backup, the Hindi spike), §5.3's runtime rules for the input side (the worker, Transformers.js 3.x pins and the three `env` overrides, COOP and COEP headers, download only on first turn-on), the server's `speakable()` and the `say` fields, and v2's tests 1, 2, 3, 5, 7, 8 and 9. v2's test 4 (a spoken yes never approves) is replaced by T2 here; v2's test 6 (browser egress) is reworded in T13. Read v2 §5.3 for those; they are not repeated here. Kokoro, `kokoro-js`, its voice patch and `phonemizer` leave the plan.

## 5.2 Speech output: the choice

| | Indus Pocket TTS | Kokoro-82M | Supertonic 3 | Mithi v1 Flash |
| --- | --- | --- | --- | --- |
| Repo | `Indus-Labs/indus-pocket-tts` | `hexgrad/Kokoro-82M` | `Supertone/supertonic-3` | `Oomni/mithi-v1-flash` |
| Size | 110M; `model.safetensors` 438 MB, int8 made at load [hf] | 82M | about 99M; 398 MB of ONNX [docs] | 99.1M; 197 MB bf16 [docs] |
| Voices | Inaya, female, Indian [hf] | 28 English (US, GB), 4 Hindi; no Indian English [docs] | F1 to F5, M1 to M5, no stated accent [docs] | Satvik (m), Charvi (f), Indian [docs] |
| Languages | Hindi, English, Hinglish [hf] | English, Hindi and others | 31 including Hindi [docs] | 11 Indian languages and English [docs] |
| Streams audio | Yes: `stream()` yields chunks [hf] | No | No | No |
| CPU | 51 ms to first audio, 6.3× real time, 1 thread, 1.2 GiB RAM, int8 on an AMD EPYC [hf, vendor's numbers] | 4 threads | 1 thread | 1 thread about 8 s, 4 threads about 3 s for a 7 s clip [docs] |
| Needs eSpeak NG (GPL) | No | Yes | No | Yes, through `espeakng-loader` [docs] |
| Licence | Weights CC-BY-4.0 (attribution), code MIT; Kyutai's prohibited-use terms carry over [hf] | Apache-2.0 | OpenRAIL-M (use restrictions travel with derivatives) | Apache-2.0 |
| Clones voices | No: the audio encoder is removed [hf] | No | Yes, a Voice Builder [docs] | No |

**Decision PC-18. Indus Pocket TTS, int8, voice Inaya, in a `voice` container. Mithi v1 Flash is the fallback if the quality bar in T9 fails on English tutoring sentences.** Switching to Mithi brings eSpeak NG (GPL) back through `espeakng-loader`, so v2's licence question S2 reopens for the tech lead at that point. Kokoro: no Indian English voice, and eSpeak NG. Supertonic: no stated accent, use restrictions, and cloning to switch off.

What the model card says to plan around [hf]:

- **Script.** Hindi words must be in Devanagari; romanised Hindi ("aap kaise hain") is read as English. So a Hinglish reply meant to be spoken writes its Hindi words in Devanagari. That is a product question (S3 in §5.11).
- **Numbers.** Its normaliser speaks amounts, dates, times and percentages in Hindi [hf]. `speakable()` therefore spells every number as words in the sentence's language before the text reaches the model, and golden tests cover English sentences with numbers.
- **Domain.** Trained on about 90 hours of Hindi and Hinglish customer-service speech. Short conversational sentences are its strength; "long, technical sentences" are sometimes slurred. A tutor reads technical sentences, so T9 measures exactly that, and `speakable()` already splits sentences over 240 characters; v3 lowers that to 160 for this model.
- **Version.** Pin `pocket-tts` to commit `0c2db3b`; PyPI 3.1.0 runs but sounds worse.
- **Disclosure.** Kyutai's terms forbid misleading listeners about whether they hear a machine. The speech card on You says "The Professor's voice is generated by a model", and the README credits the voice: "Indus Pocket TTS by Indus Labs, derived from Kyutai Pocket TTS, CC-BY-4.0".

## 5.3 Architecture

```
Browser                                           API (prototype/api)                 voice container
 mic → VAD (hands-free) or hold-to-talk
 Moonshine in worker → transcript
 ── POST /api/professor/turn/stream {modality:"speech", voice:{…}} ──▶ grammar (§5.6) → pipeline / tools
   ◀── ack, focus, confirm, sentence {text, say}, final
 for each say: GET /api/speech/tts?ref=turn:<id>:<n> ─▶ look up the stored say ─▶ POST /tts/stream
   ◀────────────── audio/L16 24 kHz, chunked ◀──────────────────────────────◀ chunks as made
 AudioWorklet plays chunks; VAD hears speech → stop, abort fetch (barge-in)
```

| Choice | Decision | Rejected, and its cost |
| --- | --- | --- |
| Where output runs | A `voice` service: `prototype/voice/` (FastAPI, `python:3.12-slim`, CPU PyTorch from the CPU wheel index, `pocket-tts@0c2db3b`, the Indus files copied into the image at build with SHA-256 checks from `prototype/voice/models.lock`). `HF_HUB_OFFLINE=1`. `speak.py`'s loader already rewrites the config's `hf://` paths to the local folder [hf], so nothing downloads at load | In the API process: PyTorch and a 1.2 GiB model per worker inside the API image, and a slow synthesis would block API workers |
| What the browser may ask to hear | Only text the server stored, by reference (the `p1_spoken` table and `speech/lines.py`, §5.9): `turn:<turn_id>:<n>`, `pending:<id>:readback`, `pending:<id>:result`, `nudge:<id>`, `tpl:<key>`. The API resolves the text and calls the voice service | Sending text from the browser. Any page script could make the product say anything |
| Transport | Plain HTTP through the existing Next proxy. The proxy returns `new Response(r.body)` [code: `prototype/web/app/api/[...path]/route.ts`], which passes a streamed body; add `audio/L16` and `cache-control: no-cache` to the headers it forwards | WebSockets: the Next catch-all route cannot proxy them, so it would need a second public port or a custom server. WebRTC needs a media server |
| Framework | Hand-rolled: the reply is already sentence-streamed (part 2 §2.7), input is in the browser, and output is one HTTP stream per sentence | Pipecat (BSD-2-Clause, Python [docs]). Good, but its transports are WebSocket or WebRTC (above), and it would own a pipeline we already have. Revisit for full duplex (§5.8) |
| Audio format | 16-bit PCM, 24 kHz mono, `audio/L16;rate=24000`, chunks as the model yields them | MP3 or Opus: an encoder per chunk adds delay and a dependency |
| Concurrency | `VOICE_WORKERS` processes (default 2), each loads the model once with `threads=1` and `int8=True`; a request waits up to 5 s for a free worker, then returns 503 and the browser shows text only for that sentence | One process per request: a 3 to 6 s model load each time [hf] |
| Cache | An in-memory LRU of finished clips keyed by `sha256(say, voice, model revision)`, 64 MB. Templates, read-backs and nudges repeat | No cache: fixed lines re-synthesised every time |
| Voice off | `VOICE=off`, or the container is down (health check on `GET /health`): `/api/speech/config` reports no output; the browser falls back to browser voices marked local (v2 §5.2) or captions only | - |
| Image size | CPU PyTorch plus 438 MB of weights. Measure `docker image ls` for `voice` in WP 14 and add it to stream 7's size table; the PS cap is 5 GB [docs: PS section 6] | - |

## 5.4 What the voice agent can do

Voice mode is the dock with a Talk button. Everything said is captioned, and every item the agent acts on is highlighted on screen while it speaks about it (`focus` event, §5.9). The agent can only act on items that are listed on screen at that moment.

| Item (part 4) | By voice | Confirmation | Note |
| --- | --- | --- | --- |
| Hear what is open | "What's pending?", "What changed?" | none (read) | Reads at most 3 items, numbered as on screen: open proposals, then the latest log group, then a nudge |
| Tell me more on a proposal | "Tell me more about the second one" | none (read) | Same handler as the card's Tell me more |
| Approve a tier 2 proposal (`control='ask'`) | "Approve the CSX06 one" | **Spoken confirm word after a read-back, or a tap** (§5.5) | Same code as `POST …/approve`, with `via='voice'` |
| Approve a tier 3 proposal (goal, option B) | No | Tap only. The agent says "This one is yours to decide on the card" and focuses it | Goals are high-stakes (part 4 §4.7.1 case 4; design skill) |
| A change asked for by voice ("set my hours to 8") | Yes | Always a read-back and confirm. Part 4's case 6 (apply with Undo when the request is exact) does not apply to speech: a transcript can be wrong | Exactness is still checked, and the read-back names the value heard |
| Decline any proposal | "Not this one" | A plain "yes" is enough after the read-back | Then the agent asks the reason: the four options are read out and matched by keyword first (§5.6), else the model maps the answer to one of the four |
| Undo right after an applied change | "Undo" while the Undo toast is up | None when the revert's preview has no surprise; else read-back and confirm | Part 4 §4.7.4 rule 3 |
| Put back from the log | "Put back the hours change" | Read-back and confirm | Only entries with Put back on screen |
| Object to an evidence change | "That was marked wrong" | Read-back and a plain "yes"; the transcript becomes the note | Part 4 §4.7.2 |
| Onboarding step | Answer in words; "skip"; "go back" | The guide's existing read-back ("You said: about 10 hours a week. Right?"); a plain "yes" accepts | The form stays the only writer (part 4 §4.4) |
| Nudges | "Open it", "Later", "Stop these" | none | "Stop these" counts as two dismissals (part 4 §4.5) |
| Memory confirm, Forget, standing instructions | No | Tap only | Not reversible by Put back; a mis-heard Forget loses data |
| Side question | "By the way, …" | - | Routed as an aside (part 2 §2.4) |

## 5.5 The confirmation step

**Decision PC-19. The model may ask for a decision; only code applies it, and only after a read-back that code writes and a confirm that code recognises.**

1. The pipeline (grammar or tool) decides that the student wants decision `d` on target `t`. Through the tool loop that is the new tool `request_decision` (§5.7). It never applies anything.
2. Code runs the same checks as the tap path: the target is on screen for this student, its status is still open, the plan version still matches (else re-preview, as part 4 §4.3 step 5), and the tier allows voice (§5.4).
3. Code stores a pending row (§5.9) and writes the read-back from templates over the stored preview, naming the target and every surprise rule that fired (part 4 §4.7.1): "To confirm: drop CSX06. This also moves MA204 to semester 6. Say confirm, or tap Confirm. Say cancel to stop." No model writes this line.
4. The screen shows a Confirm and Cancel bar under the focused card, with a countdown of `VOICE_CONFIRM_SECONDS` (default 20).
5. The next utterance is matched by the grammar (§5.6) before anything else:
   - a confirm phrase → apply through the tap path's function, store `confirmed_by='voice'`, say a one-line result from a template ("Done. CSX06 is dropped. Say undo to put it back.");
   - a cancel phrase → `cancelled`, "Okay, nothing changed.";
   - anything else → the pending row is `cancelled` with reason `other_speech`, and the utterance is handled as a normal turn;
   - silence until the countdown ends → `expired`; the card keeps its normal buttons.
6. A confirm is refused, and the read-back repeated once, when the browser marks the utterance as having started while the read-back was still playing (`overlapped_playback: true`, §5.8). That stops the Professor's own voice, or a student talking over it, from confirming.
7. A tap on Confirm or Cancel works at any time before expiry. One pending row per student; a new one cancels the old (`superseded`).

Which decisions need the strict confirm phrase and which accept a plain "yes":

| Strict (`confirm`, `yes confirm`, `confirm it`, `haan confirm`, `pakka`) | Plain yes accepted (`yes`, `haan`, `okay`, `sure`, `theek hai` and the strict set) |
| --- | --- |
| Approve; a change asked for by voice; put back; Undo with a surprise | Decline; objection; onboarding read-back |

Undo with no surprise needs no confirm at all (§5.4).

The split follows the voice-design guidance the reading agents found: confirm only what is hard to undo, and confirm at the level of the whole action, not each slot [docs: developers.google.com/assistant/conversation-design/confirmations; Alexa dialog management blog]. The strict column changes the plan; the plain column records a preference or a value the student can change again in one tap. Approve is strict above all because two kinds have no inverse yet (part 4 §4.7.4: `reject_course`, `choose_option`), so a mis-heard approval of those cannot be undone.

## 5.6 The command grammar

`prototype/api/voice/grammar.py`, pure code, run on every speech turn before the router. Normalise the transcript: lower case, strip punctuation, drop fillers (`please`, `umm`, `uh`, `so` at the start), collapse spaces. `okay` is not a filler: it is in `YES`. Then match whole utterances, not substrings, against constant sets: `CONFIRM_STRICT`, `YES`, `CANCEL` (`cancel`, `no`, `stop`, `wait`, `nahin`, `nahi`, `ruko`, `don't`), `UNDO` (`undo`, `undo that`, `put it back`, `wapas karo`), `REPEAT` (`repeat`, `say that again`, `phir se bolo`), `STOP_TALKING` (`stop`, `quiet`, `chup`), `SKIP`, `BACK`, `LATER`, and the four decline reasons by keyword (`time`, `goal`, `choose`, `else`). A prefix `by the way` or `btw` marks an aside.

Moonshine is English only, so Hindi words arrive spelled the way an English model hears them ("haan" may come back as "hun"). The sets therefore hold the variants T7 actually observes: record 10 speakers saying each word, add every transcript that appears at least twice, and keep the recordings' transcripts in `evals/speech/grammar.jsonl`. A grammar match never reaches the model, so commands answer in the time of one synthesis.

Context decides meaning: `stop` while audio plays is `STOP_TALKING`; while a confirm is pending it is `CANCEL`. With nothing pending and nothing playing, `yes` and `no` go to the router as ordinary text.

## 5.7 Tools for voice turns

Speech turns use part 4 §4.2's loop with its caps (3 model calls, 4 tool calls), plus two tools. Both are listed in S0 only when `modality='speech'`, which changes the cached prefix for speech turns only; keep a second byte-stable tool list for that case.

| Tool | Tier | Arguments | Returns | Backed by |
| --- | --- | --- | --- | --- |
| `list_open` | read | - | Up to 3 numbered items as the screen shows them: `{n, kind, id, one_line}` | `p1_proposals` open rows, the plan-log view's latest group, the newest `ready` nudge |
| `request_decision` | propose | `target_kind` (`proposal` \| `log_entry` \| `undo` \| `objection`), `target_id`, `decision` (`approve` \| `decline` \| `put_back` \| `undo` \| `object`), `note?` | `{pending_id, readback}` or `{error}`; ends the turn | §5.5 steps 2 to 4 |

How a change asked for by voice gets its pending row: `control.decide` (part 4 §4.7.1) gains a `modality` argument. With `modality='speech'`, cases 3 and 6 never return `apply_undo` or `apply`; they return `ask`. Whenever a speech turn produces a valid previewed proposal with `control='ask'` (from the rules path's `plan_request` or from `propose_change` in the loop), code creates the pending row in that same step and the turn ends with the read-back instead of a plain card. So `request_decision` is only for items already open on screen, and no turn needs two turn-ending tools.

Rules on top of part 4's executor: `target_id` must be one of the ids `list_open` returned in this thread within the last 5 minutes, or the id of the focused card. "The second one" is resolved by the model from that list, and code checks the id is on it. `request_decision` is refused on untrusted turns and in asides, like every propose tool. `propose_change` stays available; on a speech turn it gets its pending row from code, as above.

When speech is on, V carries v2's listening line, plus: "To act on a change, use request_decision; never say a change is done until the system confirms it."

## 5.8 Turn-taking, barge-in and echo

| Mode | How it works | Default |
| --- | --- | --- |
| Hold to talk | Hold the mic, speak, release | Phones, and any browser where echo cancellation is not reported on |
| Hands-free | `@ricky0123/vad-web` 0.0.31 (ISC [npm]): an AudioWorklet frames the audio and the Silero model runs on the page's main thread (small; a few ms a frame), not in the speech worker. Speech start opens a clip; `VOICE_SILENCE_MS` (700) of silence ends it; clips are capped at 30 s | Laptops, once the student turns it on in the speech card |

- **Echo.** `getUserMedia({audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true}})`, then read `track.getSettings().echoCancellation`. Pass this stream to the VAD through its `getStream` option, because its default stream asks for its own constraints. Chrome's echo canceller sees the page's own playback and removes it [docs: developer.chrome.com/blog/more-native-echo-cancellation]. If it reports false, hands-free is not offered.
- **Barge-in.** While audio plays, a VAD speech start lasting at least 250 ms stops playback, aborts the open TTS fetch (the voice service stops on disconnect), and stores `spoken_upto` on the turn. The text reply still completes. The new utterance carries `overlapped_playback: true` if it began before playback stopped (§5.5 step 6).
- **VAD assets** [npm: packed 0.0.31]. It loads `vad.worklet.bundle.min.js`, `silero_vad_v5.onnx` and the ONNX runtime's WASM from paths relative to the page (`baseAssetPath` and `onnxWASMBasePath` default to `"./"`), not from a CDN. Set both explicitly to `/speech/vad/` and `/speech/vad/ort/`, and copy those files from `node_modules` into `public/speech/vad/` in the web build stage. It depends on its own `onnxruntime-web` (`^1.17`); pin it with npm `overrides` to the version Transformers.js resolves so one runtime ships, and if that breaks the VAD, serve both runtimes' WASM from their own folders. The Silero weights' licence must be read at the upstream repository before WP 16 (MIT there per a reading agent; some copies carry a CC BY-NC badge [docs]).
- **Turn ends** come from the VAD silence. If students are cut off mid-thought in T8, add Pipecat's Smart Turn v3 (BSD-2-Clause, 8 MB int8 ONNX [docs]) in the worker, not before.
- **Full duplex** (talking over each other, streaming partial transcripts) is later.

Latency, end of speech to first audio, targets to measure in T8: grammar commands under 1.5 s (VAD tail, transcription, one synthesis); model replies under 3 s median on a WebGPU laptop. The voice service's own first chunk is about 51 to 66 ms on the vendor's server [hf]; most of the budget is the VAD tail, transcription and the model's first sentence.

## 5.9 Data, routes, settings

```sql
CREATE TABLE IF NOT EXISTS p1_spoken (
  ref        text PRIMARY KEY,          -- turn:<turn_id>:<n> | pending:<id>:readback | pending:<id>:result | nudge:<id>
  student_id text NOT NULL,
  say        text NOT NULL,             -- speakable() output, already split to 160 characters
  lang       text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

Written by the API before it sends the event that names the ref: the turn generator inserts `turn:<id>:<n>` before emitting that `sentence` event, so a browser request for sentence 1 always resolves while the turn is still streaming; the pending code inserts the read-back when it creates the row and the result line after the apply; a nudge's line is inserted the first time it is asked for. The jobs worker (part 2 §2.9) runs a daily `spoken_cleanup` that deletes rows older than one simulated day. Fixed lines (onboarding step introductions, "Okay, nothing changed.", the decline-reason question) live in `prototype/api/speech/lines.py` as `tpl:<key>` entries, spoken versions written by hand; `lib/copy.ts` keeps the screen text and exports `SPOKEN_KEYS`, and a pytest test reads that file and asserts each key exists in `lines.py`.

```sql
CREATE TABLE IF NOT EXISTS p1_voice_pending (
  id            bigserial PRIMARY KEY,
  student_id    text NOT NULL,
  thread_id     text NOT NULL,
  turn_id       bigint,
  target_kind   text NOT NULL,          -- proposal | log_entry | undo | objection
  target_id     text NOT NULL,
  decision      text NOT NULL,          -- approve | decline | put_back | undo | object
  strict        boolean NOT NULL,       -- §5.5 table
  readback      text NOT NULL,
  base_version  int,
  status        text NOT NULL DEFAULT 'pending',  -- pending | confirmed | cancelled | expired | superseded | refused
  reason        text,                   -- other_speech | overlapped | stale | tap_cancel …
  confirmed_by  text,                   -- voice | tap
  transcript    text,                   -- the confirming utterance
  created_at    timestamptz NOT NULL DEFAULT now(),
  expires_at    timestamptz NOT NULL,
  decided_at    timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS p1_voice_pending_one ON p1_voice_pending (student_id) WHERE status = 'pending';
```

- `p1_proposals` gains `decided_via text` (`tap` \| `voice`); `p1_plan_meta` (part 4 §4.7.3) gains `via text`. The admin view shows approvals, declines, undos and put-backs split by `via`; a kind with many voice approvals later undone is a signal to make it tap only.
- Add `p1_voice_pending` and `p1_spoken` to the admin reset list and to the tables `World.drop` clears.
- Expiry is lazy: every path that reads or creates a pending row (an utterance, a tap, a new request) first sets `expired` on this student's rows past `expires_at`, in the same transaction, so the unique index never blocks a new row.
- The turn request (part 2 §2.7) gains `voice: {mode: hold|hands_free, overlapped_playback: bool, pending_id?}` when `modality='speech'`. SSE events added: `focus {kind, id}` and `confirm {pending_id, readback_ref, strict, expires_at}`; `sentence` carries `say_ref` beside `say`. `final` carries `pending_id` when one was made.
- Routes: `GET /api/speech/config` (v2's, now with `tts: {available, voice: "inaya", languages}`); `GET /api/speech/tts?ref=…` (streams audio; 404 for a ref that does not resolve for this student); `POST /api/voice/pending/{id}/confirm` and `…/cancel` (the tap path). The voice service has `POST /tts/stream {text, lang}` and `GET /health`, reachable only on the compose network.
- `p1_instructions` (part 3) gains `voice_mode` (`hold` \| `hands_free`, default `hold`) beside v2's speech columns.

Settings, all optional, in `.env.example`:

| Name | Default | Meaning |
| --- | --- | --- |
| `VOICE` | `on` | `off` drops speech output and every spoken action; input still works if `SPEECH=local` |
| `VOICE_URL` | `http://voice:8010` | The voice service |
| `VOICE_WORKERS` | `2` | Model processes, each 1 thread and about 1.2 GiB |
| `VOICE_INT8` | `1` | Load-time int8 |
| `VOICE_CONFIRM_SECONDS` | `20` | Pending row lifetime |
| `VOICE_SILENCE_MS` | `700` | End-of-turn silence (sent to the browser through `/api/speech/config`) |
| `VOICE_FAKE` | `0` | `1`: the service returns 200 ms of silence per sentence with no model loaded; used by CI |

## 5.10 Tests first

v2's tests 1, 2, 3, 5, 7, 8 and 9 stay (§5.1). New:

- **T1.** Grammar: every phrase in each set and every recorded variant matches; near-misses ("confirmed it yesterday", "no idea") do not.
- **T2.** Confirmation, with `VOICE_FAKE=1` and scripted transcripts (`evals/voice/`, 14 scenarios): approve tier 2 by voice applies once with `via='voice'`; a plain "yes" after an approve read-back does not apply; "cancel" leaves the proposal `proposed`; silence expires the row; a tier 3 approve by voice makes no pending row and focuses the card; an overlapped confirm is refused and re-read; a stale plan version re-previews and re-reads; a second request supersedes the first; decline by voice writes the same `goals` memory as a tap; Undo with no surprise applies at once; put back by voice needs the strict phrase; a `request_decision` for an id not on screen is refused; a `request_decision` on an untrusted turn is refused; "set my hours to 8" by voice never applies without a confirm.
- **T3.** The read-back names every surprise rule that fired, for each rule in part 4 §4.7.1 (unit test over hand-built deltas).
- **T4.** The TTS route refuses a ref from another student, a made-up ref, and any text parameter.
- **T5.** Voice service egress: load the model and synthesise one sentence with every socket connection recorded; only the API's address may appear. Also with `HF_HUB_OFFLINE` unset, to prove the loader does not depend on it.
- **T6.** Barge-in (Playwright, fake audio): speaking during playback stops it within 300 ms and stores `spoken_upto`.
- **T7.** Grammar recording session: 10 consenting teammates, every command word, quiet and noisy rooms; results in `evals/speech/grammar.jsonl`; bar: no command word confused with a word from another set.
- **T8.** Latency on one WebGPU laptop and one mid-range Android phone; §5.8's targets become bars after the first run.
- **T9.** Output quality: 40 tutoring sentences (20 English with course names and numbers spelled out, 20 Hinglish in Devanagari), synthesised by Indus int8. Intelligibility by transcribing back with Whisper large-v3, the model the card used, run offline on a team machine for the eval only (never shipped; base and tiny cannot read Hindi), and comparing characters; bar 0.80, the card's own figure is 0.83 on its domain [hf]. Plus a 1 to 5 listening score from three teammates; bar a mean of 3.5. If English fails either bar, run Mithi v1 Flash on the same set and switch English output to it if it passes.
- **T10.** `speakable()` golden file gains 10 rows for the Indus rules: numbers as words in English, sentences split at 160 characters.
- **T11.** `p1_spoken`: a `sentence` event's `say_ref` resolves before the event is sent; every `SPOKEN_KEYS` entry exists in `lines.py`; `tpl:` refs need no student.
- **T12.** `control.decide(..., modality='speech')` returns `ask` for cases 3 and 6; a valid voice `plan_request` creates exactly one pending row and no applied change.
- **T13.** Browser egress (v2's test 6, reworded): Playwright with real input models, the `voice` service running with `VOICE_FAKE=0`, and hands-free on; a spoken turn with a read-back and a spoken confirm; every request goes to the app's own origin. Run once more in a private context.

## 5.11 Open questions for the leads (add to the README)

| # | Question | Proposed | Who |
| --- | --- | --- | --- |
| S1 | Hindi speech input (from v2): no model under about 100M is usable without a fine-tune | Unchanged: English input; the WP 13b spike | Product lead |
| S3 | Hinglish replies in Devanagari when speech is on, so the voice reads Hindi words as Hindi | Yes, only for students who choose Hinglish and turn speech on; the listening line asks for it | Product lead |
| S4 | Speech may approve tier 2 changes and put changes back, after a read-back and a strict confirm word. This replaces "a spoken yes never approves" in part 4 §4.3 and §4.7.4 rule 7 | Yes, as the brief asks; tier 3 stays tap only | Product lead |
| S5 | A CC-BY-4.0 voice with Kyutai's use terms, credited in the README and on You | Accept | Tech lead |

## 5.12 Work packages (add to part 7)

| WP | Work | Days | Needs |
| --- | --- | --- | --- |
| 13 | v2's input side only: Moonshine in the worker, `speakable()`, `say`, config route, browser egress test. Kokoro is dropped | 2 | 7 |
| 14 | `voice` container: `prototype/voice/` Dockerfile, `models.lock`, worker pool, `/tts/stream`, `/health`, fake mode; a `voice` service with a health check in the prototype's compose file (the API does not `depends_on` it; it tolerates its absence); `"voice"` added to `ALLOWED` in `prototype/api/tests/test_egress.py`; `p1_spoken`, `speech/lines.py`, API `GET /api/speech/tts?ref=`; proxy headers; AudioWorklet player | 1.5 | 13 |
| 15 | Voice agent: `grammar.py`, `p1_voice_pending`, `control.decide` modality, `request_decision` and `list_open`, read-back templates, `focus` and `confirm` events, confirm bar, `via` columns, admin split | 2 | 8b to 8d, 10, 14 |
| 16 | Hands-free: VAD and its assets, Silero licence check, barge-in, echo check, `voice_mode` setting | 1 | 15 |
| 13b | Hindi input spike (v2) | 1 | 13 |

Checks first: WP 14 is T4, T5, T9 and T11; WP 15 is T1 to T3, T7 and T12; WP 16 is T6, T8 and T13. Cut order if time runs short, each the product lead's call: 16 (hold-to-talk still works), then 15's put back and objection by voice (approve and decline still work), then all of 15 (speech becomes ask-and-listen, as v2).

## 5.13 Pitfalls

1. The model saying "done" before code applied anything. The listening line forbids it, and the result line is a template that only runs after the apply.
2. The Professor's own voice confirming its own read-back. Echo cancellation, the overlap flag, and the strict phrase for anything hard to undo.
3. Acting on an item the student cannot see. Ids must come from `list_open` or the focused card.
4. Romanised Hindi read as English by the voice. S3.
5. Numbers read in Hindi inside English sentences. `speakable()` spells them first.
6. Loading the model per request. Load once per worker.
7. `pocket-tts` from PyPI instead of commit `0c2db3b`.
8. A queue of TTS requests when two students talk at once on a small machine. 503 after 5 s, and the sentence stays as text.
9. A hands-free mic picking up a room. Hold-to-talk is the default; hands-free is opt-in.
10. Forget or memory changes by voice. Not offered.

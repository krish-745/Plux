# Part 5 (v2): speech in and out, on the student's device

> Partly superseded by `05-speechV3.md` (2026-11-19): v3 keeps this file's speech input and browser setup, replaces Kokoro output with a server-side Indus Pocket TTS voice, and lets speech act on plan changes through a confirm step. Read v3 first.

"Speech" here means audio. The PRD's "voice" (Warm, Crisp, Strict) is tone and lives in part 3.

v2, 2026-11-19. The team decided that speech runs on small local models of about 100M parameters, in the browser. v1 weighed Sarvam, the configured provider and a server-side model; that comparison is in this file's Git history and no longer applies.

Tags: [code] read in our repo; [npm] read from the npm registry or the packed package source on 2026-11-19; [docs] from reading agents, not re-opened, to check before coding.

## 5.1 What the decision settles, and what it leaves open

Settled:

- **Within the network rule, once three library defaults are overridden.** PS section 6 allows no outbound call except the configured model provider. Weights and the ONNX runtime are served by our own web container, and inference runs in the student's browser. Nothing leaves the device, and no speech call goes to any server, ours included. Out of the box, though, both libraries reach the internet: Transformers.js loads models from Hugging Face and its WASM files from jsDelivr, and `kokoro-js` fetches voices from a hard-coded Hugging Face URL [npm]. §5.3 lists each override, and test 6 proves them. `docs/ps-checklist.md` lines 57-58 name "a small CPU model inside compose" as the allowed route. Here compose serves the model and the student's device runs it; the README says so in one line so a judge reads it the same way.
- **Speech is not a model-door call.** LiteLLM is for LLM and embedding calls (PS section 5). Local speech calls no provider, so the door, its log, its cap and its cost are untouched.
- **Audio never reaches us.** Recording, transcription and synthesis stay in the browser. The server sees only the transcript, as the turn's text. This removes v1's retention and audio-in-traces concerns. Students under 18 still grant mic permission; the consent line is the product lead's.

Open, for the leads (also in the README):

| # | Question | Why it is open | Proposed | Who |
| --- | --- | --- | --- | --- |
| S1 | Hindi and Hinglish | No model under 100M gives usable Hindi out of the box. Untuned Whisper tiny and base score 172.6% and 149.2% word error rate on FLEURS Hindi [docs]. Moonshine is English only [docs]. Hindi fine-tunes exist (Collabora `whisper-base-hindi`, 72.6M, CC BY 4.0, about 8.5 WER on FLEURS) but have no ONNX build [docs]. No Hinglish model of this size was found | Ship English (Indian English included). Hindi as a one-day spike (WP 13b) with a bar; Hinglish typed only | Product lead |
| S2 | eSpeak NG licence | `kokoro-js` depends on `phonemizer`, Apache-2.0 on npm but described as "text to phones converter using eSpeak NG" [npm]. eSpeak NG is GPL-3.0 [docs]. Piper voices use eSpeak NG too. The question is not whether GPL allows commercial use (it does) but whether bundling eSpeak NG into our frontend bundle puts that bundle under GPL obligations: offering corresponding source, and the licence of the code it is combined with | Load `phonemizer` as a separate chunk in the worker only, unmodified, list it in the README licence table with its source link, and note the question in the report. If the tech lead judges the obligation unacceptable, use Supertonic (no eSpeak NG, archived repo) or local browser voices (§5.2) | Tech lead |

## 5.2 Models

Each slot holds one model of at most about 100M parameters. Only the models for the student's language are downloaded.

| Slot | Default | Size in browser | Licence | Languages | Alternative and when to switch |
| --- | --- | --- | --- | --- | --- |
| Speech to text, English | **Moonshine base** (`onnx-community/moonshine-base-ONNX`, 61M), q8 | about 63 MB [docs] | MIT [docs] | English | **Whisper base** (`onnx-community/whisper-base`, 74M, q8, about 77 MB [docs]) if Moonshine's word error rate on our eval set (§5.6 test 7) is 5 or more points worse. Moonshine takes variable-length input; Whisper pads every clip to 30 s, which costs time on short questions |
| Speech to text, Hindi | none in v2 | - | - | - | WP 13b spike: export `collabora/whisper-base-hindi` with Optimum to ONNX q8. Ship it only if WER on 20 course-flavoured Hindi sentences is under 25 and the download is under 100 MB |
| Text to speech, English | **Kokoro-82M** (`onnx-community/Kokoro-82M-v1.0-ONNX`), q8, always on WASM | 92 MB q8 [docs]. Voices about 0.5 MB each; `kokoro-js` 1.2.1 ships 54 voice files [npm] | Apache-2.0 weights and `kokoro-js` [npm]; see S2 | English, American and British voices only in `kokoro-js` [docs] | Default voice `bf_emma`, chosen for a neutral accent; the voice list on You is the product lead's. No Indian English voice exists in `kokoro-js` |
| Text to speech, Hindi | **Browser voices marked local** (`speechSynthesis`, only voices with `localService === true`, per the checklist) | 0 | The OS's | Whatever the device has; many Android and Windows devices carry `hi-IN` | Piper `hi_IN` voices (about 63 MB each, through `piper-tts-web` [npm, MIT]) if the spike in WP 13b finds the local voices missing on most test devices |
| Fallback, any language | Browser voices marked local | 0 | - | Device | Used when the model cannot load: no WebGPU and less than 4 GB device memory, a failed download, or the student picks "lighter speech" on You |

What is downloaded: about 155 MB for the English pair on every device, cached after the first load. Kokoro stays on WASM q8 even where WebGPU exists, because its docs advise fp32 on WebGPU (326 MB [docs]), which would more than double the download. Moonshine uses WebGPU where it can. If test 8 shows Kokoro on WASM missing its target on WebGPU-capable laptops, an fp32 WebGPU option is a later switch with its own size line in the manifest.

Rejected:

- Whisper tiny (39M): worse English than base for a saving of about 36 MB.
- Whisper small (244M), IndicWhisper (769M), IndicConformer (120M and 600M), Indic Parler-TTS (0.9B): over the size the team set.
- Supertonic (66M, Hindi and English, OpenRAIL-M weights): repository archived [docs]. Keep as the first alternative if S2 rules out eSpeak NG.
- KittenTTS 2 (82M, lists Hindi): weights under a community licence whose terms were not confirmed [docs].
- Chrome's built-in speech recognition: sends audio to Google (checklist).

## 5.3 Runtime

**Decision PC-15 (v2). Text is the truth; audio is made on the device, one sentence at a time, from a spoken form the server sends.**

| Choice | Decision | Rejected, and its cost |
| --- | --- | --- |
| Where models run | A dedicated Web Worker, `prototype/web/lib/speech/worker.ts`, holding both pipelines | The main thread. Inference blocks typing and scrolling for seconds on WASM |
| Library | `@huggingface/transformers` 3.x, pinned to the version `kokoro-js` 1.2.1 resolves (`^3.5.1`; latest 3.x is 3.8.1 [npm]). Speech to text through `pipeline('automatic-speech-recognition', …)`; speech through `KokoroTTS.from_pretrained` | Transformers.js 4.x (4.3.2 [npm]). It would put two copies of the library and of `onnxruntime-web` in the bundle until `kokoro-js` moves |
| Device | Speech to text: `webgpu` when `navigator.gpu` gives an adapter, else `wasm`. Text to speech: `wasm` (see §5.2). WebGPU covers Chrome and Edge 113+ and Safari on iOS 26+; Firefox has it off by default [docs] | WebGPU only. About one in ten browsers would get nothing |
| Where weights come from | Our own origin: `/speech/models/<repo>/…`, built into the web image. In the worker, before any pipeline loads: `env.allowLocalModels = true` (it defaults to false in a browser or worker), `env.allowRemoteModels = false`, `env.localModelPath = '/speech/models/'`, `env.backends.onnx.wasm.wasmPaths = '/speech/ort/'`. Without the last one Transformers.js 3.8.1 sets `https://cdn.jsdelivr.net/npm/@huggingface/transformers@<version>/dist/` [npm: `src/env.js`, `src/backends/onnx.js`] | Loading from Hugging Face at runtime. Breaks the network rule |
| `kokoro-js` voices and bundle | Import `kokoro-js` by its package name, which resolves to `dist/kokoro.js`; that file imports the shared `@huggingface/transformers`, so the `env` settings above reach it. Never import `dist/kokoro.web.js`: it bundles its own copy of Transformers.js and the jsDelivr default [npm]. Voices: in a browser, `kokoro-js` 1.2.1 reads `https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/<voice>.bin`, first from a Cache API store named `kokoro-voices`, then by `fetch` [npm]. Patch that URL with `patch-package` (`prototype/web/patches/kokoro-js+1.2.1.patch`) to `/speech/models/onnx-community/Kokoro-82M-v1.0-ONNX/voices/<voice>.bin`, and pin `kokoro-js` exactly at 1.2.1 so the patch applies | Seeding the `kokoro-voices` cache under the Hugging Face key. It fails open: in a private window or with storage blocked, the library falls through to `fetch` from Hugging Face |
| WASM threads | Send `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` from `next.config.ts` `headers()` so `onnxruntime-web` can run multi-threaded. Everything the app loads is same-origin already (fonts are bundled), so the headers break nothing; check the dock and KaTeX after adding them | No headers. WASM runs on one thread, and the latency targets in §5.4 would be single-thread numbers |
| How weights get into the image | A build stage in `prototype/web/Dockerfile` runs `scripts/fetch-speech-models.sh`, which downloads each file at a pinned Hugging Face revision and checks its SHA-256 from `prototype/web/speech-models.lock`. `npm ci` in the same Dockerfile already fetches from a registry at build time; the PS rule is about the running product | Committing weights to Git (about 200 MB of binaries in every clone) or Git LFS (the team does not use it) |
| Caching | `env.useBrowserCache = true` (Cache API). A second visit loads from disk | IndexedDB by hand. More code for the same effect |
| When it downloads | Only after the student turns speech on, on You or from the dock's mic button. A sheet shows the size first ("Speech needs a one-time download of about 155 MB") with a progress bar | On page load. Every student would pay the download, most of whom never speak |
| Spoken form | The server makes it with `speech.speakable()` in Python, when the turn's `modality` is speech or the student has read-aloud on. Where it travels, by reply type: streamed replies, on each `sentence` event (part 2 §2.7); replies sent whole (template fallbacks, fast paths), as a `say` list on the `final` event; asides, which stay JSON and unstreamed (part 2 §2.4), as a `say` list in the aside response. Nudge and onboarding step lines are client templates in `lib/copy.ts` (part 4); each template gets a hand-written `say` beside its text, plain words with no symbols or digits, reviewed with the copy | A TypeScript copy of `speakable()`. The web app has no test runner; pytest already runs the golden file |
| Text and audio | Two streams. The worker synthesises each `say` as it arrives and queues the audio; captions are the text reply | Audio inside the turn stream. The server has no audio now |
| Hindi output | Browser voices marked local, used through the same queue | - |
| Phones | If `navigator.deviceMemory` is under 4 or there is no WebGPU on iOS, offer "lighter speech" (local browser voices; speech input off). A WebKit bug reports ONNX models failing with memory growth on iOS 26; the reported workaround is q4 or WASM [docs] | Loading the full pair on every phone |

Server changes are small:

- `p1_turns.modality` (part 2) keeps `text | speech`.
- `speech.speakable(text, language)` in `prototype/api/speech/normalise.py`, pure code. Rules as v1: strip markdown, backticks and `[N1]` markers; code and complex LaTeX become "the code on screen" or "the formula on screen"; simple fractions and powers are read; course codes are spaced ("C S X zero six") and named on first mention; numbers spelled for the language; sentences over 240 characters split at a clause boundary.
- The `sentence` SSE event gains `say` (string), and the `final` event gains `say` (list of strings) for replies that were not sentence-streamed; the aside response gains `say` (list). All are absent when read-aloud is off.
- When `modality` is speech, V carries the listening line, last so the cached prefix holds: "The student is listening, not reading. Answer in at most 3 short sentences. No lists, no symbols, no code. Say a course by its name. If the answer needs a formula or code, say it is on screen and keep it to one line there."
- `GET /api/speech/config` returns `{enabled, stt: {en: "<repo>"}, tts: {en: "<repo>"}, voices, languages}` read from env. It is the only speech route. v1's `POST /api/speech/stt` and `GET /api/speech/tts` are gone, and so is the proxy's binary-body change.
- `p1_instructions` (part 3) gains `speech_on` (default false), `speech_lang` (`en`), `speech_voice`, `speech_light` (default false).

Env, all optional, in `.env.example`:

| Name | Default | Meaning |
| --- | --- | --- |
| `SPEECH` | `local` | `local` offers speech to students who turn it on; `off` hides every speech control |
| `SPEECH_STT_EN` | `onnx-community/moonshine-base-ONNX` | Folder under `/speech/models/` |
| `SPEECH_TTS_EN` | `onnx-community/Kokoro-82M-v1.0-ONNX` | Same |
| `SPEECH_VOICE` | `bf_emma` | Default voice |
| `SPEECH_FAKE` | `0` | `1`: the worker returns a fixed transcript and a short silent clip, with no model loaded. Used by tests and by CI images built without weights |

Build argument `SPEECH_MODELS=en|none` (default `en`). The build stage writes `public/speech/manifest.json` listing what it fetched (`{"models": []}` with `none`). The client shows speech only when `/api/speech/config` says `enabled` **and** the manifest lists the configured models, so an image built without weights never offers speech. Image size: about 155 MB of weights (q8 Kokoro, q8 Moonshine) plus the runtime's WASM files. Total well inside 5 GB; stream 7 records it.

## 5.4 Tier 1: push to talk

Half duplex, as v1.

```
Browser main thread                 Speech worker                        API
 hold mic → MediaRecorder
 release → decode to 16 kHz mono ──▶ transcribe ─────▶ {text}
 show transcript in the input (editable 1.5 s, then sent)
 ── POST /api/professor/turn/stream {modality:"speech", …} ───────────────────────────▶
                                                              ◀── ack, status
 ◀── sentence n=1 {text, say} ─────────────────────────────────────────────────────────
 show text; say ───────────────────▶ synthesise ─────▶ audio n=1 → play
 ◀── sentence n=2 … synthesise while n=1 plays
 ◀── final
```

Rules kept from v1, unchanged: the transcript is shown before it is sent; a spoken "yes" never approves a plan change or confirms a memory; captions are always on; Stop ends playback and drops queued audio while the text turn completes; the Professor speaks unprompted only for part 4's nudges and onboarding step lines, only with speech on, each at most once.

Decoding: record with `MediaRecorder` (WebM/Opus or MP4/AAC), decode with `AudioContext.decodeAudioData`, resample to 16 kHz mono with an `OfflineAudioContext`, and pass the `Float32Array` to the worker. Clips are capped at 30 s. Mobile Safari needs the audio context created inside the mic press.

Latency targets (to measure in test 8, not yet known; no reading agent found reliable numbers):

| Step | WebGPU | WASM |
| --- | --- | --- |
| Transcribe a 5 s clip | under 0.8 s | under 2.5 s |
| First audio after the first `sentence` event | under 0.6 s | under 2 s |
| Cold start, models cached | under 3 s | under 6 s |

If a device misses the WASM targets by more than twice, the client switches that student to lighter speech and tells them once.

New web files: `lib/speech/worker.ts`, `lib/speech/client.ts` (load, transcribe, speak queue, stop), `lib/speech/use-speech.ts`, `components/funda/speech-download-sheet.tsx`, the mic and speaker in `professor-dock.tsx`, the speech card on You. Weights under `public/speech/models/` and runtime files under `public/speech/ort/`, both written by the build stage and listed in `.gitignore`.

## 5.5 Tier 2: live speech (later)

Unchanged in intent from v1, now local: voice activity detection in the worker with `@ricky0123/vad-web` (ISC [npm]) and the Silero model (about 2 MB; its weight licence reads MIT in the repository and CC BY-NC 4.0 on a badge [docs], so check before use), barge-in that stops playback and stores `spoken_upto` on the turn, and a cascade rather than a speech-to-speech model so the fact, leak and citation checks still run. Not before the submission.

## 5.6 Tests first

1. `speakable()` golden file: 40 pairs, English and Hindi, with code, maths and course codes (pytest).
2. `SPEECH=off`: `/api/speech/config` reports disabled, `sentence` events carry no `say`, and no speech control renders.
3. `SPEECH_FAKE=1`: a spoken turn stores `modality='speech'`; each `sentence` event carries `say`; the listening line is the last line of V.
4. A spoken "yes" to a Change card leaves the proposal `proposed`.
5. A transcript carrying an injection string is handled by `guard()` as typed text is (`speech` channel in `evals/injection/`).
6. **Browser egress, with real models.** A Playwright test (new dev dependency in `prototype/web`, run in CI against an image built with `SPEECH_MODELS=en` and `SPEECH_FAKE=0`) turns speech on, records a spoken turn from a WAV fixture through Chromium's `--use-file-for-fake-audio-capture`, lets the reply be spoken in two voices, and asserts every request went to the app's own origin. A static grep of the bundle is not used: the libraries carry their default hosts as strings even when the overrides are set. A second run in a private context (no Cache API) proves the voice patch, not a cache, is what keeps `kokoro-js` local.
7. Word error rate on 20 synthetic clips heavy in course codes, Indian English, read by teammates with consent. Moonshine base and Whisper base both run; §5.2's rule picks the default. Record the numbers in `evals/speech/`.
8. Latency on one reference laptop (WebGPU and WASM) and one mid-range Android phone, logged in `evals/speech/latency.md`. The targets in §5.4 become bars after the first run.
9. `speech-models.lock` check: the build fails if a file's SHA-256 differs.

## 5.7 Pitfalls

1. The ONNX runtime fetching its WASM files from jsDelivr. Set `wasmPaths`; test 6 catches a miss.
2. Transformers.js reaching Hugging Face when a file is missing locally. `allowRemoteModels = false` makes it fail loudly instead; `allowLocalModels = true` is needed or nothing loads at all.
3. `kokoro-js` voices from a hard-coded Hugging Face URL, and its `kokoro.web.js` build carrying a second Transformers.js. Patch and import by package name (§5.3).
4. Two versions of Transformers.js in the bundle through `kokoro-js`'s dependency range. Pin 3.x.
5. Downloading on page load. Only on the student's first turn-on, after the size is shown.
6. Hinglish into an English model. Show the transcript; the student edits before it is sent.
7. Reading markdown, code or LaTeX aloud. Everything goes through `speakable()` on the server.
8. iOS memory limits with large ONNX models. Lighter speech on weak devices.
9. Spoken approvals.
10. Licences: eSpeak NG inside `phonemizer` (S2); Silero weights (tier 2). Every model and library goes in the README's licence table.
11. Treating speech as a door call. It is not; nothing is logged server-side except the turn text.

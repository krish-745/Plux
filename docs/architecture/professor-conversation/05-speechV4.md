# Part 5 v4: Hinglish speech in, Kokoro voice out, Indus behind a switch

v2 (`05-speechV2.md`) and v3 (`05-speechV3.md`) stay as they are. v4 changes the two models and adds a switch. Everything else in v3 still holds: the voice agent (§5.4 to §5.8), the by-reference rule for spoken lines, the read-back and confirm word, and tier 3 tap only.

Status: built on 2026-11-29 on `wbs/3.1-kb-ingest` (uncommitted), with the proposed answers to S5 to S10 in place, all reversible by switch. The leads still decide S5 to S10 (§5.11). §5.13 is the as-built record and lists where the build differs from this plan. Facts were checked on 2026-11-29 against the Hugging Face API, the npm registry and the unpacked packages. Tags: [hf] model card or repo listing, [npm] registry, [pkg] read in the package source, [code] read in this repo.

## 5.1 What v4 changes

| | v3 today [code] | v4 |
| --- | --- | --- |
| Speech in | Moonshine base q8, English only, in a browser worker (`web/lib/speech/worker.ts`) | **Whisper-tiny Hinglish** q8, in the same worker. Hindi, English and code-switched speech, written in Roman script. Moonshine stays as a switch value |
| Speech out | Indus Pocket TTS (PyTorch, CPU) in the `voice` container, streamed through the API | **Kokoro-82M through `kokoro-js`**, in a second browser worker. Nothing runs on our server |
| Indus | Always built and started by `docker compose up` | Kept unchanged behind `SPEECH_TTS=indus` and a compose profile. Not built unless switched on |
| Switch | `SPEECH=local\|off`, `VOICE=on\|off` | Adds `SPEECH_STT` and `SPEECH_TTS` (§5.3). `SPEECH` and `VOICE` keep their meaning |

Why the change: everything runs on the student's device, the server image loses about 1.2 GB of RAM per voice worker, and one STT model now covers Hinglish. That closes v2's open Hindi question (WP 13b) for input. The price is on the output side: Kokoro has no Indian voice and cannot speak Hindi (§5.5). Indus stays one switch away for anyone who wants that.

## 5.2 The models, as checked

### Speech in: Whisper-tiny Hinglish

| | Value |
| --- | --- |
| Upstream | `abhishekgautamm/whisper-tiny-hinglish` (v1, rev `532ce51`) and `-v2` (rev `751d719`), fine-tunes of `openai/whisper-tiny`, 39M parameters [hf] |
| Output | Always Roman script, Hinglish the way people type it (`aapka hometown kis city mein hai`). No Devanagari, no punctuation to rely on [hf] |
| Licence | Weights MIT. Training data: HiACC CC BY 4.0, MUCS 2021 CC BY-SA 4.0, Common Voice CC0. The card itself flags the ShareAlike question [hf] |
| Browser build | Neither upstream repo has ONNX. v2 ships safetensors and CTranslate2 only [hf] |
| ONNX build that exists | `MaybeSomeone19/whisper-tiny-hinglish-onnx`, rev `3a5b298`, MIT, a q8 conversion of **v1**: `onnx/encoder_model_quantized.onnx` 10.1 MB and `onnx/decoder_model_merged_quantized.onnx` 50.0 MB, plus `tokenizer.json`. About 60 downloads. Made with `optimum-cli ... automatic-speech-recognition-with-past` [hf] |
| Decode settings | The ONNX repo's `generation_config.json` has `language: "en"`, `task: "transcribe"` and no `forced_decoder_ids` [hf]. v2's card says always decode under the English token and add `no_repeat_ngram_size=3, repetition_penalty=1.1` against repetition loops [hf] |
| Published accuracy (v2, fp32) | WER 20.3 Monsoon en-IN, 28.6 Svarah, 40.9 FLEURS hi, 44.0 CoSHE long-form Hinglish [hf]. A tiny model: good enough for commands and short questions, not for long answers |

`mahajanGaurav/whisper-hinglish-tiny-onnx` also exists but has no licence field, so it is out.

**Which build (decision S5 in §5.11).** Two options:
- **A.** Use the existing third-party q8 build of v1. Pin it by revision and SHA-256, and run a one-off parity check against upstream v1 fp32 on 30 clips (WER difference at most 1 point). This is fastest.
- **B.** Convert v2 ourselves in a throwaway Docker build stage with `optimum` and CPU torch. The web image never carries torch, and v2 has published numbers.

Recommendation: A to start, and B only if A fails parity or the golden set in V4 (§5.9).

### Speech out: Kokoro-82M through kokoro-js

| | Value |
| --- | --- |
| Package | `kokoro-js@1.2.1` (latest, 2025-05-03), Apache-2.0. Its deps are `@huggingface/transformers ^3.5.1` and `phonemizer ^1.2.1` [npm] |
| Weights | `onnx-community/Kokoro-82M-v1.0-ONNX`, rev `1939ad2`, Apache-2.0. `onnx/model_quantized.onnx` (q8) is 92.4 MB and `model_q8f16.onnx` is 86.0 MB. Voices are 0.5 MB each [hf] |
| Our Transformers.js | The default export `dist/kokoro.js` imports `@huggingface/transformers` as a bare import [pkg]. Our `web/package.json` pins `3.8.1` [code], which satisfies `^3.5.1`, so npm dedupes to one copy. The `env` settings our worker makes therefore reach kokoro-js too. `dist/kokoro.web.js` (2.1 MB, its own bundled copy) is not the default export, so never import it |
| Languages | English only. Phonemes come from `phonemize(text, "a" === lang ? "en-us" : "en")`, and the voice table lists only `af_*`, `am_*`, `bf_*`, `bm_*` [pkg]. The Hindi voices in the weights repo (`hf_alpha`, `hf_beta`, `hm_omega`, `hm_psi`) cannot be reached through kokoro-js |
| Audio | 24 kHz mono float. Our `Player` already runs a 24 kHz `AudioContext` [code] |
| Voice files go online | In the browser, the voice loader fetches `https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/<id>.bin`, a hard-coded URL. It checks the Cache Storage bucket `kokoro-voices` first [pkg]. §5.5 fixes this |
| eSpeak NG | `phonemizer` is Apache-2.0 but runs eSpeak NG (GPL-3.0) compiled into the WASM we would serve [pkg]. This is the reason v3 §5.2 turned Kokoro down, and it reopens v2's S2 (§5.8) |

## 5.3 The switch

The settings are read at runtime by the API and handed to the browser through `GET /api/speech/config`. Nothing is a `NEXT_PUBLIC_*` build variable, so changing engine needs `docker compose up -d` and no rebuild. The one exception is Indus, whose container is built only when its profile is on.

### `.env` block (replaces the speech block in `prototype/.env.example`)

```dotenv
# ---- Speech (part 5 v4). Speech in and the Kokoro voice run in the student's browser; nothing leaves the device. ----
# SPEECH=local                  # local | off (off hides every speech control)
# SPEECH_STT=whisper_hinglish   # whisper_hinglish (Hindi, English, Hinglish, Roman output) | moonshine (English only)
# SPEECH_TTS=kokoro             # kokoro (browser) | indus (server, PyTorch, needs the profile below) | off (captions only)
# SPEECH_KOKORO_VOICE=af_heart  # any af_/am_/bf_/bm_ voice; Kokoro is English only
# SPEECH_KOKORO_DTYPE=q8        # q8 (92 MB) | q8f16 (86 MB, check quality) ; fp32 is too big for students
# SPEECH_FAKE=0                 # 1: fixed transcript and 200 ms of silence, no models (tests, CI)
#
# Indus Pocket TTS, the earlier server voice. Turn it on with BOTH lines:
#   SPEECH_TTS=indus
#   COMPOSE_PROFILES=indus      # compose then builds and starts the `voice` container (CPU PyTorch, about 1.2 GB RAM per worker)
# VOICE=on                      # off: no voice output of any engine, and no decisions by voice
# VOICE_URL=http://voice:8010   # Indus only
# VOICE_WORKERS=2               # Indus only
# VOICE_INT8=1                  # Indus only
# VOICE_FAKE=0                  # Indus only: 200 ms of silence per line, no model
# VOICE_CONFIRM_SECONDS=20      # how long a read-back waits for "confirm" (any engine)
# VOICE_SILENCE_MS=700          # hands-free: silence that ends a turn (any engine)
```

`SPEECH_STT_EN` goes away. Old `.env` files that still set it are ignored, and the default STT applies.

### What each value does

| `SPEECH_TTS` | `voice` container | Browser plays | If it fails |
| --- | --- | --- | --- |
| `kokoro` (default) | Not built, not started | Kokoro worker, from our origin | Worker load or synthesis error: that line stays a caption, and the speech card says "Voice unavailable on this device" |
| `indus` | Started when `COMPOSE_PROFILES=indus` | PCM stream from `/api/.../speech/tts`, as in v3 | Container absent or down: `/api/speech/config` reports `tts.engine: "kokoro"` with `tts.fallback_from: "indus"` if the web image carries Kokoro, otherwise captions. The API logs one warning at start: "SPEECH_TTS=indus but the voice service is not reachable; is COMPOSE_PROFILES=indus set?" |
| `off` | Not started | Nothing | Captions only, as `VOICE=off` today |

`VOICE=off` wins over every `SPEECH_TTS`, the same as v3. `SPEECH=off` wins over everything.

### Code changes for the switch

- `prototype/compose.yaml`: give `voice` `profiles: ["indus"]`. Add `SPEECH_STT`, `SPEECH_TTS`, `SPEECH_KOKORO_VOICE`, `SPEECH_KOKORO_DTYPE` and `SPEECH_FAKE` to `api.environment`. Compose reads `COMPOSE_PROFILES` from `prototype/.env` by itself. Check that `prototype/up.sh` does not override it.
- `prototype/api/speech/config.py`: `SpeechSettings` gains `stt_engine`, `tts_engine`, `kokoro_voice` and `kokoro_dtype`, and loses `stt_en`. Unknown values fall back to the defaults with one log line, and are never an error at start. `voice_up()` returns False unless `tts_engine == "indus"`.
- `payload()` becomes engine-dependent. Today it hard-codes Inaya, `["en","hi"]`, `audio/L16` and the Indus credit [code]. New shape:

```json
{"enabled": true, "fake": false,
 "stt": {"engine": "whisper_hinglish", "model": "MaybeSomeone19/whisper-tiny-hinglish-onnx",
         "languages": ["en", "hi"], "script": "roman", "download_mb": 64},
 "tts": {"engine": "kokoro", "available": true, "fallback_from": null,
         "voice": "af_heart", "dtype": "q8", "languages": ["en"], "rate": 24000, "download_mb": 93},
 "silence_ms": 700, "confirm_seconds": 20,
 "credit": "Kokoro-82M by hexgrad, Apache-2.0; speech recognition by Whisper-tiny Hinglish (Abhishek Gautam), MIT",
 "disclosure": "The Professor's voice is generated by a model."}
```

  For Kokoro, `tts.available` means "configured, and the web image carries the model". The browser then confirms the second half through `manifest.json`, as it already does for STT. With Indus it keeps v3's health check.
- `prototype/web/lib/speech/client.ts`: change `SpeechConfig` to this shape. `SPEECH_DOWNLOAD_MB` stops being a constant: the card shows `stt.download_mb + tts.download_mb` (Kokoro only), about 157 MB with the defaults, against today's 63.

## 5.4 Speech in: Whisper-tiny Hinglish in the browser

1. **Lock and fetch.** Add the repo's files to `web/speech-models.lock` at a pinned revision with SHA-256: `config.json`, `generation_config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `added_tokens.json`, `normalizer.json` and the two `onnx/*_quantized.onnx` files. Transformers.js needs `tokenizer.json`, not `vocab.json`/`merges.txt`, but confirm the exact list by loading the model offline once (WP 17b check 1). Moonshine stays in the lock, so the switch works without a rebuild. `fetch-speech-models.sh` needs no logic change: it already loops over the lock and writes the manifest.
2. **Worker** (`web/lib/speech/worker.ts`). The `load` message carries `{engine, model}`. For `whisper_hinglish`, call the pipeline with `{language: "en", task: "transcribe", return_timestamps: false, no_repeat_ngram_size: 3, repetition_penalty: 1.1}`. Check that Transformers.js 3.8.1's Whisper `generate` honours the last two. If it doesn't, drop them and rely on the guard in step 4. Moonshine keeps today's call with no options.
3. **Clip length.** Whisper works in 30 s windows, and `MAX_CLIP_S = 30` already caps a clip [code]. Hold-to-talk turns are short, so no chunking is needed.
4. **Guard against made-up text.** Whisper-tiny invents text on silence and very short clips (typically "Thank you." or a repeated token). It runs in code, before the transcript leaves the worker:
   - Drop clips shorter than 0.4 s, or whose RMS is under the VAD floor. The VAD already gates hands-free mode; hold-to-talk needs this check.
   - Drop a transcript that is a single phrase from a small known list (`thank you`, `thanks for watching`, `you`) when the clip's speech duration is under 1 s.
   - Collapse runs of the same word repeated 4 or more times.
   - A dropped clip says "I didn't catch that" (a `tpl:` line) and never reaches the grammar. This matters for safety because the confirm step trusts the grammar (V5 in §5.9).
5. **Language preference.** `speech_lang` (`en|hi`) stays in `p1_instructions` [code]. With `whisper_hinglish`, one model serves both values, so the You page drops "Hindi needs a different model" wording if it is there. With `moonshine`, `hi` behaves as today.
6. **Downstream text** is Roman Hinglish (`mujhe recursion samajh nahi aaya`). The Professor's LLM reads it fine. `normalise.lang_of()` only looks for Devanagari [code], so it calls this `en`. That is correct for Kokoro, and §5.7 covers Indus.

## 5.5 Speech out: Kokoro in the browser

1. **Dependency.** `npm i kokoro-js@1.2.1 --save-exact`. Check that `npm ls @huggingface/transformers` shows one copy at 3.8.1. If it shows two, add an `overrides` entry. Two copies would mean two ONNX runtimes, and the second would ignore our offline `env`.
2. **Assets** go in `web/speech-models.lock` and `public/speech/`, like Moonshine: `config.json`, `tokenizer.json`, `tokenizer_config.json`, `onnx/model_quantized.onnx` (or `model_q8f16.onnx`, decision S7) and only the voice files we offer, at first just `voices/af_heart.bin`. `fetch-speech-models.sh` writes them under `public/speech/models/onnx-community/Kokoro-82M-v1.0-ONNX/`. The model loads through `env.localModelPath`, as Moonshine does.
3. **Voice files offline.** kokoro-js fetches voices from a hard-coded huggingface.co URL [pkg]. The new TTS worker wraps `self.fetch` before it imports kokoro-js, rewriting exactly the prefix `https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/` to `/speech/models/onnx-community/Kokoro-82M-v1.0-ONNX/voices/`. Any other cross-origin URL throws. Pre-filling the `kokoro-voices` cache is not enough on its own: private mode and cache eviction fall through to the network. As a second wall, `next.config.ts` gets a Content-Security-Policy header with `connect-src 'self'` and `worker-src 'self' blob:`. None exists today [code]. A miss then fails closed, as a caption, and never leaks to Hugging Face. Check the CSP against everything else the web app loads, or it will break pages. Ship it in report-only mode first if needed.
4. **New worker** `web/lib/speech/tts-worker.ts`. It is separate from the STT worker so that speaking never blocks listening (barge-in). It uses the same four `env` lines as `worker.ts`. Messages:
   - `load {dtype, voice, fake}` replies `ready` and `progress`.
   - `say {id, text}` replies `audio {id, pcm: Float32Array}` (transferred, not copied) or `error {id}`.
   - `fake` returns 200 ms of silence with no model, for CI.

   Use `tts.generate(text, {voice})` per line. Our lines are already one sentence of at most 160 to 240 characters [code: `speakable()` splits them], so kokoro-js's own `stream()` splitter adds nothing. Load lazily on the first line, not at page load.
5. **Getting the text without breaking the by-reference rule.** Today the browser never holds text to speak: it asks for audio by `ref` and the server resolves it [code: `_tts_response`]. Kokoro needs the text in the browser, so add routes that return what the server stored, by reference only:
   - `GET /api/students/{sid}/speech/say?ref=` returns `{say, lang}`, using the same `spoken.resolve()`.
   - `GET /api/speech/say?ref=tpl:...` serves fixed lines.

   There is still no free-text parameter anywhere. The guarantee stays the same: the voice says only what the server stored.
6. **Player** (`web/lib/speech/player.ts`). Split "get audio for a line" into two sources behind one interface:
   - `IndusSource`: today's fetch of 16-bit PCM, unchanged.
   - `KokoroSource`: fetch `say`, post to the TTS worker, and schedule the returned Float32 buffer.

   Queueing, `stop()`, barge-in and `played` count stay as they are. `stop()` also sends `cancel` to the worker, so it drops queued lines. Kokoro cannot be interrupted mid-synthesis, but its result is then discarded.
7. **Hindi lines.** If `lang === "hi"` (the line contains Devanagari) and the engine is Kokoro, skip audio and show the caption. Don't feed Hindi to an English phonemiser. Roman Hinglish is spoken with English sounds. Whether that is acceptable is listening test V7 and decision S6.
8. **Speed.** Kokoro on WASM is not real time on every laptop, and there is no streaming within a line. Prefetch: while line *n* plays, synthesise line *n+1*. Measure time to first audio on the team's slowest laptop in spike V7. If a 160-character line takes over 2 s, lower the split limit for Kokoro to 120 characters. Try WebGPU (`device: "webgpu"`) only behind a flag after the WASM path is green.
9. **Copy** (`web/lib/copy.ts`, speech card). Show the download size from the config, the Kokoro credit, and the unchanged disclosure. The product lead owns the wording.

## 5.6 Indus, kept as is

`prototype/voice/`, `api/speech/tts.py`, the PCM routes and the Indus models lock stay in place and are not edited. Switching on Indus is the two `.env` lines in §5.3, then `docker compose up -d --build voice api`. Everything v3 specified for it still applies, including decision 13 (Devanagari Hindi words in Hinglish replies) and the 160-character split. v3's tests T5 (egress) and T9 (quality) run only when the profile is on. CI runs them in a separate job with `COMPOSE_PROFILES=indus` and `VOICE_FAKE=1`.

## 5.7 Effects on the rest of v3

- **Grammar** (`api/voice/grammar.py`). Its variant sets were seeded for how Moonshine mishears Hindi [code]. Whisper Hinglish writes Hindi as it is typed, so most variants still match (`haan`, `nahi`, `theek hai`, `wapas karo`). New spellings will appear (`nahin`/`nhi`, `haa`, `thik hai`, `theek h`).
  - Re-run T7's recordings through the new model and add every variant heard at least twice. Rewrite the docstring's Moonshine line.
  - Match the confirm words as whole utterances, exactly as today. Don't loosen to fuzzy matching.
  - Keep the sets per engine only if the data shows a conflict. One merged set is simpler.
- **Reply language.** With Kokoro, a Hinglish reply is spoken in English sounds. Decision 13's Devanagari rule exists for Indus. Under Kokoro it would make lines silent (step 7 above), so the Professor should write Hinglish in Roman script when `tts.engine == "kokoro"`. That is one line in the prompt context, keyed on the engine, and it changes no stored data. Decision S6.
- **Read-back for decisions** (v3 §5.5). Read-backs are English template lines (`tpl:voice.*`), so Kokoro speaks them. Nothing changes.
- **Clip cache** (`spoken.clip_key`, voice `inaya` [code]). This is Indus only. Kokoro audio is made on the device and not cached on the server. If repeat lines show a lag, add an in-memory LRU in the TTS worker, keyed by text, at most 50 lines.

## 5.8 Licences and the gate

| Item | Licence | Gate status | Who decides |
| --- | --- | --- | --- |
| Whisper-tiny Hinglish weights | MIT [hf] | OK | None |
| Its training data: MUCS 2021 | CC BY-SA 4.0. Whether ShareAlike reaches model weights is unsettled, and the card says so [hf] | Commercial use allowed; ShareAlike unclear | Tech lead (S8) |
| Third-party ONNX conversion | MIT [hf] | OK if parity passes | None |
| Kokoro-82M weights, kokoro-js | Apache-2.0 [hf, npm] | OK | None |
| phonemizer | Apache-2.0, but embeds eSpeak NG, GPL-3.0, in the WASM we serve [pkg] | Commercial use allowed. Serving it to browsers is distribution, so we must offer the eSpeak NG source. v3 avoided this by picking Indus | Tech lead (S9, which reopens v2 S2) |
| Indus (when switched on) | CC-BY-4.0 weights, MIT code, Kyutai use terms [code: `models.lock`] | As v3 | Unchanged |

Whatever is decided, the licences page lists all of them with links, and the README credit line follows `payload().credit`.

## 5.9 Tests first

Write each of these before the code it covers, in `prototype/api/tests/`, `prototype/web/e2e/` and `evals/speech/`.

| # | Test | Kind | Bar |
| --- | --- | --- | --- |
| V1 | `payload()` for every combination of `SPEECH`, `SPEECH_STT`, `SPEECH_TTS` and `VOICE`, including unknown values and Indus with the container down | pytest | Exact JSON per case. Indus-down falls back as §5.3 says |
| V2 | `docker compose config --services` with and without `COMPOSE_PROFILES=indus` | CI shell | `voice` is listed only with the profile |
| V3 | Egress: Playwright blocks every request not to our origin. Then load speech, transcribe a fixture clip and speak two lines with real models | e2e | Zero blocked requests. This test proves the voice fetch rewrite works |
| V4 | Golden STT set: 30 Hinglish and 20 English clips recorded by the team with consent, in `evals/speech/stt/` with reference text in Roman script | eval script | Read the 50 outputs first, then set the WER/CER bars. English WER is at most Moonshine's plus 5 points |
| V5 | False confirm: 200 clips of silence, room noise, TV or other people talking, and single breaths, through STT, the guard and the grammar | eval script | **0** confirms or yeses. This bar is a hard gate |
| V6 | Grammar variants: T7's recordings, re-run | pytest from jsonl | Every command still matches. New variants are added only from recordings |
| V7 | Kokoro listening and speed: the product lead rates 20 tutoring sentences (with numbers, code words and Roman Hinglish) as OK or not. Time to first audio is measured on the slowest team laptop | manual + timer | 16 of 20 OK on English. First audio within 2 s for 160 characters |
| V8 | Fallbacks: the Kokoro worker throws on load, then on one line. Indus is configured but down | e2e | Captions every time, no stuck "speaking" state, and the mic still works |
| V9 | Fake modes: `SPEECH_FAKE=1` returns a fixed transcript and 200 ms of silence with no model files in the image (`SPEECH_MODELS=none`) | e2e (CI) | The full voice flow passes in CI with no models |
| V10 | One copy of Transformers.js: `npm ls @huggingface/transformers` | CI shell | Exactly one version |

## 5.10 Work packages (add to part 7 as WP 17)

| WP | What | Files | Checks first | Size |
| --- | --- | --- | --- | --- |
| 17a | The switch | `compose.yaml`, `.env.example`, `api/speech/config.py`, `api/main.py` (config route only), `web/lib/speech/client.ts` (types) | V1, V2 | 0.5 d |
| 17b | Whisper Hinglish STT | `web/speech-models.lock`, `web/lib/speech/worker.ts`, `web/lib/speech/use-speech.ts` (engine from config), the guard (new `web/lib/speech/guard.ts`), `api/voice/grammar.py`, `evals/speech/` | V4, V5, V6, then V9 | 1 d plus recording time |
| 17c | Kokoro TTS | `web/package.json`, `web/speech-models.lock`, `web/scripts/fetch-speech-models.sh` (if needed), new `web/lib/speech/tts-worker.ts`, `web/lib/speech/player.ts`, `api/main.py` (two `say` routes), `web/next.config.ts` (CSP), `web/lib/copy.ts` | V3, V7, V8, V10 | 1.5 d |
| 17d | Licences and docs | licences page, `prototype/README.md` credit, README decision rows | None | 0.25 d |

Order: 17a, then 17b and 17c in parallel (they touch different workers), then 17d. If time runs short, cut 17c first. The app then runs Whisper in and captions out, or Indus out with the profile on. With `SPEECH_TTS=off`, the product is WP 13's with better input.

Done when: V1 to V10 pass. A fresh `docker compose up` with the default `.env` builds no PyTorch image. Switching to Indus works with two `.env` lines and `docker compose up -d --build`.

## 5.11 Decisions for the leads (add to the README table)

| # | Decision | Proposed | Who |
| --- | --- | --- | --- |
| S5 | Which Whisper Hinglish build: the third-party q8 of v1 (pinned, parity-checked) or our own conversion of v2 | Third-party v1 now; v2 only if parity or V4 fails | Tech lead |
| S6 | With Kokoro there is no Indian voice and no Hindi audio. Hinglish replies are written in Roman script and spoken with English sounds, and Devanagari lines stay as captions. This reverses v3's PC-18 choice of Indus as the default | Yes, with Indus kept behind the switch for demos that need Hindi | Product lead |
| S7 | Kokoro voice and size: `af_heart` (best graded) or a British voice, and q8 (92 MB) or q8f16 (86 MB) | `af_heart`, q8, then try q8f16 in V7 | Product lead |
| S8 | MUCS CC BY-SA in the STT model's training data | Accept with attribution, recorded in the licences page | Tech lead |
| S9 | Serving eSpeak NG (GPL-3.0) inside phonemizer's WASM | Accept, with a source offer on the licences page, or keep Indus as the default | Tech lead |
| S10 | Default engines in `.env.example` | `whisper_hinglish` and `kokoro` | Both leads |

## 5.12 Pitfalls

- **Importing `kokoro-js/dist/kokoro.web.js`** brings in a second Transformers.js that ignores our offline settings and points at jsdelivr [pkg]. Import only `kokoro-js`. V10 and V3 catch this.
- **Two speech downloads.** About 157 MB on first use, up from 63 MB. Load STT when the mic is first pressed and TTS when the first line arrives, never both at page load. Show the size before downloading.
- **Romanised spelling drift.** `hai`/`hain`, `ki`/`kii` [hf]. Never compare transcripts to fixed strings outside the grammar's variant sets, which come from data.
- **Whisper under the English token.** Don't pass `language: "hi"`. The model was trained to write Roman under `en`, and `hi` gives worse or Devanagari output [hf].
- **COMPOSE_PROFILES lives in `.env` next to `compose.yaml`.** If someone runs compose from another folder or with `--env-file`, Indus silently stays off. The API's start-up warning in §5.3 is what makes that visible.
- **CSP can break the app.** Add it in report-only mode first, read a session's reports, then enforce.
- **Kokoro on a slow device.** If a line takes longer to make than the previous one takes to play, audio gaps appear. The prefetch in §5.5 step 8 and the V7 bar are the guard. If it still fails, captions are the answer, not a server fallback, because the server path is Indus's job.

## 5.13 As built (2026-11-29)

WP 17a to 17d are in code. The defaults are the proposals in §5.11; the leads have not yet decided S5 to S10.

**Where the build differs from the plan**
- **q8f16 can't be loaded.** Transformers.js 3.8.1 has no `q8f16` dtype [pkg: `src/utils/dtypes.js`], so `SPEECH_KOKORO_DTYPE` accepts only `q8`. Any other value falls back with one log line. S7's size option waits for a Transformers.js upgrade.
- **The guard has a voicing check.** Whisper-tiny heard 2 s of white noise as "ok", which the grammar reads as a yes. The guard now drops clips with under 0.2 s of voiced audio (loud 30 ms frames with a zero-crossing rate of at most 0.25) as `no_voice`, and the phantom-phrase rule uses voiced seconds. All three thresholds are uncalibrated until V4 and V5 have real recordings.
- **The CSP is enforced from the start.** It sets only `connect-src 'self' blob: data:` and `worker-src 'self' blob:`, so scripts, styles and fonts are untouched. V3 is the check that it breaks nothing.
- **A dropped clip** in hold-to-talk speaks `tpl:voice.not_heard` and shows a caption. In hands-free mode it stays silent, because noise is what hands-free drops.
- **Licences** are a table in `prototype/README.md`. There is no web licences page; that copy belongs to the product lead.
- **`voice_up()`** returns True under `SPEECH_TTS=indus` with `VOICE_FAKE=1`, with no container needed, so V1 can cover Indus up and Indus down.

- **A third speech-in option** (added 2026-11-29 on request): `SPEECH_STT=whisper_swift` is Oriserve's Whisper-Hindi2Hinglish-Swift, a whisper-base fine-tune (Apache-2.0) on about 550 hours of noisy Indian-accented Hindi, with Roman output. Its card reports a WER of 35.1 on FLEURS, 38.7 on Common Voice 20 and 65.2 on Indic-Voices. The browser loads Hirecentive-D3l's q8 ONNX conversion (rev `2421166`): 102 MB of ONNX plus the tokenizer, 107 MB in all, more than the ~80 MB first estimated. It decodes under `language: "en"`, as Oriserve's card says. On the same synthetic clips, `"hi"` garbled English ("Ainary search tree?"), while `"en"` gave "Haan confirm." and "What is a binary search tree?". It runs about 400 ms per clip under Node, against about 250 ms for whisper-tiny. V4 decides between them.
- **A fourth option, Whisper small.en** (added 2026-11-29 on request): `SPEECH_STT=whisper_small_en` is OpenAI's English-only small model (Apache-2.0), q8 ONNX by onnx-community (rev `482fb8b`), 252 MB. Transformers.js refuses `language` or `task` for an English-only model, so it decodes with the anti-loop options only. On the same synthetic clips it got the English right ("What is a binary search tree?") but garbled Hinglish: "Haan confirm." came out as "How confirm?", which the voice grammar would not take as a yes, and "Mujhe recursion samajh nahin aaya" came out as "Mooji rikurso samaj nahi aya". It takes about 1.2 s per clip under Node, against about 400 ms for Swift.
- **This stack runs Whisper small.en** from 2026-11-29, set by `SPEECH_STT=whisper_small_en` in the local `prototype/.env` (it ran Swift before that). The code default is still Whisper-tiny Hinglish, until V4 compares them on recorded clips. With small.en and Kokoro, the first-use download is 345 MB.
- **Models on this device** (Admin → System) lists the active models with their sizes from `manifest.json`. It downloads them into the same caches the workers read, with progress, and can remove them.

**Files.** `api/speech/config.py`, `api/main.py` (the two `say` routes and the start-up warning), `api/professor.py` (`ROMAN_ONLY`, keyed on the engine), `api/speech/lines.py` (`voice.not_heard`), `api/voice/grammar.py` (docstring only), `compose.yaml`, `.env.example`, `web/speech-models.lock`, `web/lib/speech/{client,worker,guard,tts,tts-worker,offline-fetch,player,use-speech}.ts`, `web/next.config.ts`, `web/lib/copy.ts`, `web/components/funda/{speech-card,professor-dock}.tsx`, `web/package.json` (`kokoro-js` 1.2.1 exact), `evals/speech/{transcribe.mjs,score.py}`.

**Checks**

| # | State |
| --- | --- |
| V1 | `api/tests/test_speech_v4.py`: 96 combinations plus unknown values, Indus down and the start-up warning. Passes |
| V2 | The same file, through `docker compose config --services`. Passes |
| V3 | `web/e2e/speech-egress.mjs`, updated for `/speech/say` and the Kokoro voice file. Passed 2026-11-29 in Chrome, first against `next start` with a local API and then against the rebuilt compose stack on :3000: 0 requests to other hosts, warm and fresh context, and the voice file came from our origin. A probe saw Kokoro play 11.6 s of audio with no worker errors |
| V4 | Harness only: `evals/speech/transcribe.mjs` and `score.py stt`. The 50 recordings don't exist yet |
| V5 | Harness only: `score.py confirm`, which exits 1 on any confirm or yes. Synthetic smoke: silence, white noise and a click are all dropped, 0 yeses. The 200 real clips don't exist yet |
| V6 | Not run. There are no T7 recordings yet, so no variants were added. A synthetic en-IN voice gave "ha confirm" and "vapas karo"; they go in only if real recordings repeat them |
| V7 | Not run. It needs the product lead's listening and the slowest team laptop |
| V8 | `web/e2e/speech-fallback.mjs`: Kokoro fails on load, then one line fails. Both pass: captions, no stuck speaking state, and the mic still works |
| V9 | Not written as its own script. `SPEECH_FAKE=1` makes both workers model-free, and the client skips the manifest check |
| V10 | `npm run check:transformers`. Passes (one copy, 3.8.1); the build shares one Transformers.js chunk between both workers |

The web unit tests (the guard and the fetch rewrite) run with `npm run test:unit`.

## 5.14 Hands-free pauses, spoken decisions and announced moves (2026-11-30)

After trying it, the user reported three problems:

1. A thinking pause in hands-free sent half a question to the model.
2. "Allow", "proceed" and their negatives didn't work by voice.
3. Screens opened with no warning.

| Change | Where |
| --- | --- |
| **Endpointing.** The voice detector's ~0.7 s quiet (`VOICE_SILENCE_MS`) now ends a *segment*, not the turn. Each segment is appended to one draft in the text box, never replacing it. The old code replaced it, so only the tail was sent. The draft goes after a wait set by how the words end: 3.0 s if it trails off ("and", "because", "matlab", "aur", a comma, under three words), 1.0 s for a finished question, 1.6 s otherwise, and 0.6 s for a bare command while a card waits. Talking again stops the wait. The student scales every wait on the dock and the You page ("Wait for me": short pauses ×0.7, normal, long pauses ×1.6), saved as `voice_patience` | `web/lib/speech/endpoint.ts`, `professor-dock.tsx`, `p1_instructions.voice_patience` |
| **The send can be seen and stopped.** A ring fills round Send while the draft waits, under "Sending soon. Keep talking to add more, or tap the text to edit." A tap on the text, typing, or "Don't send yet" hands the draft to the student, who then presses Send. Esc, or "cancel" / "never mind" said after some words, drops it. Hold-to-talk now waits 1.2 s with the same ring, so a second press adds to it. Every send clears the draft, which fixes a double send when Enter was pressed inside the old 1.5 s window | same |
| **Voice decisions.** The grammar adds "allow", "proceed", "approve", "kar do" and "chalo" as yes, and "don't allow", "don't proceed", "mat karo", "rehne do" and "nahi chahiye" as no, all as whole utterances only ("how do I proceed with graphs" is still a question). With nothing pending, "allow" asks to approve the change on screen. A plan change keeps its read-back, and only "confirm" applies it. A waiting suggestion card answers "open it", "yes" or "kholo" with its Open, and "stay here", "no" or "not now" with Stay here. One word is enough there, because a move only changes the view and has Back | `api/voice/grammar.py`, `professor.py voice_step`, `VoiceReq.suggestion` |
| **Announce, then move.** Every move shows "Opening plan history…" on a pill at the top of the page, with Cancel and Esc, before it runs: a tapped Open, a spoken "open it", and the opt-in automatic move. The pill stays visible when the dock is folded on a phone. The wait is 450 ms for a tap or voice, and 3 s for an automatic move, which also says "Opening it now" with speech on. The new page eases in over 220 ms, with no motion under reduced motion | `web/lib/copilot/announce.ts`, `components/funda/move-pill.tsx`, `actions.ts useMove` |

**Research behind the numbers:**
- LiveKit's turn handling waits 0.5 s minimum and 3 s maximum.
- AssemblyAI's balanced mode allows 1.28 s of silence at the end of a turn, and its accuracy mode 2.56 s.
- Gemini Live recommends 500–800 ms, and OpenAI's semantic VAD uses an "eagerness" setting. Fixed silence timers are a known complaint about ChatGPT voice.
- About 400 ms is the Doherty threshold. Gmail's Undo send defaults to 5 s.

**Phase 2, not built:** Pipecat Smart Turn v3 (8 MB int8 ONNX, BSD-2) would judge the end of the turn from the audio, if it runs under onnxruntime-web and our CSP.

**Checks:**
- `npm run test:unit`: `endpoint.test.mjs`, `announce.test.mjs`. The first also checks every quick command against `grammar.py`.
- pytest: `tests/test_voice.py` covers the new phrases, allow → read-back → confirm, don't allow, and the suggestion card by voice.
- Browser: `web/e2e/pause.mjs` covers a 1.3 s pause giving one turn with both halves, and a tap stopping the auto-send. `web/e2e/copilot.mjs` covers the pill before a tapped move, Cancel on the pill, and the pill on a phone.

## 5.15 Onboarding by voice (2026-11-30)

The user reported that in onboarding (`/start`) "the voice doesn't work and we can't do anything through the voice". There were four causes:
- The Guide's speaker button made `new Player()`, which defaults to Indus. Indus is off by default, so nothing played.
- Before a student exists, `useSpeech(null)` had no prefs, so speech counted as off and nothing was ever spoken.
- The mic showed on only 3 steps and filled one text box.
- The server's read-backs and quiz questions had no ref, so the by-reference rule kept them silent.

| Change | Where |
| --- | --- |
| **Choice on the first screen.** "Talk me through it" or "I'll read". The tap unlocks audio. Prefs live in this browser (`funda.onboarding.speech`) until finish, then go to the student's prefs | `components/funda/onboard-voice.tsx`, `use-speech.ts localPrefs` |
| **Each step is spoken as it appears**, by reference (`tpl:guide.*`). A new line replaces a stale one. "Say it again" plays a line even with speech off | same |
| **"Say what you see."** Whatever is said acts on the visible controls: labels, runs inside long labels, ordinals ("the second one", "doosra"), quiz letters, "semester 5" or "fifth semester", "my name is …", "six hours a week", and subject plus level ("comfortable with data structures"). Global words: next, back, skip, I don't know, check my answer, repeat, stop, help. A tie asks which one and highlights them. Free words on goals, sharpen and time go to the LLM guide, which reads back for a spoken "yes". Picking never advances: "next" or a tap does | `lib/speech/onboard-voice.ts` (pure, `tests/onboard-voice.test.mjs`), `data-voice-role` and `data-voice-group` on the page |
| **No-match escalates.** The first miss says what to try; the second says "You can also tap it." That follows Google's conversation design guidance on errors. At most about 3 options are read aloud (VUI guidance); more are "on screen" | `api/speech/lines.py onb.*`, `onboarding.py question_say` |
| **Server lines by reference before a student exists.** They're stored as `onb:<draft>:<key>` for owner `draft:<id>`, served only by `GET /onboarding/{id}/say`. That covers the guide's read-back, each check question with its options, and the result | `onboarding.py say_refs`, `spoken.resolve`, `player.ts lineUrl` |
| **One draft hook for the dock and onboarding**, so the pause handling from §5.14 applies in both | `lib/speech/use-draft.ts` |

**Found while testing:** finish could fail with `UNIQUE constraint failed: students.student_id`. The engine's store held an id whose onboarding row was gone, after test runs on a shared database. `_next_id` now skips every id the store holds.

**Checks:**
- `web/e2e/onboarding-voice.mjs` goes through all of onboarding by voice and passes 17 of 17. It covers consent, name, semester, goal, a claim, the whole check by "I don't know" and "next", hours, tone, "build my plan", and the speech choice carrying over.
- `api/tests/test_onboarding_voice.py`: refs resolve only for their own draft, and finish skips taken ids.
- `tests/onboard-voice.test.mjs` has 9 cases.

## 5.16 Spoken replies that stalled after two sentences (2026-11-30)

The user reported that a 5–6 sentence spoken reply said two sentences, went quiet, then said the rest. Measured with `web/e2e/voice-gaps.mjs`: the player's own per-line timings, recorded only with the `funda.debug.voice` flag, and a real spoken turn through the fake mic.

**Cause.**
- The player prepared only one line ahead, and only at the moment a line started (`Player.next`). A line that arrived while another was playing, or a burst of lines arriving together (the tool-loop path sends a reply's sentences all at once), was only made when its turn came.
- Kokoro makes each line all at once, at about real time on this laptop, so that meant seconds of silence.
- Before: two lines queued 2 ms apart, then **4.7 s** of silence between them.

**Fix** (`web/lib/speech/player.ts`, `voice-split.ts`, `use-speech.ts`):

| Change | Effect |
| --- | --- |
| Every queued line is handed to the voice worker as soon as it arrives, up to 6 ahead, in queue order. The worker still makes one at a time, so there's no extra load | the worker never idles while there's text to say |
| Each line goes to the voice in pieces of at most about 50 characters, cut at commas, semicolons and dashes, then before "and/but/because/so". The stored text and its refs are unchanged | the first piece sounds sooner; any silence that remains falls between sentences, not inside one |
| The voice model starts loading when the student presses the mic or turns on hands-free, not on the reply's first line | first sound went from 7.2 s to 3.3 s on a 6-line reply |

**After, on this machine:**
- The 4.7 s stall is gone.
- A 6-line, roughly 52 s answer plays with 0–1.5 s between sentences.
- The voice runs at 1.13× real time in headless Chrome, so some silence between sentences is unavoidable here. The probe's bar is 300 ms when the device is faster than real time, and otherwise 2 s, to guard against the old stall.

**Tried and rejected:**
- 8 WASM threads for the voice. That measured slower (1.88×) than onnxruntime's default of 4.
- 40-character pieces. No better, because each call has a fixed cost.

**The next step** if this isn't enough: Kokoro on WebGPU (fp32 build, about 326 MB), or Indus on the server.

## 5.17 Whisper large-v3-turbo in, Kokoro full precision out (2026-12-02)

The tech lead set a 1.2 GB budget for speech in and out together. Research this day (Svarah, AI4Bharat's Indian-accented English set): base-size Whisper misses about 14 words in 100, medium and large about 7–8. So speech in moves up to the largest Whisper that fits.

| Switch | Build | Download |
| --- | --- | --- |
| `SPEECH_STT=whisper_turbo` | `onnx-community/whisper-large-v3-turbo` q4 (encoder 425 MB + merged decoder 334 MB), `language: "en"` | 760 MB |
| `SPEECH_KOKORO_DTYPE=fp32` | Kokoro-82M `onnx/model.onnx` | 326 MB |
| **Together** | | **~1.09 GB** (test: `test_turbo_and_full_kokoro_fit_the_speech_budget`) |

- **Why q4.** The q8 turbo is 1,085 MB, which leaves no room for the voice. q4f16 (564 MB) needs WebGPU, and our workers run on WASM (CPU).
- **What changed.** `STT_MODELS` entries carry a dtype, sent to the worker in the load message. `models.ts` picks each model's ONNX files by dtype. The older models and Kokoro q8 stay in the image as `.env` switches, and the code defaults are unchanged.
- **Risks to measure.** Turbo's encoder is about 5x small.en's compute, and small.en already took about 1.2 s per segment. Kokoro fp32 on WASM is likely slower than q8, which already ran at 1.13x real time (§5.16). The fallback is `.env`: `SPEECH_STT=whisper_small_en` or `SPEECH_KOKORO_DTYPE=q8`, then `docker compose up -d`.

**Measured on 2026-12-02** (Apple M4, Chrome, `explain.wav`, model already loaded; Whisper encodes a full 30 s window, so the cost per ask hardly depends on how long the student spoke):

| Model | Device | Per ask | Transcript |
| --- | --- | --- | --- |
| Whisper small.en q8 | CPU (WASM) | 3.1–3.7 s | "…with the **called** stack" |
| Whisper turbo q4 | CPU (WASM) | 18.3–19.5 s | right |
| Whisper turbo q4 | WebGPU | 6.6–7.9 s | right |
| Whisper turbo q4f16 (not in the image) | WebGPU | 5.6–6.9 s | right |
| Whisper small.en q8 | WebGPU | 37 s | garbage, a loop of random words: q8 is not safe on WebGPU |

In the app, the first ask took 19–24 s from release to transcript.

| Kokoro, one 6.8 s sentence, CPU (WASM) | Load | Time to make it ÷ time to play it |
| --- | --- | --- |
| q8 | 9.7 s | 0.98–1.21 |
| fp32 | 14.0 s | 0.50–0.53 |

So fp32 is about twice as fast as q8 on CPU, at the cost of a longer first load. Turbo on CPU is too slow for a live conversation on this machine, and a student laptop will be slower still.

- **Image sizes after the change:** web 3.5 GB, api 1.3 GB, pgvector 0.67 GB, adminer 0.17 GB. That's about 5.6 GB, over the PS's 5 GB limit.
- **Caching:** a real Chrome profile cached all 1,088 MB (11.8 GB quota).

**Decision (2026-12-02, after the numbers above): turbo on WebGPU, small.en on CPU.** `whisper_turbo` now ships the q4f16 build (564 MB) in place of q4. The config marks it `device: "webgpu"` with `fallback`: whisper_small_en.
- `resolveStt()` in `lib/speech/client.ts` swaps in the fallback before anything reads `cfg.stt`, so the download size, Admin > System and the worker agree. It does this when the browser has no WebGPU adapter with `shader-f16`.
- If turbo still fails to load on WebGPU, `loadSpeech` loads the fallback in the same worker.
- Speech budget: 564 + 326 = ~0.89 GB on WebGPU, and 252 + 326 = ~0.58 GB on CPU.
- The image size question (above 5 GB) is left for the submission build.

**Checked in the app (2026-12-02, M4, Chrome, `/s/S024`, fake mic with `explain.wav`):**

| Browser | Models it fetched | Release to transcript |
| --- | --- | --- |
| WebGPU on | turbo `encoder_model_q4f16` + `decoder_model_merged_q4f16`, Kokoro `model.onnx` | 5.9 s, words right |
| WebGPU off (`--disable-features=WebGPU`) | small.en `*_quantized`, Kokoro `model.onnx` | 3.3 s ("called stack") |

The first ask on a fresh profile was slower (23.5 s and 8.9 s), because of the one-time GPU setup and the voice model loading at the same moment.

Two bugs found and fixed on the way:
- **A failed STT load looped.** The dock's effect depended on the whole `speech` object, so a failed load retried on every render and spawned a new worker each time, until the tab crashed. Now it doesn't retry after an error, and `loadSpeech` terminates the worker on failure.
- **The API must be rebuilt along with the web image whenever `STT_MODELS` changes.** A stale API served q4 file names that the image no longer had.

Open: in both paths, a second hold-to-talk in the same session gave no transcript within 120 s. It happened while every reply was failing (the OpenRouter key was over its limit), so it's unconfirmed until the key works.

## 5.18 The reflex lane (PRD v2 R-101, 2026-12-02)

A short fixed line plays the moment the student stops talking, while speech-to-text and the model work. The lines are `tpl:reflex.*` in `api/speech/lines.py`: "Okay, one moment.", "Hmm, let me think about that.", "Got it. Give me a second.", "Right, let me see." The product lead owns the wording (VOX-07).

- **When.** Hold to talk: on release, if the guard keeps the clip and it has at least 1.2 s of voice. Shorter clips are commands like "confirm", which answer with their own line. Hands-free: when the draft is sent with at least 4 words. A hold that already played a reflex doesn't play a second one at send.
- **Ready in advance.** The next line is made when the mic is pressed (`primeReflex`, after any barge-in stop). The lines rotate and never repeat back to back (`lib/speech/reflex.ts`, `tests/reflex.test.mjs`).
- **Measured** with `web/e2e/reflex.mjs` (5 holds each): release to first sound p50 **61 ms** on WebGPU and **70 ms** on CPU, against the 1.5 s bar. `speech-egress.mjs`: 0 requests to other hosts.
- **Not covered by a probe:** the hands-free path is unit-tested only.
- **Probe gotcha.** `explain.wav` is 6 s of speech and then 20 s of silence. A second hold in the same session records the silence, and the guard rightly drops it. That was the "second hold gives no transcript" in §5.17, so it wasn't a product bug. `reflex.mjs` loops `ask.wav` instead.

## 5.19 Parakeet, Supertonic 3, WebGPU and the speech lab (2026-12-03)

The judging machine has no GPU (linux/arm64, 8 cores), so speech-to-text has to be fast on a CPU. The speech budget is 1.5 GB per device.

**What changed**
- **Speech to text: Parakeet TDT 0.6B v2 int8** (NVIDIA, CC-BY-4.0; ONNX by ysdede; 661 MB) through parakeet.js 1.4.4 (MIT). Set with `SPEECH_STT=parakeet`. It runs on the CPU on every device.
- **A second voice: Supertonic 3** (Supertone, OpenRAIL-M weights, 398 MB). Set with `SPEECH_TTS=supertonic`. The browser code (`lib/speech/supertonic.ts`) is a port of Supertone's MIT helper; their repo was archived in Sept 2026.
- **The voice runs on WebGPU by default** (`SPEECH_TTS_DEVICE=webgpu`). Without WebGPU, or if loading fails, it uses the CPU (`lib/speech/tts.ts`).
- **Image sets** (`SPEECH_MODELS`, a build arg):
  - `lean` (the default): Parakeet + Kokoro fp32.
  - `lean-supertonic`: Parakeet + Supertonic.
  - `all`: every model.
  - `none`: no models.
- **Admin > Speech lab** (`/admin/speech`): try any model in the image, on CPU or GPU, and time it. `e2e/speech-bench.mjs` drives it.

**Gotchas**
- **parakeet.js 1.4.4 ignores `wasmPaths`** and points onnxruntime-web at jsDelivr. The page's CSP blocked it ("Failed to fetch", with no request on the network). The STT worker now rewrites that URL to `/speech/ort-parakeet/` (`offline-fetch.ts`). That folder must hold the **jsep** build, because its default bundle loads that build.
- **parakeet.js takes every core by default** (10 on an M4). Capping it at 4 threads cut a 3 s question from 1.3–1.6 s to 0.8–1.0 s.
- **The voice worker caches lines by text.** The lab passes `fresh` so its timings measure the model, not the cache.

**Measured on an M4, Chrome, the browser path.** Timings are per question; RTF is how long the audio took to make divided by how long it plays.

| Model | CPU | WebGPU |
| --- | --- | --- |
| Parakeet, 3 s question | 0.8–1.0 s (native sherpa-onnx: 0.12 s) | 1.8–2.1 s (int8 runs mostly off the GPU) |
| Whisper small.en, 3 s question | 6.0–6.3 s | n/a (q8 gives garbage on WebGPU) |
| Kokoro fp32 voice | RTF 1.1–1.3 | RTF 0.25–0.3 |
| Kokoro q8 voice | RTF 1.6–1.8 | n/a |
| Supertonic 3 voice, 5 steps | RTF 0.66–0.75 (native: 0.3) | RTF 0.05 (0.3–0.45 s a line) |

- **Reflex line** (release to first sound): p50 60 ms on GPU, 62 ms on CPU only.
- **Egress:** 0 requests to other hosts.

**Image size (arm64), lean:**

| Image | Size |
| --- | --- |
| web | 2.44 GB, of which 1.08 GB is speech |
| api | 1.30 GB |
| db | 0.67 GB |
| adminer | 0.17 GB |
| **Stack** | **about 4.57 GB** |

With `all`, the web image is 5.2 GB, so `all` is for testing only.

**Open**
- **CPU voices run slower than real time in the browser.** On a GPU-less machine, Kokoro's RTF is above 1, so the pieces of a line arrive with gaps between them.
- **The fix is to make the voice on the server, natively,** as the 6.2 demo spike did, streamed sentence by sentence. Native Supertonic runs at RTF 0.3 on 4 threads.

## 5.20 The voice moves to the server (2026-12-03)

**Why.** In the browser, on a laptop without a GPU, Kokoro ran slower than real time (RTF 0.6–1.3, depending on the run). The student heard gaps between the pieces of a line. Each browser also downloaded 0.3–0.4 GB and waited for the model to load. The 6.2 voice demo spike (`origin/wbs/6.2-voice-tts-demo`, `professor/voice-tts-demo/`) had none of this, because it:
- made the voice on the server, natively;
- loaded each model once, with a warm-up line;
- streamed the reply a sentence at a time, cutting the first piece early at a comma.

We took all three. We did **not** take its speech input, Chrome's `SpeechRecognition`, which sends the student's audio to the browser maker's servers (PS §5). Our speech input stays Parakeet, in the browser.

**What changed**
- **A new `tts` container** (`prototype/tts/`) runs Supertonic 3 and Kokoro-82M on onnxruntime alone, with no PyTorch.
  - It uses the same model files and SHA-256s as the web lock, fetched at build.
  - It loads and warms up both engines at start, with 4 threads each (`TTS_THREADS_*`) and compose `cpus: 8`, like the judging machine.
  - `POST /tts/stream` returns 24 kHz 16-bit PCM, one sentence per chunk, which is the same contract as Indus's `voice` container.
  - The 64 MB cache and the 503-after-5-s rule are as before.
- **API settings.**
  - `SPEECH_TTS_WHERE=server` is the default, and `SPEECH_TTS=supertonic` is now the default voice.
  - If the container is down, the same voice runs in the browser, provided the image has it (`fallback_from: "server"`). Otherwise the line shows as captions.
- **Playground endpoints:** `GET /api/admin/speech/server` and `POST /api/admin/speech/say`, which takes any text up to 400 characters and has `fresh` set so it times the model, not the cache.
- **Browser.** `ServerSource` (formerly `IndusSource`) fetches lines ahead, one at a time and in order. While line n plays, line n+1 is already arriving. Fetching each line only when its turn came had left 0.5–0.8 s of silence between lines.
- **Web image.** `SPEECH_MODELS=lean` now carries Parakeet only. `lean-kokoro` and `lean-supertonic` add a browser voice as a fallback.
- **Admin > Speech lab** offers "Supertonic 3, voice F1/M1, on the server" and "Kokoro-82M, on the server", with the server's threads and load time.

**Measured on an M4, Chrome with WebGPU off, Docker on Linux arm64** (the judges' platform). Times are per line, from `e2e/speech-bench.mjs`.

| Voice | First sound | Whole line (6–8 s of audio) | RTF |
| --- | --- | --- | --- |
| Supertonic 3 F1, server | 0.40–0.67 s | 1.2–1.5 s | 0.18–0.23 |
| Supertonic 3 M1, server | 0.36–0.59 s | 1.1–1.3 s | 0.17–0.19 |
| Kokoro af_heart, server | 0.49–1.1 s | 1.7–2.5 s | 0.34–0.41 |
| Supertonic 3 F1, browser CPU | 1.2–1.7 s, plus 5.4 s to load | 2.3–2.9 s | 0.36–0.42 |
| Kokoro fp32, browser CPU | 1.8–2.5 s, plus 6.0 s to load | 3.5–4.4 s | 0.58–0.69 |

- **Gaps** (`e2e/voice-gaps.mjs`): the longest silence inside a spoken reply is 53 ms, against a 300 ms bar. Before the fetch-ahead fix, it was 0.5–0.8 s.
  - The script now reports the wait between the reflex line and the reply on its own line (3.2–3.4 s, the model writing) and doesn't hold it to the bar.
- **Parakeet, re-timed** (CPU-only Chrome, after the voice moved off the browser): 0.37–0.76 s for a 3 s question and 3.2–3.9 s for the 26 s clip (RTF 0.12–0.25). The first load takes 8.8 s.
- **Reflex line:** p50 66 ms.
- **Egress:** 0 requests to other hosts. The `tts` container's `egress_check.py` shows no connections.

**Image sizes, arm64**

| Image | Unpacked on disk | `docker image ls` | Compressed |
| --- | --- | --- | --- |
| web (lean, Parakeet only) | 1.14 GB | 1.82 GB | 0.62 GB |
| tts | 1.16 GB | 2.04 GB | 0.82 GB |
| api | 0.96 GB | 1.30 GB | 0.29 GB |
| db | 0.48 GB | 0.67 GB | 0.16 GB |
| adminer | 0.11 GB | 0.17 GB | 0.05 GB |
| **Stack** | **3.85 GB** | 6.0 GB | 1.94 GB |

On Docker's containerd store, `docker image ls` adds the compressed layers to the unpacked ones, so it counts each image about twice. The organisers haven't said which measure the 5 GB limit uses (`docs/organiser-answers.md`). The stack is under 5 GB unpacked and compressed, and over it only by the `ls` figure. If that figure turns out to be the one that counts, dropping Kokoro from `tts` (`TTS_ENGINES=supertonic` and its model rows) saves about 0.4 GB.

**Licences**
- Supertonic 3 weights are OpenRAIL-M; their LICENSE ships in the image, and their use restrictions apply.
- Kokoro-82M is Apache-2.0.
- kokoro-onnx is MIT. Its phonemiser, espeak-ng, is GPL-3.0 and ships as a separate shared library (espeakng-loader).

**Open**
- The voice is English only.
- The CPU cost is on our server: one line at a time per voice. With several students at once, a line waits up to 5 s and then shows as captions.

**Trimmed to the final pick (2026-12-03, later).** The judged build is Parakeet in the browser and Supertonic 3 on the server, so the images now carry only what those two use:

| Cut | Where | Saved, unpacked |
| --- | --- | --- |
| scipy: Supertonic's 44.1 kHz to 24 kHz resampling is now an FFT in numpy (`_resample`, tested on a 440 Hz tone) | tts image | 0.14 GB |
| Transformers.js's runtime (`public/speech/ort/`): lean has no Whisper, Moonshine or browser voice | web image | 0.02 GB |
| The hands-free detector's unused runtimes (jsep, jspi, asyncify) and the old Silero model: MicVAD loads only `onnxruntime-web/wasm` and model v5 | web image | 0.07 GB |

| Image | Unpacked | `docker image ls` |
| --- | --- | --- |
| web (lean) | 0.98 GB | 1.56 GB |
| tts (Supertonic only) | 0.68 GB | 1.17 GB |
| api | 0.98 GB | 1.30 GB |
| db, adminer | 0.59 GB | 0.84 GB |
| **Stack** | **3.23 GB** | **4.87 GB** |

The voice is unchanged: first sound 0.40 to 0.56 s at 5 steps, 554 MB of RAM. Speech alone (Parakeet's files and the tts image) is now about 1.35 GB unpacked. A second pass removed what the bundler and base packages left behind: the speech runtimes the bundler also copies into `.next/static/media` (45 MB; the app loads them from `/speech/`), sharp (46 MB; no page uses `next/image`) and onnxruntime's model-conversion helpers in tts (9 MB). Each is deleted in the build stage, since deleting in a later layer saves nothing. Checked after: Parakeet transcribes both clips, the server voice speaks, hands-free passes `e2e/hands-free-states.mjs`, and no request leaves for another host. The stack is now under 5 GB by every reading. What's left is npm, yarn and corepack in the Node base image (24 MB), which only a different base image would remove.

## 5.21 Voice on the base (T176, Voice-1, 2026-12-03)

Voice-1 (DECISIONS §6, 2 Dec) put voice back in scope; which models ship is still the tech lead's call, with this work as the input. Branch `wbs/3.9-voice`, from `wbs/6.4-unified-backend`, carries §5.19 and §5.20 by path: Parakeet in the browser, Supertonic 3 in the `tts` container. Only four files had changed on both sides (`main.py`, `compose.yaml`, `.env.example` and the dock), and each took only the speech hunks.

**Egress with voice on and off** (`prototype/api/tests/test_egress_voice.py`, on test_egress's socket guard):

| Check | Result |
| --- | --- |
| Voice on, a stand-in tts on loopback: config, prefs, fixed lines, the voice stream, the lab, a spoken turn | Only loopback contacted; audio streams through the proxy |
| Voice on, compose's `tts` host name | `tts` is the only host tried beyond the database |
| Voice off (`SPEECH=off`) | The voice server is never contacted |
| A planted call to an outside host | Caught: the test fails |
| Images | Weights pinned by commit and SHA-256; `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; no network library in the voice server |
| Browser, `e2e/speech-egress.mjs`, warm and cold cache | 0 of about 78 requests to other hosts; Parakeet heard the question; the reply played as 2 server voice lines |
| Inside the tts container, and again with `--network none` | 5.45 s of speech, no connections |

Also on the base: hands-free passes `e2e/hands-free-states.mjs`, and the reflex line starts 65 ms after the mic is released (p50 of 5, bar 1.5 s).

**For the tech lead:**
- `professor._instr` adds "Roman script only" for Kokoro alone; Supertonic speaks English only too, so a Devanagari reply would stay silent. One line in `professor.py` (`in BROWSER_TTS`). The test is a strict expected failure until then.
- The base's own `test_egress_no_outbound` fails on the untouched base too: the code now makes a `probe` model call that the test's fake provider doesn't know, so the turn falls back to notes and the route check fails. Not voice.
- `test_egress.py`'s allowed hosts don't list `tts`; the voice test adds it for itself.
- T176 says off by default. The base already shipped speech on (`SPEECH=local`, `SPEECH_DEFAULT_ON=on`) before this work; `SPEECH=off` turns every control off. Which default ships is the tech lead's call.

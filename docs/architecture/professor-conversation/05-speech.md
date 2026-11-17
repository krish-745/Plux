# Part 5: speech in and out

"Speech" here means audio. The PRD's "voice" (Warm, Crisp, Strict) is tone and lives in part 3.

This part needs a decision from both leads before any code. Everything after §5.2 is written so that the build is the same whichever option they pick.

## 5.1 The constraint

- PS section 6: "No other network calls: no outbound calls except to the configured model provider."
- `docs/ps-checklist.md` lines 57-58: browser speech recognition sends audio to a third party, so it stays off; "Speech, OCR, video and avatars can't use a third-party service. Use the provider through LiteLLM, or a small CPU model inside compose."
- PRD scope (`docs/product/scope.md`): speech in and out is listed under Later, "if it can run within the network rule". The PS itself asks for no speech feature.
- LiteLLM and Sarvam, checked in the installed package [pkg]: Sarvam is registered as a chat provider only (`sarvam/sarvam-m`, base `https://api.sarvam.ai/v1`, header `api-subscription-key`, listed at 8,192 input tokens). There is no Sarvam speech-to-text or text-to-speech route. An open upstream pull request adds newer Sarvam chat models and no speech [docs: github.com/BerriAI/litellm/pull/49792, unverified status].

So a browser or server that calls Sarvam's speech endpoints is an outbound call to a service other than the configured model provider, unless Sarvam is the configured provider.

## 5.2 Options

| # | Option | Within the PS rule? | Quality for Indian English, Hindi, Hinglish | Cost to build | Risk |
| --- | --- | --- | --- | --- | --- |
| A | Sarvam speech as a dev and demo feature, **off in the submitted compose** | Yes, because it is off. The egress test stays green | Best of the four [docs: Sarvam targets code-mixed speech] | 2 to 3 days | Judges running the image hear nothing. Show it in the video and label it as Later |
| B | Speech through the **configured provider** with LiteLLM's `transcription()` and `speech()` [pkg] and two more env vars | Yes, when `LLM_API_BASE`'s provider also serves speech | Depends on the provider the judges set | 2 to 3 days, same code as A | Many chat providers and routers have no audio endpoints. Needs a startup probe and a clean "no speech here" path |
| C | **Sarvam as the configured provider** for chat and speech, with speech wrapped as a LiteLLM custom provider (`CustomLLM` [pkg]) | Yes on its face: one provider, all calls through the LiteLLM library | Speech best; chat must then be a Sarvam model | A + 1 day for the wrapper | The whole product was tuned on another model. LiteLLM's listed Sarvam chat window is 8k. Re-running every eval on a new model, three weeks out |
| D | **Small CPU models inside compose** (for example a Whisper-family model for input and a Piper-class voice for output) | Yes, always | Weakest on Hinglish and on Hindi voices | 3 to 5 days plus tuning | Image size against the 5 GB cap, CPU latency, another container (stream 7) |

**Recommendation: build the port in §5.3 with adapters for A and B. Ship with speech off by default. Decide C or D only if the leads want speech inside the judged image.**

Why: A and B share all of their code, differ by one adapter, and neither can break the submission. B gives a compliant path for free when the judges' provider has audio. C trades the tuned chat model for speech, which puts 85% of the rubric at risk for a feature the PS does not score. D is the only always-compliant route with speech on, and it is the most work for the worst sound.

Who decides: both leads (it is a scope and rubric trade-off, and it changes the egress posture).

## 5.3 One port, three adapters

```python
# prototype/api/speech/port.py
class SpeechPort(Protocol):
    def available(self) -> dict            # {"stt": bool, "tts": bool, "languages": [...], "voices": [...]}
    def transcribe(self, audio: bytes, mime: str, language: str | None) -> Transcript   # text, language, confidence
    def synthesize(self, text: str, language: str, voice: str) -> Audio                 # bytes, mime
```

| Adapter | `SPEECH` value | Calls | Notes |
| --- | --- | --- | --- |
| `off` | `off` (default) | nothing | `available()` is all false. The mic never renders |
| `litellm` | `provider` | `litellm.transcription(model=STT_MODEL, …)`, `litellm.speech(model=TTS_MODEL, …)` with the same `LLM_API_KEY` and `LLM_API_BASE` | Option B. LiteLLM's speech call returns the whole clip, not a stream [docs: docs.litellm.ai/docs/text_to_speech] |
| `sarvam` | `sarvam` | Sarvam REST through a `CustomLLM` handler registered in the door, so that it is still a LiteLLM call | Options A and C. Uses `SPEECH_API_KEY` in option A, `LLM_API_KEY` in option C |
| `local` | `local` | An in-compose service | Option D. Not designed further here |

Rules:

- All three go through `prototype/api/modeldoor/`: new call types `stt` and `tts`, with the door's log row, daily cap, fake mode and tracing. In fake mode `transcribe` returns a fixed sentence and `synthesize` returns a short silent clip, so tests need no network.
- **Startup probe.** With `SPEECH` not `off`, run one tiny `tts` and one `stt` call. If either fails, `available()` reports false for it and the UI hides the control. No error reaches the student.
- **The egress test gets a second case**: with `SPEECH=off` (the submitted default) no speech host is ever contacted.
- New env vars in `.env.example`, all optional: `SPEECH`, `STT_MODEL`, `TTS_MODEL`, `SPEECH_API_KEY`, `SPEECH_LANGS`, `SPEECH_VOICE`.
- Audio is never written to disk, never logged, never traced (D015 already bans audio in traces). The transcript is stored as the turn text, like typed text.

## 5.4 Tier 1: push to talk, sentence by sentence

Half duplex. The student holds a button, speaks, releases. The Professor's reply streams as text (part 2 §2.7) and is spoken one sentence at a time.

```
Browser                               API                                   Speech adapter      Model (LiteLLM)
 hold mic, record
 release ── POST /api/speech/stt ───▶ door.stt ───────────────────────────▶ transcribe
          ◀── {text, language, conf} ─
 show transcript in the input (editable for 1.5 s, then sent)
 ── POST /api/professor/turn/stream {modality:"speech", …} ───────────────────────────────────▶ stream
          ◀── ack, status
          ◀── sentence n=1 ─────────── (validated; shown as text at once)
 ── GET /api/speech/tts?turn_id=…&n=1 ▶ speakable(sentence 1) ─ door.tts ─▶ synthesize
          ◀── audio/mpeg ────────────
 play; fetch n=2 while n=1 plays …
          ◀── final
```

**Decision PC-15. Text and audio are separate streams. The text stream is the source of truth; audio is fetched per sentence by id.**

| Choice | Decision | Rejected, and its cost |
| --- | --- | --- |
| One stream or two | Two. Sentences arrive on the turn stream; the client asks for each sentence's audio by `(turn_id, n)` | Audio inside the turn stream as base64. Text would wait behind audio, a speech failure would break the turn, and muting would still pay for synthesis |
| What the audio route accepts | Only a turn id and a sentence number. The server looks up the validated sentence | Accepting text from the client. Any page script could make the product speak anything, on our key |
| Spoken form | Made by code from the displayed sentence: `speech.speakable()` | A second "speak" field written by the model. More tokens on every turn, and two texts that can disagree |
| Same thread as typed chat? | Yes. `p1_turns.modality='speech'` | A separate speech history. The Professor would forget across modes |
| Sending the transcript | Shown in the input first; sent after 1.5 s unless edited | Sending at once. Recognition errors on course codes are common and the student should see them |
| Approvals | A spoken "yes" never approves a plan change or confirms a memory. Those need a tap | Mis-hearing must not change the plan |
| Captions | Always on. The text is the reply; the audio is a reading of it | - |
| Interrupting | A Stop button: stop playback, drop queued audio. The text reply still completes and is stored | Barge-in by speaking, which needs tier 2 |

`speakable(text, language)` in `prototype/api/speech/normalise.py`, pure code, with golden tests:

- Strip markdown, backticks and citation markers (`[N1]`).
- Code spans and blocks become "the code on screen". LaTeX becomes a short spoken form for the simple cases (fractions, powers, subscripts) and "the formula on screen" otherwise.
- Course codes are spaced for reading ("C S X zero six"), and followed by the course name on first mention.
- Numbers, percentages and ranges are spelled the way the language reads them.
- Sentences over 240 characters are split at a clause boundary. Provider limits per request apply (Sarvam lists 2,500 characters [docs]).

When the turn's `modality` is speech, V carries one extra line, placed last so the cached prefix is unchanged:

```
The student is listening, not reading. Answer in at most 3 short sentences. No lists, no symbols, no code.
Say a course by its name. If the answer needs a formula or code, say it is on screen and keep it to one line there.
```

Audio caching: key `sha256(speakable text, voice, model)` in a small table or the door cache. The step introductions in onboarding and the fixed nudge templates then cost one synthesis each, ever.

Routes:

| Route | Body | Returns |
| --- | --- | --- |
| `GET /api/speech/config` | - | `available()` plus the student's saved language and voice |
| `POST /api/speech/stt` | multipart audio, at most 30 s and 2 MB; `language?` | `{text, language, confidence}` |
| `GET /api/speech/tts` | `turn_id`, `n` | Audio bytes. 404 if the sentence does not exist or speech is off |

Browser:

- `MediaRecorder` gives WebM/Opus in Chromium and Firefox and MP4/AAC in Safari. Send what the browser produces with its MIME type; check each adapter accepts both, or transcode on the server.
- The Next proxy reads every request body with `req.text()` and forwards only `content-type` [code: `prototype/web/app/api/[...path]/route.ts`]. That corrupts binary uploads. For the speech routes forward `req.arrayBuffer()` and keep the multipart boundary in the header, and pass `audio/*` responses through untouched.
- Audio playback must be unlocked by a user gesture on mobile Safari. The mic press is that gesture: create the audio context then.
- New files: `prototype/web/lib/use-speech.ts` (record, queue, play, stop), a mic button and a speaker toggle in `professor-dock.tsx`. The mic renders only when `/api/speech/config` says input is available.
- Settings on You (part 3 §3.9): speech on or off, language, voice. Off by default for every student.

Where the Professor speaks without being asked: only the nudges of part 4 §4.5 and the onboarding step lines, only with speech turned on by the student, and each at most once.

Latency expectation for tier 1: recognition of a short clip, then first sentence from the model, then synthesis of one sentence. About 1.5 to 2.5 s from release to first audio [docs, estimate]. Good enough for a spoken explanation, slow for back-and-forth.

Tests first:

1. `speakable()` golden file: 40 input and output pairs, English, Hindi and mixed, with code, maths and course codes.
2. With `SPEECH=off`: `/api/speech/config` is all false, `/api/speech/tts` is 404, and the egress test sees no speech host.
3. Fake adapter: a spoken turn stores `modality='speech'`, streams sentences, and each `(turn_id, n)` returns audio; an unknown `n` is 404.
4. The audio route refuses any attempt to pass text.
5. A spoken "yes" to a Change card leaves the proposal `proposed`.
6. A transcript carrying an injection string is handled by `guard()` exactly as typed text is (add a `speech` channel to `evals/injection/`).
7. With a real adapter and consent-free synthetic clips: word error rate on 20 recorded sentences heavy in course codes and Hinglish. Record it; set a bar after the first run.

## 5.5 Sarvam specifics (verify each at the URL before coding)

All [docs], gathered on 2026-11-17 from docs.sarvam.ai. Model names move quickly there.

| Item | Reported | Check at |
| --- | --- | --- |
| Auth | Header `api-subscription-key` (matches LiteLLM's entry [pkg]) | docs.sarvam.ai/api/getting-started |
| Speech to text, REST | `POST https://api.sarvam.ai/speech-to-text`, multipart, clips under 30 s; models in the `saaras` family; a `mode` choice that includes code-mixed output; language auto-detect | docs.sarvam.ai/api/getting-started/models |
| Speech to text, live | A WebSocket taking 16 kHz mono PCM in 100 ms chunks, with speech-start, speech-end, partial and final events | docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/realtime-streaming |
| Text to speech, REST | `POST https://api.sarvam.ai/text-to-speech`, JSON in, base64 audio out, up to 2,500 characters; models in the `bulbul` family; no word timestamps | docs.sarvam.ai/api/api-guides-tutorials/text-to-speech |
| Text to speech, live | A WebSocket with config, text, flush and ping messages; first audio claimed under 250 ms | same |
| Price | About ₹30 per hour of recognition and ₹10 per 10,000 characters of speech; a ten-minute spoken session lands near ₹6 | docs.sarvam.ai/api/getting-started/pricing (two pages disagreed on chat prices) |
| Data | Retention is configurable down to zero for the model APIs; the default was reported as indefinite | docs.sarvam.ai/api/platform/data-retention. Set zero retention and get it in writing before any real student speaks |
| Agent frameworks | Official plugins for LiveKit Agents and Pipecat | docs.sarvam.ai/api/integration |

## 5.6 Tier 2: live, interruptible speech (later, and only after tier 1 is used)

What changes: audio goes up continuously over a WebSocket, the provider's voice-activity events mark turn ends, partial transcripts drive captions only, synthesis runs over a pre-opened socket, and the student can interrupt by speaking.

| Question | Position |
| --- | --- |
| Cascade or a speech-to-speech model? | Cascade (recognition → our pipeline → synthesis). The Professor's value is the checked, grounded text pipeline; a speech-to-speech model bypasses the fact check, the leak check and the citation check |
| Transport | A WebSocket through our API first. WebRTC (LiveKit, or Pipecat's small WebRTC transport) handles echo and jitter better but adds a media server or a framework, and a media server is another outbound hop to justify |
| Framework | Pipecat is the lighter fit (Python, has a Sarvam service, a transport with no media server) [docs]. Hand-rolling is reasonable for tier 2's first cut because our pipeline is already sentence-streamed |
| Interruptions | On speech start while the Professor is speaking: stop playback, cancel synthesis, let the text turn finish. Store `spoken_upto` (the last sentence fully played) on the turn; context for the next turn uses the spoken prefix plus "(interrupted)" |
| Turn ends | The provider's voice activity first. Add a turn-end model only if students are cut off mid-thought |
| Through LiteLLM? | LiteLLM has a realtime route [pkg: `realtime_api`], not checked for Sarvam. A live socket to Sarvam is a direct connection unless wrapped. Same decision as §5.2 |
| Target | Under about 0.9 s median from end of speech to first audio [docs: Sarvam's suggested targets] |

Effort: a week or more, most of it audio plumbing and interruption testing. Not before the submission.

## 5.7 Pitfalls collected from the research

1. Model names on Sarvam change every few weeks. Read them from env, never from code (the PS rule covers this anyway).
2. Assuming LiteLLM covers Sarvam speech. It does not.
3. The live recognition socket wants raw PCM, not the WebM a browser records.
4. Synthesis has no timestamps, so highlighting words in time with speech is not available. Highlight per sentence, which the stream already gives.
5. Reading markdown, code or LaTeX aloud. Everything goes through `speakable()`.
6. Mobile Safari will not play audio that was not started by a gesture.
7. Default data retention at the provider.
8. A recognition error on a course code. Show the transcript before sending; let the router's code regex catch near-misses and ask.
9. Spoken approvals.
10. Students under 18 and recorded speech: audio is personal data. Consent wording is the product lead's and needs a legal read before a pilot.

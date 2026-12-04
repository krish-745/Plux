# Voice: speech-to-text, text-to-speech and the voice list (T176)

Area: 07-voice-stt-tts. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 7 runtime-and-platform (tech-3); stream 1 product-and-ui (product-lead).

T176 (tech-3) owns stt/tts. Persistence run found no audio upload route; speech routes only set prefs, mark spoken-upto and stream TTS. `GET /api/speech/*` and `/speech/say|tts` are used by prototype/web (reference, not shipped) but frontend/ has no caller (intended). Draft contract is thin: no 'new' row exists, so the owner drafts it from T176.

## Field additions on existing routes

- POST /api/students/{sid}/speech: model and effort choice (row 115) and a voice list on GET /speech (rows 116, 117).

## Also

- No write route today for: voice audio upload / recording. Evidence: no audio upload route; speech routes set prefs, mark spoken-upto and stream TTS only

## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)

| label | verdict | status | UI element | missing / dropped | file:line |
|---|---|---|---|---|---|
| intended + reference | shape-gap | confirmed | Mute / speaking speed / voice | speed (no field in speech settings) | frontend/src/base/LearnBoard.tsx:1251 |
| intended | missing-route | planned(tech-3/T176) | Talk: speak to Plux, TTS reply | Base has GET speech/tts and say; no stt route. | frontend/src/base/LearnBoard.tsx:1069 |
| intended | missing-route | planned(tech-3/T176) | Hold-to-talk voice answer |  | frontend/src/mvp/ArenaScreen.tsx:536 |
| intended + reference | shape-gap | confirmed | Just talk full screen (voice orb), voice states, spoken-up-~ | stt (no route); tts via GET /api/speech/tts exists | frontend/src/agent/VoiceRoom.tsx:53 |
| intended | missing-route | new | Not-sure talk (enjoy/tried/afraid) -> 2-3 trial journeys | Only lead='not_sure' is stored; the talk and trials have no route (no~ | frontend/src/mvp/Unsure.tsx:39 |
| intended + reference (prototype/web/app/start/page.tsx:189) | shape-gap | confirmed | Choose model / effort / language | model and effort selection (no write route; /speech takes speech_lang~ | frontend/src/mvp/YouMore.tsx:402 |
| intended + reference (prototype/web/lib/speech/use-speech.ts:129) | shape-gap | confirmed | Voice list and picked voice | voice list | frontend/src/mvp/VoicePick.tsx:15 |
| intended + reference (prototype/web/app/start/page.tsx:189) | shape-gap | confirmed | Pick a voice | voice id (speech takes voice_mode, speech_on, speech_lang, speech_lig~ | frontend/src/mvp/VoicePick.tsx:15 |

Unverified rows in this area (no live sample, not a finding): 2.

Done when: T176 stt and tts routes have a persistence round-trip test (audio in, transcript stored or discarded as the consent says, restart, still there); `scripts/contract-check.sh` is green; the voice rows above re-judge `ok`.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.

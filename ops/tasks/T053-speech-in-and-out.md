---
id: T053
type: task
owner: tech-3
status: open
stream: 6
feeds: [1, 2]
assigned_by: tech-pm
links: [VOX-01, R-101, R-102, R-103, R-104, R-105, PRN-03, 04g]
updated: 2026-12-01
---
# T053: Speech to text and text to speech on CPU, behind a flag

One-day plan: `ops/handoffs/2026-12-01-tech-pm-one-day-plan.md`. Start after T050's skeleton and guardrails are green. The PRD allows voice as a demo video only if it slips.

**Do:** CPU speech-to-text and text-to-speech from the `wbs/6.2-voice-tts-demo` spike, Hinglish tuning from it, one endpoint pair in the contract file, a flag that turns voice off.

**Done when:**
- A spoken turn goes through the same guard and claim validator as a typed one (PRN-03), shown by a test.
- Weights are baked into the image with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; the egress test passes with voice on.
- The speech image part is at most about 1.2 GB of the 5 GB total.
- Latency is measured and written down (the 400 ms reflex target is not yet measured).


## Note from tech-pm, 2026-12-01

Your endpoint pair is in `docs/architecture/v2-contracts-2026-12-01.md` section 3.1 (`POST /api/plux/voice/stt`, `POST /api/plux/voice/tts`, 503 when the flag is off), on `wbs/2.5-prototype-1-1`. Edit it there if it doesn't fit the spike.

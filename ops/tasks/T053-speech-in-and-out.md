---
id: T053
type: task
owner: tech-3
status: superseded
superseded_by: [T176]
stream: 6
feeds: [1, 2]
assigned_by: tech-pm
links: [VOX-01, R-101, R-102, R-103, R-104, R-105, PRN-03, 04g]
updated: 2026-12-01
---
# T053: Speech to text and text to speech on CPU, behind a flag

> **Superseded on 2 Dec 2026 by [T176](T176-phase-l-voice.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

One-day plan: `ops/handoffs/2026-12-01-tech-pm-one-day-plan.md`. Start after T050's skeleton and guardrails are green. The PRD allows voice as a demo video only if it slips.

**Do:** CPU speech-to-text and text-to-speech from the `wbs/6.2-voice-tts-demo` spike, Hinglish tuning from it, one endpoint pair in the contract file, a flag that turns voice off.

**Done when:**
- A spoken turn goes through the same guard and claim validator as a typed one (PRN-03), shown by a test.
- Weights are baked into the image with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`; the egress test passes with voice on.
- The speech image part is at most about 1.2 GB of the 5 GB total.
- Latency is measured and written down (the 400 ms reflex target is not yet measured).


## Note from tech-pm, 2026-12-01

Your endpoint pair is in `docs/architecture/v2-contracts-2026-12-01.md` section 3.1 (`POST /api/plux/voice/stt`, `POST /api/plux/voice/tts`, 503 when the flag is off), on `wbs/2.5-prototype-1-1`. Edit it there if it doesn't fit the spike.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T050](T050-plux-v2-agent-skeleton-and-guardrails.md) and approved voice/image scope

**Voice, with a complete text path**

**Rows:** R-100 R-101 R-102 R-103 R-104 R-105. **Owner:** tech-3; both leads resolve judged image vs video-only scope (Q-VOICE).
- Goal/boundary: opt-in CPU speech helps without silently approving a plan. Reuse `6020fc62` spike; code owns turn interruption, consent and one tapped confirmation, model speaks only allowed text. No external speech service.
- Paths/base: `prototype/api/plux/*` with tech lead and stream 7 containers by owner; T050/T008/T062, product lead owns `/mvp` controls. No UI assignment to tech-3.
- Check B→F: 30 approved phrase fixtures covering Indian English/Hindi/Hinglish; report WER, realtime factor, size and paired text quality. First audio <1.5 s p50, barge-in <300 ms and unheard tail absent in store; spoken “yes” causes zero acceptance; Hinglish reply but English teaching, 5-question rubric mock works with mic off and any rubric weight is separately calibrated. Run voice-on/off egress, no-provider fallback and CPU image budget. Unavailable offline weights => text mode works; not a voice pass.
- Handoff: UX/Engineering. Go/no-go, platform measurements, privacy/cancel/text fixture examples. Fallback run text-only end-to-end and report blocked voice scope, don't cut it.

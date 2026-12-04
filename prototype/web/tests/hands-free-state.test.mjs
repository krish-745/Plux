// Hands-free shows one state at a time (2026-11-30). Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { bargeIn, BARGE_MIN_MS, handsFreeView, IDLE_PAUSE_MS, shouldIdlePause } from "../lib/speech/hands-free-state.ts"

const base = { on: true, error: null, paused: null, voiceSince: null, transcribing: false, sendAt: null, held: false,
               thinking: false, speaking: false, now: 10_000 }
const view = (over) => handsFreeView({ ...base, ...over })

test("off shows nothing", () => assert.deepEqual(view({ on: false, voiceSince: 1 }), { kind: "off" }))

test("on and quiet is listening, never blank", () => assert.equal(view({}).kind, "listening"))

test("speech shows hearing at once, with when it began", () =>
  assert.deepEqual(view({ voiceSince: 9_500 }), { kind: "hearing", since: 9_500 }))

test("a segment being written down shows transcribing", () => assert.equal(view({ transcribing: true }).kind, "transcribing"))

test("the send wait counts down in whole seconds and never shows 0", () => {
  assert.deepEqual(view({ sendAt: 12_400 }), { kind: "sending", secondsLeft: 3 })
  assert.deepEqual(view({ sendAt: 10_050 }), { kind: "sending", secondsLeft: 1 })
})

test("talking during the send wait shows hearing, not sending", () =>
  assert.equal(view({ sendAt: 12_000, voiceSince: 9_900 }).kind, "hearing"))

test("talking over the Professor shows hearing (barge-in)", () =>
  assert.equal(view({ speaking: true, voiceSince: 9_900 }).kind, "hearing"))

test("speaking and thinking show as themselves", () => {
  assert.equal(view({ speaking: true }).kind, "speaking")
  assert.equal(view({ thinking: true }).kind, "thinking")
})

test("a held draft says the student sends it", () => assert.equal(view({ held: true }).kind, "held"))

test("an error is never silent, even mid-speech", () =>
  assert.deepEqual(view({ error: "MIC_BLOCKED", voiceSince: 1, speaking: true }), { kind: "error", code: "MIC_BLOCKED" }))

test("paused beats speech and says why", () => {
  assert.deepEqual(view({ paused: "you", voiceSince: 1 }), { kind: "paused", why: "you" })
  assert.deepEqual(view({ paused: "idle" }), { kind: "paused", why: "idle" })
})

test("ten quiet minutes pause hands-free, unless something is going on", () => {
  assert.equal(shouldIdlePause({ lastVoiceAt: 0, now: IDLE_PAUSE_MS - 1, busy: false }), false)
  assert.equal(shouldIdlePause({ lastVoiceAt: 0, now: IDLE_PAUSE_MS, busy: false }), true)
  assert.equal(shouldIdlePause({ lastVoiceAt: 0, now: IDLE_PAUSE_MS * 2, busy: true }), false)
})

test("a short blip doesn't stop the Professor; real speech does", () => {
  assert.equal(bargeIn({ speaking: true, voiceSince: 1000, now: 1000 + BARGE_MIN_MS - 1 }), false)
  assert.equal(bargeIn({ speaking: true, voiceSince: 1000, now: 1000 + BARGE_MIN_MS }), true)
  assert.equal(bargeIn({ speaking: false, voiceSince: 1000, now: 5000 }), false)
  assert.equal(bargeIn({ speaking: true, voiceSince: null, now: 5000 }), false)
})

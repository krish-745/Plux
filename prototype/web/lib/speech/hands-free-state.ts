// Hands-free, one state at a time (2026-11-30). The student saw nothing while hands-free listened, and a draft went
// with only a ring on Send as warning. Voice apps show distinct states for listening, hearing you, thinking and
// speaking (Gemini Live, ChatGPT voice), with mute separate from interrupting. This picks the one state the strip
// shows from what the mic, the draft and the reply are doing. Pure: no React, no DOM. Tested in
// tests/hands-free-state.test.mjs.

export type HandsFreeView =
  | { kind: "off" }
  | { kind: "error"; code: string }
  | { kind: "paused"; why: "you" | "idle" }
  | { kind: "hearing"; since: number }
  | { kind: "transcribing" }
  | { kind: "sending"; secondsLeft: number }
  | { kind: "held" }
  | { kind: "thinking" }
  | { kind: "speaking" }
  | { kind: "listening" }

export type HandsFreeFacts = {
  on: boolean
  error: string | null // a mic or model error: never silent
  paused: "you" | "idle" | null
  voiceSince: number | null // the detector hears speech now (its early start), since when
  transcribing: boolean // a segment is being turned into text
  sendAt: number | null // the draft goes at this time
  held: boolean // the student took the draft over, or it stalled: they send it
  thinking: boolean // the reply is being made
  speaking: boolean // the Professor is talking
  now: number
}

/** The one state to show. Speech beats everything but an error or a pause: talking over the Professor shows
 *  "Hearing you" at once (barge-in), and talking during the send wait holds the send. */
export function handsFreeView(f: HandsFreeFacts): HandsFreeView {
  if (!f.on) return { kind: "off" }
  if (f.error) return { kind: "error", code: f.error }
  if (f.paused) return { kind: "paused", why: f.paused }
  if (f.voiceSince !== null) return { kind: "hearing", since: f.voiceSince }
  if (f.transcribing) return { kind: "transcribing" }
  if (f.sendAt !== null) return { kind: "sending", secondsLeft: Math.max(1, Math.ceil((f.sendAt - f.now) / 1000)) }
  if (f.held) return { kind: "held" }
  if (f.speaking) return { kind: "speaking" }
  if (f.thinking) return { kind: "thinking" }
  return { kind: "listening" }
}

/** Ten minutes with no speech and nothing going on: hands-free pauses itself, so an open mic isn't forgotten. */
export const IDLE_PAUSE_MS = 10 * 60_000

export function shouldIdlePause(f: { lastVoiceAt: number; now: number; busy: boolean }): boolean {
  return !f.busy && f.now - f.lastVoiceAt >= IDLE_PAUSE_MS
}

/** A sound must last this long before it stops the Professor: a cough or an echo blip doesn't cut it off. */
export const BARGE_MIN_MS = 400

export function bargeIn(f: { speaking: boolean; voiceSince: number | null; now: number }): boolean {
  return f.speaking && f.voiceSince !== null && f.now - f.voiceSince >= BARGE_MIN_MS
}

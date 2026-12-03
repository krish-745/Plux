// Part 5 v4 §5.4 step 4: the guard against made-up text. Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { clipStats, collapseRepeats, guardAudio, guardText, RATE } from "../lib/speech/guard.ts"

const tone = (s, amp = 0.1) => Float32Array.from({ length: Math.round(s * RATE) }, (_, i) => amp * Math.sin(i / 5))
const quiet = (s) => new Float32Array(Math.round(s * RATE))

test("short and silent clips never reach the model", () => {
  assert.equal(guardAudio(clipStats(tone(0.3))), "too_short")
  assert.equal(guardAudio(clipStats(quiet(2))), "too_quiet")
  assert.equal(guardAudio(clipStats(tone(1.5, 0.001))), "too_quiet")
  assert.equal(guardAudio(clipStats(tone(1.5))), null)
})

test("steady noise is loud but not voiced, so it never reaches the model", () => {
  let x = 1
  const rand = () => ((x = (x * 16807) % 2147483647) / 2147483647) * 2 - 1
  const noise = Float32Array.from({ length: 2 * RATE }, () => 0.05 * rand())
  const st = clipStats(noise)
  assert.ok(st.speechSeconds > 1.5 && st.voicedSeconds < 0.2, JSON.stringify(st))
  assert.equal(guardAudio(st), "no_voice")
})

test("phantom phrases on short speech are dropped, real ones kept", () => {
  const short = clipStats(Float32Array.from([...tone(0.6), ...quiet(1)]))
  for (const t of ["Thank you.", "thanks for watching!", " you ", "Bye."])
    assert.deepEqual(guardText(t, short), { text: "", dropped: "phantom" }, t)
  const long = clipStats(tone(1.6))
  assert.deepEqual(guardText("Thank you.", long), { text: "Thank you.", dropped: null })
  assert.deepEqual(guardText("haan confirm", short), { text: "haan confirm", dropped: null })
  assert.deepEqual(guardText("  ...  ", long), { text: "", dropped: "empty" })
})

test("repetition loops collapse, ordinary repeats stay", () => {
  assert.equal(collapseRepeats("haan haan haan haan haan"), "haan")
  assert.equal(collapseRepeats("mujhe the the the the the samajh nahi aaya"), "mujhe the samajh nahi aaya")
  assert.equal(collapseRepeats("no no no"), "no no no")
  assert.equal(collapseRepeats("Yes. yes, YES yes!"), "Yes.")
})

test("a collapsed loop of yes is still only one yes, and on short speech a lone phantom is gone", () => {
  const short = clipStats(tone(0.5))
  assert.deepEqual(guardText("you you you you you", short), { text: "", dropped: "phantom" })
})

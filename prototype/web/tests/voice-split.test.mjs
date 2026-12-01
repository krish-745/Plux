// Shorter pieces for the voice (2026-11-30). Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { MAX_PIECE, splitForVoice } from "../lib/speech/voice-split.ts"

const LONG =
  "Recursion is when a function calls itself to solve a smaller version of the same problem, and it keeps doing " +
  "that until it reaches a base case that it can answer directly, which stops the chain."

test("a short line stays whole", () => {
  assert.deepEqual(splitForVoice("What is BFS?"), ["What is BFS?"])
  assert.deepEqual(splitForVoice("  "), [])
})

test("a long line is cut at natural breaks, and nothing is lost", () => {
  const ps = splitForVoice(LONG)
  assert.ok(ps.length >= 2)
  assert.ok(ps.every((p) => p.length > 0 && p.length <= MAX_PIECE), JSON.stringify(ps))
  assert.equal(ps.join(" ").replace(/\s+/g, " "), LONG)
})

test("a comma inside the window is where it cuts", () => {
  const ps = splitForVoice("When the list is sorted, binary search halves the range each time it looks.")
  assert.equal(ps[0], "When the list is sorted,")
})

test("numbers are never split", () => {
  const t = "The array has 3,500 items and a load factor of 0.75, so the table resizes when it passes 2,625 entries in total today."
  for (const p of splitForVoice(t, 40)) {
    assert.ok(!/^\d/.test(p) || !/^[0-9]{3}\b/.test(p), p)
    assert.ok(!p.endsWith("3,") && !p.endsWith("0."), p)
  }
  assert.equal(splitForVoice(t, 40).join(" ").replace(/\s+/g, " "), t)
})

test("a joining word starts the next piece", () => {
  const t = "The stack holds every call that has not finished yet and each one waits for the one above it to return its value"
  const ps = splitForVoice(t, 60)
  assert.ok(ps.slice(1).some((p) => /^(and|which|so|but)\b/.test(p)), JSON.stringify(ps))
})

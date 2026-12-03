// Hands-free end of turn (2026-11-30): a thinking pause doesn't send half a question. Run: npm run test:unit
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"

import { appendSegment, COMMANDS, endWait, isDiscard, MAX_QUIET_MS, WAIT_MS } from "../lib/speech/endpoint.ts"

test("a sentence that trails off waits longest", () => {
  for (const d of ["I want to learn graphs and", "Mujhe recursion samajh nahi aaya kyunki", "So the thing is,", "umm"])
    assert.equal(endWait(d), WAIT_MS.unfinished, d)
})

test("a finished question goes sooner", () => {
  assert.equal(endWait("What is BFS?"), WAIT_MS.finished)
  assert.equal(endWait("What should I do next?"), WAIT_MS.finished)
  assert.equal(endWait("Explain Kruskal's algorithm to me."), WAIT_MS.finished)
})

test("anything else waits the base time", () => {
  assert.equal(endWait("Explain Kruskal's algorithm to me"), WAIT_MS.base)
})

test("two words are rarely the whole thought", () => {
  assert.equal(endWait("I want."), WAIT_MS.unfinished)
})

test("a command is quick only while a card waits for a decision", () => {
  assert.equal(endWait("Confirm.", { decisionWaiting: true }), WAIT_MS.command)
  assert.equal(endWait("Allow", { decisionWaiting: true }), WAIT_MS.command)
  assert.equal(endWait("stay here", { decisionWaiting: true }), WAIT_MS.command)
  assert.notEqual(endWait("Confirm."), WAIT_MS.command)
  assert.notEqual(endWait("confirm the plan for next week", { decisionWaiting: true }), WAIT_MS.command)
})

test("patience scales every wait", () => {
  assert.equal(endWait("What is BFS?", { patience: "quick" }), Math.round(WAIT_MS.finished * 0.7))
  assert.equal(endWait("I want to learn graphs and", { patience: "patient" }), Math.round(WAIT_MS.unfinished * 1.6))
  assert.ok(endWait("and", { patience: "patient" }) < MAX_QUIET_MS)
})

test("segments append, never replace", () => {
  let d = ""
  d = appendSegment(d, "I want to learn graphs and")
  d = appendSegment(d, "Trees for my exam.")
  assert.equal(d, "I want to learn graphs and trees for my exam.")
  assert.equal(appendSegment("What is BFS?", "And DFS?"), "What is BFS? And DFS?")
  assert.equal(appendSegment("Hello", "  "), "Hello")
  assert.equal(appendSegment("I want to learn graphs and...", "Trees for my exam."), "I want to learn graphs and trees for my exam.")
})

test("cancel words clear a draft", () => {
  assert.ok(isDiscard("Cancel."))
  assert.ok(isDiscard("never mind"))
  assert.ok(!isDiscard("cancel my plan change"))
})

test("every quick command is a command the server knows", () => {
  const server = readFileSync(new URL("../../api/voice/grammar.py", import.meta.url), "utf8")
  const code = server.replace(/"""[\s\S]*?"""/g, "").replace(/#.*$/gm, "") // docstrings and comments have quotes too
  const known = new Set([...code.matchAll(/"([^"\n]+)"/g)].map((m) => m[1]))
  for (const c of COMMANDS) assert.ok(known.has(c), `${c} is not in api/voice/grammar.py`)
})

test("a draft stuck mid-speech is held after STUCK_TALKING_MS, never sent", async () => {
  const { stuckTalking, STUCK_TALKING_MS } = await import("../lib/speech/endpoint.ts")
  assert.equal(STUCK_TALKING_MS, 20_000)
  assert.equal(stuckTalking({ talkingSince: 0, now: STUCK_TALKING_MS - 1 }), false)
  assert.equal(stuckTalking({ talkingSince: 0, now: STUCK_TALKING_MS }), true)
  assert.equal(stuckTalking({ talkingSince: null, now: 99_999 }), false)
})

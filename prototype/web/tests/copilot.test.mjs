// Part 9 WP 18 and 19: action levels, the auto-run rules, and the screen registry. Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { isTyping, levelOf, moveKey, movesOn, planMoves, suggestionOf } from "../lib/copilot/levels.ts"
import { allowed, availableActions, registerScreenActions, runScreenAction } from "../lib/copilot/registry.ts"

const open = { type: "open", label: "See plan history", target: "plan?tab=history" }
const tab = { type: "open_tab", label: "See this week", payload: { tab: "week" } }
const approve = { type: "approve_proposal", label: "Approve", payload: { id: "3" } }
const ok = { latest: true, autoOk: true, setting: true, typing: false }

test("levels are fixed in code; anything new is a button", () => {
  assert.equal(levelOf("open"), "auto")
  assert.equal(levelOf("show_hint"), "auto")
  assert.equal(levelOf("close"), "auto") // "close it": back to the page before the move
  assert.equal(levelOf("approve_proposal"), "confirm")
  assert.equal(levelOf("change_goal"), "confirm")
  assert.equal(levelOf("ask"), "offer")
  assert.equal(levelOf("teleport"), "offer")
})

test("the latest plain reply auto-runs its first auto action", () => {
  assert.deepEqual(planMoves([open], ok), { auto: open, buttons: [] })
})

test("a replayed turn, an aside, a flagged turn and a turn with the student typing never auto-run", () => {
  for (const f of [
    { ...ok, replayed: true },
    { ...ok, aside: true },
    { ...ok, autoOk: false },
    { ...ok, autoOk: undefined }, // an older server that doesn't say
    { ...ok, typing: true },
    { ...ok, latest: false }, // a reloaded thread or a scroll-back
    { ...ok, setting: false },
    { ...ok, already: true }, // only once
  ])
    assert.deepEqual(planMoves([open], f), { auto: null, buttons: [open] }, JSON.stringify(f))
})

test("two auto actions: one runs, one is a button", () => {
  assert.deepEqual(planMoves([open, tab], ok), { auto: open, buttons: [tab] })
})

test("a confirm action never auto-runs, even first", () => {
  assert.deepEqual(planMoves([approve, tab], ok), { auto: tab, buttons: [approve] })
  assert.deepEqual(planMoves([approve], ok), { auto: null, buttons: [approve] })
})

test("typing means a field with focus that holds text", () => {
  assert.equal(isTyping(null), false)
  assert.equal(isTyping({ tagName: "TEXTAREA", value: "" }), false)
  assert.equal(isTyping({ tagName: "TEXTAREA", value: "half a thought" }), true)
  assert.equal(isTyping({ tagName: "INPUT", value: "42" }), true)
  assert.equal(isTyping({ tagName: "DIV", isContentEditable: true, textContent: "x" }), true)
  assert.equal(isTyping({ tagName: "BUTTON" }), false)
})

test("the setting defaults off in both modes: the Professor asks first; a saved choice wins", () => {
  assert.equal(movesOn(null, true), false)
  assert.equal(movesOn(null, false), false)
  assert.equal(movesOn("off", true), false)
  assert.equal(movesOn("on", false), true)
})

test("unmount removes a screen's actions", () => {
  const off = registerScreenActions([{ type: "open_tab", describe: "tabs", args: { tab: ["week", "history"] }, run() {} }])
  assert.deepEqual(availableActions().map((a) => a.type), ["open_tab"])
  off()
  assert.deepEqual(availableActions(), [])
})

test("a move is checked against the list again before it runs", async () => {
  const ran = []
  const off = registerScreenActions([
    { type: "open_tab", describe: "tabs", args: { tab: ["week"] }, run: (a) => void ran.push(a.tab) },
    { type: "focus", describe: "focus", args: () => ({ target: ["plan.change.2"] }), run: (a) => void ran.push(a.target) },
  ])
  assert.equal(await runScreenAction({ type: "open_tab", payload: { tab: "week" } }), true)
  assert.equal(await runScreenAction({ type: "open_tab", payload: { tab: "admin" } }), false)
  assert.equal(await runScreenAction({ type: "focus", payload: { target: "plan.change.9" } }), false)
  assert.equal(await runScreenAction({ type: "show_hint" }), false) // not on this screen
  assert.equal(await runScreenAction({ type: "focus", payload: { target: "plan.change.2" } }), true)
  assert.deepEqual(ran, ["week", "plan.change.2"])
  off()
  assert.equal(allowed("open_tab", { tab: "week" }), null)
})

test("two parts of a screen declaring the same move merge their values", () => {
  const a = registerScreenActions([{ type: "focus", describe: "f", args: { target: ["plan.week.x"] }, run() {} }])
  const b = registerScreenActions([{ type: "focus", describe: "f", args: { target: ["plan.change.1"] }, run() {} }])
  assert.deepEqual(availableActions()[0].args.target, ["plan.week.x", "plan.change.1"])
  a()
  b()
})

test("a saved choice from the old default lives under a new key, so it doesn't carry over", () => {
  assert.equal(moveKey(true), "funda.copilot.moves.v2.speech")
  assert.equal(moveKey(false), "funda.copilot.moves.v2.text")
})

test("with the setting off, the reply's first auto move becomes a suggestion; a confirm action never does", () => {
  assert.equal(suggestionOf([approve, open, tab]), open)
  assert.equal(suggestionOf([approve]), null)
  assert.equal(suggestionOf([{ type: "ask", label: "Tell me more" }]), null)
  assert.equal(suggestionOf([]), null)
})

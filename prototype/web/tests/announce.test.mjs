// Announce, then move (2026-11-30): a move shows "Opening …" first and can be cancelled. Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { announce, ANNOUNCE_MS, cancelAnnouncement, currentAnnouncement, subscribe } from "../lib/copilot/announce.ts"

const a = { label: "See plan history", type: "open" }

test("the pill shows before the move, and the move waits for it", async () => {
  const t0 = Date.now()
  const p = announce(a)
  assert.equal(currentAnnouncement()?.label, "See plan history")
  assert.equal(await p, true)
  assert.ok(Date.now() - t0 >= ANNOUNCE_MS - 5)
  assert.equal(currentAnnouncement(), null)
})

test("cancel stops the move", async () => {
  const p = announce(a, 1000)
  cancelAnnouncement()
  assert.equal(await p, false)
  assert.equal(currentAnnouncement(), null)
})

test("a newer move replaces an older one", async () => {
  const first = announce(a, 1000)
  const second = announce({ label: "Open You", type: "open" }, 10)
  assert.equal(await first, false)
  assert.equal(await second, true)
})

test("subscribers hear every change", async () => {
  let n = 0
  const off = subscribe(() => n++)
  await announce(a, 5)
  off()
  assert.equal(n, 2) // shown, then gone
})

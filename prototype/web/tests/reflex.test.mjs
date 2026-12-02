// The reflex lane (PRD v2 R-101): which fixed line plays, and when none should. Run: npm run test:unit
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"

import { nextReflex, REFLEX_KEYS, reflexForClip, reflexForDraft } from "../lib/speech/reflex.ts"

const clip = (voicedSeconds) => ({ seconds: voicedSeconds + 0.5, rms: 0.05, speechSeconds: voicedSeconds, voicedSeconds })

test("the lines rotate and never repeat back to back", () => {
  let last = null
  const seen = []
  for (let i = 0; i < REFLEX_KEYS.length * 2; i++) {
    const k = nextReflex(last)
    assert.notEqual(k, last)
    seen.push(k)
    last = k
  }
  assert.deepEqual(new Set(seen), new Set(REFLEX_KEYS))
})

test("a dropped clip gets no reflex: it already says it didn't catch that", () => {
  assert.equal(reflexForClip(clip(3), "too_quiet"), false)
  assert.equal(reflexForClip(clip(3), null), true)
})

test("a short command clip (confirm, yes, stop) gets no reflex", () => {
  assert.equal(reflexForClip(clip(0.6), null), false)
})

test("a hands-free draft needs a few words, so 'haan confirm' gets none", () => {
  assert.equal(reflexForDraft("haan confirm"), false)
  assert.equal(reflexForDraft("how does recursion use the stack"), true)
})

test("every reflex key is a spoken line the server can say", () => {
  const lines = readFileSync(new URL("../../api/speech/lines.py", import.meta.url), "utf8")
  const copy = readFileSync(new URL("../lib/copy.ts", import.meta.url), "utf8")
  for (const k of REFLEX_KEYS) {
    assert.match(lines, new RegExp(`"${k.replace(".", "\\.")}":`), `${k} missing from api/speech/lines.py`)
    assert.ok(copy.includes(`"${k}"`), `${k} missing from SPOKEN_KEYS`)
  }
})

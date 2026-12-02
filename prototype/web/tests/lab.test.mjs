// The speech lab (Admin > Speech) lists the same models the server's switch offers, and Admin's download list keeps
// only the files each engine reads. Run: npm run test:unit
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { test } from "node:test"

import { STT_CHOICES, TTS_CHOICES, choiceBytes, to16kFrom } from "../lib/speech/model-files.ts"

const config = readFileSync(new URL("../../api/speech/config.py", import.meta.url), "utf8")
const lock = readFileSync(new URL("../speech-models.lock", import.meta.url), "utf8")

test("every STT engine the server offers is in the lab, with the same repo and dtype", () => {
  const rows = [...config.matchAll(/^\s+"(\w+)": \("([^"]+)", \[[^\]]*\], "\w+", \d+, "(\w+)"\),/gm)]
  assert.ok(rows.length >= 6)
  for (const [, engine, repo, dtype] of rows) {
    const c = STT_CHOICES.find((x) => x.engine === engine)
    assert.ok(c, `${engine} missing from lab.ts`)
    assert.equal(c.model, repo, engine)
    assert.equal(c.dtype, dtype, engine)
  }
})

test("every file a lab choice needs is in the web image's lock", () => {
  for (const c of [...STT_CHOICES, ...TTS_CHOICES])
    for (const f of c.files) assert.ok(lock.includes(`${c.model} `) && lock.includes(` ${f} `), `${c.model}/${f}`)
})

test("a choice missing a file counts as not in the image", () => {
  const files = [{ repo: "r", path: "a.onnx", bytes: 5 }, { repo: "r", path: "cfg.json", bytes: 1 }]
  assert.equal(choiceBytes(files, "r", ["a.onnx"], false), 6)
  assert.equal(choiceBytes(files, "r", ["b.onnx"], false), null)
})

test("the round trip resamples the voice to 16 kHz", () => {
  assert.equal(to16kFrom(new Float32Array(44100), 44100).length, 16000)
  assert.equal(to16kFrom(new Float32Array(24000), 24000).length, 16000)
})

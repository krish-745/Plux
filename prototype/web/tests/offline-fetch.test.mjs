// Part 5 v4 §5.5 step 3: kokoro-js's hard-coded voice URL goes to our copy; anything else off-origin throws.
import assert from "node:assert/strict"
import { test } from "node:test"

import { HF_VOICES, OUR_VOICES, rewrite } from "../lib/speech/offline-fetch.ts"

const O = "http://localhost:3000"

test("the voice URL is rewritten to our origin", () => {
  assert.equal(rewrite(`${HF_VOICES}af_heart.bin`, O), `${OUR_VOICES}af_heart.bin`)
})

test("same-origin URLs pass unchanged", () => {
  for (const u of ["/speech/models/x/config.json", `${O}/speech/ort/a.wasm`, "blob:http://localhost:3000/abc"])
    assert.equal(rewrite(u, O), u)
})

test("every other host throws", () => {
  for (const u of ["https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/onnx/model.onnx",
                   "https://cdn.jsdelivr.net/npm/@huggingface/transformers/dist/ort.wasm",
                   "https://huggingface.co/other/repo/resolve/main/voices/af_heart.bin"])
    assert.throws(() => rewrite(u, O), /blocked/)
})

test("parakeet.js's jsDelivr runtime URL becomes our copy", () => {
  assert.equal(rewrite("https://cdn.jsdelivr.net/npm/onnxruntime-web@1.24.1/dist/ort-wasm-simd-threaded.jsep.wasm", "http://localhost:3000"),
               "/speech/ort-parakeet/ort-wasm-simd-threaded.jsep.wasm")
  assert.throws(() => rewrite("https://cdn.jsdelivr.net/npm/other@1/x.js", "http://localhost:3000"))
})

// Part 5 v4 §5.5 step 3 (and §5.19): kokoro-js fetches voice files from a hard-coded huggingface.co URL. The TTS worker sends every
// fetch through rewrite(): that one prefix becomes our own copy, and any other cross-origin URL throws. Pure, so
// tests/offline-fetch.test.mjs runs it under plain Node.

export const HF_VOICES = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices/"
export const OUR_VOICES = "/speech/models/onnx-community/Kokoro-82M-v1.0-ONNX/voices/"

// parakeet.js 1.4.4 ignores the wasmPaths it is given and points onnxruntime-web at jsDelivr (src/backend.js). The STT
// worker sends fetches through rewrite() too, so the runtime comes from our copy (scripts/fetch-speech-models.sh).
export const CDN_ORT = /^https:\/\/cdn\.jsdelivr\.net\/npm\/onnxruntime-web@[\w.-]+\/dist\//
export const OUR_ORT = "/speech/ort-parakeet/"

export function rewrite(url: string, origin: string): string {
  if (url.startsWith(HF_VOICES)) return OUR_VOICES + url.slice(HF_VOICES.length)
  const cdn = url.match(CDN_ORT)
  if (cdn) return OUR_ORT + url.slice(cdn[0].length)
  const u = new URL(url, origin)
  if (u.origin !== origin) throw new Error(`blocked a request to ${u.origin}: speech loads only from this site`)
  return url
}

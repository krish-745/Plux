// NVIDIA Parakeet TDT 0.6B v2 (int8) in the STT worker, through parakeet.js (MIT) on its own onnxruntime-web, WASM
// on any CPU (§5.19). Everything comes from our origin: the model files from /speech/models/<repo>/ (the web image's
// lock), the ORT runtime from /speech/ort-parakeet/. parakeet.js's fromHub would call Hugging Face, so only fromUrls
// is used, with wasmPaths set. The files are read through the same Cache Storage entries Admin's download fills
// (lib/speech/models.ts), so a model downloads once per browser.
import type { ParakeetModel } from "parakeet.js"

import { PARAKEET_FILES } from "./model-files"

const BASE = "/speech/models/"
const CACHE = "transformers-cache" // the key is the file's URL, as for every other model (models.ts)
export { PARAKEET_FILES }

/** One file's bytes: from the cache if Admin or an earlier load put it there, otherwise from our origin (then cached). */
async function bytes(url: string, onBytes: (n: number, total: number) => void): Promise<Uint8Array> {
  let cache: Cache | null = null
  try {
    cache = await caches.open(CACHE)
    const hit = await cache.match(url)
    if (hit) {
      const b = new Uint8Array(await hit.arrayBuffer())
      onBytes(b.length, b.length)
      return b
    }
  } catch {
    cache = null // private mode or storage blocked: load without keeping it
  }
  const r = await fetch(url)
  if (!r.ok || !r.body) throw new Error(`Couldn't fetch ${url.split("/").pop()} (${r.status}).`)
  const total = Number(r.headers.get("content-length") ?? 0)
  const out = total ? new Uint8Array(total) : null
  const parts: Uint8Array[] = []
  let got = 0
  const reader = r.body.getReader()
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    if (out && got + value.length <= out.length) out.set(value, got)
    else parts.push(value)
    got += value.length
    onBytes(got, total || got)
  }
  const b = out && got === out.length ? out : new Uint8Array(await new Blob([...(out ? [out.subarray(0, got)] : []), ...parts] as BlobPart[]).arrayBuffer())
  try {
    await cache?.put(url, new Response(b as BlobPart, { headers: { "content-type": "application/octet-stream", "content-length": String(b.length) } }))
  } catch {
    // quota: it still works, it just downloads again next time
  }
  return b
}

/** Load the model. `onProgress` gets 0..100 over the encoder and decoder bytes. */
/** `device` webgpu runs the encoder on the GPU (parakeet.js keeps the small decoder on WASM). */
export async function loadParakeet(model: string, device: "wasm" | "webgpu", onProgress: (pct: number) => void): Promise<ParakeetModel> {
  const dir = `${BASE}${model}/`
  const seen = { encoder: [0, 0], decoder: [0, 0] }
  const report = () => {
    const done = seen.encoder[0] + seen.decoder[0]
    const total = seen.encoder[1] + seen.decoder[1]
    if (total) onProgress(Math.min(100, (done / total) * 100))
  }
  const [encoder, decoder] = await Promise.all([
    bytes(dir + PARAKEET_FILES.encoder, (n, t) => ((seen.encoder = [n, t]), report())),
    bytes(dir + PARAKEET_FILES.decoder, (n, t) => ((seen.decoder = [n, t]), report())),
  ])
  const { fromUrls } = await import("parakeet.js") // only Parakeet pays for the second ORT
  // parakeet.js types its URLs as strings; ORT's InferenceSession.create takes the bytes as well
  return fromUrls({
    encoderUrl: encoder as unknown as string,
    decoderUrl: decoder as unknown as string,
    tokenizerUrl: dir + PARAKEET_FILES.vocab,
    backend: device === "webgpu" ? "webgpu-hybrid" : "wasm",
    preprocessorBackend: "js",
    wasmPaths: "/speech/ort-parakeet/", // ignored by parakeet.js 1.4.4; worker.ts rewrites its CDN URL instead
    // parakeet.js would take every core (10 on an M4); onnxruntime's WASM ran slower past ~4 threads here (§5.19)
    cpuThreads: Math.min(4, navigator.hardwareConcurrency || 4),
  })
}

/** The transcript of a 16 kHz mono clip. */
export async function parakeetText(m: ParakeetModel, audio: Float32Array): Promise<string> {
  const r = (await m.transcribe(audio, 16000)) as { utterance_text?: string }
  return (r.utterance_text ?? "").trim()
}

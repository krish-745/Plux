/**
 * NVIDIA Parakeet TDT 0.6B v2 (int8) in the browser, through parakeet.js (MIT) on its own onnxruntime-web, WASM on any
 * CPU. Ported from prototype/web/lib/speech/parakeet.ts (§5.19). Everything loads from our origin: the model files
 * from /speech/models/<repo>/, the ORT runtime from /speech/ort-parakeet/ (both put there at build, never committed:
 * prototype/web/scripts/fetch-speech-models.sh). parakeet.js's fromHub would call Hugging Face, so only fromUrls is used.
 * Files are read through the same Cache Storage entries the speech stack fills, so a model downloads once per browser.
 */
import type { ParakeetModel } from 'parakeet.js'

export const PARAKEET_MODEL = 'ysdede/parakeet-tdt-0.6b-v2-onnx'
export const PARAKEET_FILES = {
  encoder: 'encoder-model.int8.onnx',
  decoder: 'decoder_joint-model.int8.onnx',
  vocab: 'vocab.txt'
} as const
export const SPEECH_BASE = '/speech/models/'
const CACHE = 'transformers-cache' // the key is the file's URL, as in the speech stack

/** One file's bytes: from the cache if an earlier load put it there, otherwise from our origin (then cached). */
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
  if (!r.ok || !r.body) throw new Error(`Couldn't fetch ${url.split('/').pop()} (${r.status}).`)
  const total = Number(r.headers.get('content-length') ?? 0)
  const parts: Uint8Array[] = []
  let got = 0
  const reader = r.body.getReader()
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    parts.push(value)
    got += value.length
    onBytes(got, total || got)
  }
  const b = new Uint8Array(got)
  let at = 0
  for (const p of parts) {
    b.set(p, at)
    at += p.length
  }
  try {
    await cache?.put(url, new Response(b as BlobPart, { headers: { 'content-type': 'application/octet-stream', 'content-length': String(b.length) } }))
  } catch {
    // quota: it still works, it just downloads again next time
  }
  return b
}

/** Loads the model. `onProgress` gets 0..100 over the encoder and decoder bytes. */
export async function loadParakeet(device: 'wasm' | 'webgpu', onProgress: (pct: number) => void, model = PARAKEET_MODEL): Promise<ParakeetModel> {
  const dir = `${SPEECH_BASE}${model}/`
  const seen = { encoder: [0, 0], decoder: [0, 0] }
  const report = () => {
    const done = seen.encoder[0]! + seen.decoder[0]!
    const total = seen.encoder[1]! + seen.decoder[1]!
    if (total) onProgress(Math.min(100, (done / total) * 100))
  }
  const [encoder, decoder] = await Promise.all([
    bytes(dir + PARAKEET_FILES.encoder, (n, t) => ((seen.encoder = [n, t]), report())),
    bytes(dir + PARAKEET_FILES.decoder, (n, t) => ((seen.decoder = [n, t]), report()))
  ])
  const { fromUrls } = await import('parakeet.js')
  // parakeet.js types its URLs as strings; ORT's InferenceSession.create takes the bytes as well
  return fromUrls({
    encoderUrl: encoder as unknown as string,
    decoderUrl: decoder as unknown as string,
    tokenizerUrl: dir + PARAKEET_FILES.vocab,
    backend: device === 'webgpu' ? 'webgpu-hybrid' : 'wasm',
    preprocessorBackend: 'js',
    wasmPaths: '/speech/ort-parakeet/', // ignored by parakeet.js 1.4.4; the worker rewrites its CDN URL instead
    cpuThreads: Math.min(4, navigator.hardwareConcurrency || 4)
  })
}

/** The transcript of a 16 kHz mono clip. */
export async function parakeetText(m: ParakeetModel, audio: Float32Array): Promise<string> {
  const r = (await m.transcribe(audio, 16000)) as { utterance_text?: string }
  return (r.utterance_text ?? '').trim()
}

/** parakeet.js 1.4.4 points onnxruntime-web at jsDelivr whatever it is told; the worker sends that to our copy and
 *  refuses any other host (PS section 5: no outbound calls). */
export const CDN_ORT = /^https:\/\/cdn\.jsdelivr\.net\/npm\/onnxruntime-web@[\w.-]+\/dist\//
export const OUR_ORT = '/speech/ort-parakeet/'
export function rewrite(url: string, origin: string): string {
  const cdn = url.match(CDN_ORT)
  if (cdn) return OUR_ORT + url.slice(cdn[0].length)
  const u = new URL(url, origin)
  if (u.origin !== origin) throw new Error(`blocked a request to ${u.origin}: speech loads only from this site`)
  return url
}

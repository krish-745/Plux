/// <reference lib="webworker" />
// The Professor's voice in the browser (Part 5 v4 §5.5): Kokoro-82M through kokoro-js, or Supertonic 3 (supertonic.ts,
// §5.19), from our own origin only. A
// worker of its own, so speaking never blocks listening (barge-in).
//
// Offline, twice over. Transformers.js gets the same four env settings as the STT worker (kokoro-js imports the same,
// deduped copy: V10). And kokoro-js fetches voice files from a hard-coded huggingface.co URL, so `fetch` is wrapped
// BEFORE kokoro-js is imported: that one prefix is rewritten to our /speech/models/ copy and any other cross-origin
// request throws. The page's CSP (connect-src 'self') is the second wall. Never import kokoro-js/dist/kokoro.web.js:
// it bundles its own Transformers.js that ignores these settings.
import { env } from "@huggingface/transformers"

import { rewrite } from "./offline-fetch"
import type { Supertonic } from "./supertonic"

const RATE = 24000
const CACHE_LINES = 50

env.allowLocalModels = true
env.allowRemoteModels = false
env.localModelPath = "/speech/models/"
env.useBrowserCache = true
// onnxruntime's own thread count (at most 4) is kept on purpose: 8 threads measured slower here (2026-11-30)
if (env.backends.onnx.wasm) env.backends.onnx.wasm.wasmPaths = "/speech/ort/"

const realFetch = self.fetch.bind(self)
self.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
  const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url
  return realFetch(rewrite(url, self.location.origin), init)
}) as typeof fetch

type In =
  | { type: "load"; engine?: "kokoro" | "supertonic"; model: string; dtype: string; voice: string; steps?: number
      device?: "wasm" | "webgpu"
      fake?: boolean }
  | { type: "say"; id: number; text: string; fresh?: boolean } // fresh: skip the cache (the speech lab's timings)
  | { type: "cancel" }

type Kokoro = { generate: (t: string, o: { voice: string }) => Promise<{ audio: Float32Array }> }

let tts: Kokoro | null = null
let st: Supertonic | null = null // Supertonic 3 (supertonic.ts), when SPEECH_TTS=supertonic
let steps = 5
let rate = RATE
let voice = "af_heart"
let fake = false
let epoch = 0 // cancel bumps it; lines asked for before then are dropped, not posted
let chain: Promise<void> = Promise.resolve() // one synthesis at a time, in order
const cache = new Map<string, Float32Array>() // text -> audio, at most CACHE_LINES, least recently used out first
const post = (m: unknown, transfer: Transferable[] = []) =>
  (self as unknown as DedicatedWorkerGlobalScope).postMessage(m, transfer)

async function synth(text: string, fresh = false): Promise<Float32Array> {
  if (fake) return new Float32Array(RATE / 5) // 200 ms of silence, no model (CI)
  const hit = fresh ? undefined : cache.get(text)
  if (hit) {
    cache.delete(text)
    cache.set(text, hit)
    return hit
  }
  if (!tts && !st) throw new Error("the voice isn't loaded")
  const audio = st ? await st.say(text, { steps }) : (await tts!.generate(text, { voice })).audio
  cache.set(text, audio)
  if (cache.size > CACHE_LINES) cache.delete(cache.keys().next().value as string)
  return audio
}

self.onmessage = async (e: MessageEvent<In>) => {
  const m = e.data
  if (m.type === "cancel") {
    epoch += 1
    return
  }
  if (m.type === "load") {
    try {
      fake = !!m.fake
      voice = m.voice
      steps = m.steps ?? 5
      if (!fake && m.engine === "supertonic" && !st) {
        const { loadSupertonic } = await import("./supertonic")
        st = await loadSupertonic(m.model, m.voice, m.device ?? "wasm", (pct) => post({ type: "progress", status: "progress", progress: pct, file: null }))
        rate = st.rate
      } else if (!fake && m.engine !== "supertonic" && !tts) {
        const { KokoroTTS } = await import("kokoro-js") // after the fetch wrap above, on purpose
        tts = (await KokoroTTS.from_pretrained(m.model, {
          dtype: m.dtype as "q8" | "fp32",
          device: m.device ?? "wasm", // webgpu takes fp32 only (q8 is CPU only)
          progress_callback: (p: { status: string; progress?: number; file?: string }) =>
            post({ type: "progress", status: p.status, progress: p.progress ?? null, file: p.file ?? null }),
        })) as unknown as Kokoro
      }
      post({ type: "ready" })
    } catch (err) {
      post({ type: "error", id: null, message: (err as Error).message })
    }
    return
  }
  if (m.type === "say") {
    const mine = epoch
    chain = chain.then(async () => {
      if (mine !== epoch) return post({ type: "cancelled", id: m.id })
      try {
        const audio = await synth(m.text, m.fresh)
        if (mine !== epoch) return post({ type: "cancelled", id: m.id })
        const pcm = audio.slice() // a copy: the cache keeps its own, this one is transferred
        post({ type: "audio", id: m.id, pcm, rate }, [pcm.buffer])
      } catch (err) {
        post({ type: "error", id: m.id, message: (err as Error).message })
      }
    })
  }
}

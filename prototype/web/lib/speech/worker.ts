/// <reference lib="webworker" />
// Speech to text in the browser (Part 5 v4 §5.4, v3 §5.1): Whisper-tiny Hinglish (default), Whisper-Hindi2Hinglish-Swift,
// Whisper small.en, Whisper large-v3-turbo (q4f16 on WebGPU), Moonshine base or Parakeet TDT 0.6B v2 (parakeet.ts) (the rest q8 on WASM), from our own origin only. Audio never leaves the device; only the transcript goes to the server. The four env settings
// below are what keep Transformers.js off the internet: without them it would fetch models from Hugging Face and WASM
// from a CDN. Every clip passes the guard (guard.ts) before and after the model.
import { env, pipeline, type AutomaticSpeechRecognitionPipeline } from "@huggingface/transformers"

import { clipStats, guardAudio, guardText } from "./guard"
import { rewrite } from "./offline-fetch"
import { loadParakeet, parakeetText } from "./parakeet"

env.allowLocalModels = true
env.allowRemoteModels = false
env.localModelPath = "/speech/models/"
env.useBrowserCache = true
if (env.backends.onnx.wasm) env.backends.onnx.wasm.wasmPaths = "/speech/ort/"

// Every fetch from this worker stays on our origin (offline-fetch.ts): parakeet.js's runtime URL is rewritten to our
// copy, and any other host throws. The page's CSP (connect-src 'self') is the second wall.
const realFetch = self.fetch.bind(self)
self.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
  const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url
  return realFetch(rewrite(url, self.location.origin), init)
}) as typeof fetch

type Engine = "whisper_hinglish" | "whisper_swift" | "whisper_small_en" | "whisper_turbo" | "moonshine" | "parakeet"
type In =
  | { type: "load"; engine: Engine; model: string; dtype?: string; device?: "wasm" | "webgpu"; fake?: boolean }
  | { type: "transcribe"; id: number; audio: Float32Array }

// pipeline()'s full union type is too large for the compiler; this task's signature is all we use
const makeAsr = pipeline as unknown as (
  task: "automatic-speech-recognition",
  model: string,
  opts: Record<string, unknown>
) => Promise<AutomaticSpeechRecognitionPipeline>

// Whisper Hinglish writes Roman Hinglish under the English token; "hi" gives worse or Devanagari output (§5.12).
// no_repeat_ngram_size and repetition_penalty are v2's advice against loops; Transformers.js 3.8.1's generate takes
// both through its GenerationConfig. The guard's repeat collapse is the backstop if a loop still gets through.
const WHISPER_OPTS = {
  language: "en",
  task: "transcribe",
  return_timestamps: false,
  no_repeat_ngram_size: 3,
  repetition_penalty: 1.1,
}

// Whisper-Hindi2Hinglish-Swift (Oriserve, whisper-base) also decodes under "en", as its model card says: tried on the
// same clips, "hi" garbled English ("Ainary search tree?") while "en" kept both languages right.
// Whisper small.en (OpenAI) is English only: Transformers.js refuses language or task for it. Hinglish comes out
// mangled ("Haan confirm" as "How confirm?"), and it runs about three times slower than Swift.
const EN_ONLY_OPTS = { return_timestamps: false, no_repeat_ngram_size: 3, repetition_penalty: 1.1 }

// Whisper large-v3-turbo (OpenAI, multilingual) takes language and task like the Hinglish models; "en" keeps Indian-
// accented English in English and writes Hindi words in Roman script.
const OPTS: Record<Engine, object | null> = {
  whisper_hinglish: WHISPER_OPTS,
  whisper_swift: WHISPER_OPTS,
  whisper_small_en: EN_ONLY_OPTS,
  whisper_turbo: WHISPER_OPTS,
  moonshine: null,
  parakeet: null, // not a Transformers.js pipeline: see parakeet.ts
}

let asr: AutomaticSpeechRecognitionPipeline | null = null
let parakeet: Awaited<ReturnType<typeof loadParakeet>> | null = null
let engine: Engine = "whisper_hinglish"
let fake = false
const post = (m: unknown) => (self as unknown as DedicatedWorkerGlobalScope).postMessage(m)

self.onmessage = async (e: MessageEvent<In>) => {
  const m = e.data
  try {
    if (m.type === "load") {
      fake = !!m.fake
      engine = m.engine
      if (!fake && engine === "parakeet") {
        parakeet ??= await loadParakeet(m.model, m.device ?? "wasm", (pct) => post({ type: "progress", status: "progress", progress: pct, file: null }))
      } else if (!fake && !asr) {
        asr = await makeAsr("automatic-speech-recognition", m.model, {
          dtype: m.dtype ?? "q8", // the server says which build the image carries (speech/config.py)
          device: m.device ?? "wasm", // webgpu only for Whisper turbo q4f16; q8 on WebGPU gave garbage (§5.17)
          progress_callback: (p: { status: string; progress?: number; file?: string }) =>
            post({ type: "progress", status: p.status, progress: p.progress ?? null, file: p.file ?? null }),
        })
      }
      post({ type: "ready" })
    } else if (m.type === "transcribe") {
      if (fake) return post({ type: "transcript", id: m.id, text: "what should I do next", dropped: null })
      if (!asr && !parakeet) throw new Error("speech isn't loaded")
      const stats = clipStats(m.audio)
      const early = guardAudio(stats)
      if (early) return post({ type: "transcript", id: m.id, text: "", dropped: early })
      if (parakeet) {
        const g = guardText(await parakeetText(parakeet, m.audio), stats)
        return post({ type: "transcript", id: m.id, text: g.text, dropped: g.dropped })
      }
      if (!asr) throw new Error("speech isn't loaded")
      const opts = OPTS[engine]
      const out = (await (opts
        ? (asr as unknown as (a: Float32Array, o: object) => Promise<unknown>)(m.audio, opts)
        : asr(m.audio))) as { text: string } | { text: string }[]
      const raw = Array.isArray(out) ? out.map((x) => x.text).join(" ") : out.text
      const g = guardText(raw, stats)
      post({ type: "transcript", id: m.id, text: g.text, dropped: g.dropped })
    }
  } catch (err) {
    post({ type: "error", id: (m as { id?: number }).id ?? null, message: (err as Error).message })
  }
}

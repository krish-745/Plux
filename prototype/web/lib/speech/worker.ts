/// <reference lib="webworker" />
// Speech to text in the browser (Part 5 v3 §5.1, v2 §5.3): Moonshine base, q8, from our own origin only.
// Audio never leaves the device; only the transcript goes to the server. The four env settings below are what keep
// Transformers.js off the internet: without them it would fetch models from Hugging Face and WASM from a CDN.
import { env, pipeline, type AutomaticSpeechRecognitionPipeline } from "@huggingface/transformers"

env.allowLocalModels = true
env.allowRemoteModels = false
env.localModelPath = "/speech/models/"
env.useBrowserCache = true
if (env.backends.onnx.wasm) env.backends.onnx.wasm.wasmPaths = "/speech/ort/"

type In =
  | { type: "load"; model: string; fake?: boolean }
  | { type: "transcribe"; id: number; audio: Float32Array }

// pipeline()'s full union type is too large for the compiler; this task's signature is all we use
const makeAsr = pipeline as unknown as (
  task: "automatic-speech-recognition",
  model: string,
  opts: Record<string, unknown>
) => Promise<AutomaticSpeechRecognitionPipeline>

let asr: AutomaticSpeechRecognitionPipeline | null = null
let fake = false
const post = (m: unknown) => (self as unknown as DedicatedWorkerGlobalScope).postMessage(m)

self.onmessage = async (e: MessageEvent<In>) => {
  const m = e.data
  try {
    if (m.type === "load") {
      fake = !!m.fake
      if (!fake && !asr) {
        asr = await makeAsr("automatic-speech-recognition", m.model, {
          dtype: "q8",
          device: "wasm",
          progress_callback: (p: { status: string; progress?: number; file?: string }) =>
            post({ type: "progress", status: p.status, progress: p.progress ?? null, file: p.file ?? null }),
        })
      }
      post({ type: "ready" })
    } else if (m.type === "transcribe") {
      if (fake) return post({ type: "transcript", id: m.id, text: "what should I do next" })
      if (!asr) throw new Error("speech isn't loaded")
      const out = (await asr(m.audio)) as { text: string } | { text: string }[]
      const text = Array.isArray(out) ? out.map((x) => x.text).join(" ") : out.text
      post({ type: "transcript", id: m.id, text: text.trim() })
    }
  } catch (err) {
    post({ type: "error", id: (m as { id?: number }).id ?? null, message: (err as Error).message })
  }
}

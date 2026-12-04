// The browser voice worker (Kokoro or Supertonic 3), from the page's side (Part 5 v4 §5.5). Loaded lazily, on the first line to speak, never at
// page load. A load failure is remembered, so the page shows captions and stops trying until it reloads.
import { webgpuF16, type SpeechConfig } from "@/lib/speech/client"

let worker: Worker | null = null
let ready: Promise<void> | null = null
let failed = false
let nextId = 1
const waiting = new Map<number, { resolve: (a: Float32Array) => void; reject: (e: Error) => void }>()
let onProgress: ((p: number) => void) | undefined

export function voiceFailed(): boolean {
  return failed
}

export function loadVoice(cfg: SpeechConfig, progress?: (p: number) => void): Promise<void> {
  onProgress = progress
  if (failed) return Promise.reject(new Error("the voice couldn't load on this device"))
  if (ready) return ready
  ready = (async () => {
    // WebGPU when the server asks for it (the default, §5.19) and this browser has it; the CPU otherwise, and the CPU
    // again if the GPU load fails (a driver, memory), so the voice still speaks, only slower
    const gpu = cfg.tts.device === "webgpu" && !cfg.fake && (await webgpuF16())
    try {
      await start(cfg, gpu ? "webgpu" : "wasm")
    } catch (e) {
      if (!gpu) throw e
      console.warn(`speech: the voice didn't load on WebGPU (${(e as Error).message}); using the CPU`)
      worker?.terminate()
      worker = null
      await start(cfg, "wasm")
    }
  })()
  ready.catch(() => {
    failed = true
    worker?.terminate()
    worker = null
  })
  return ready
}

/** Which device the voice runs on now ("webgpu" or "wasm"), once loaded. */
export let voiceDevice: "webgpu" | "wasm" | null = null

function start(cfg: SpeechConfig, device: "webgpu" | "wasm"): Promise<void> {
  return new Promise((resolve, reject) => {
    try {
      worker = new Worker(new URL("./tts-worker.ts", import.meta.url), { type: "module" })
    } catch (e) {
      return reject(e as Error)
    }
    worker.onerror = (e) => {
      reject(new Error(e.message || "the voice worker failed"))
      for (const w of waiting.values()) w.reject(new Error("the voice worker failed"))
      waiting.clear()
    }
    worker.onmessage = (e: MessageEvent) => {
      const m = e.data
      if (m.type === "ready") {
        voiceDevice = device
        resolve()
      } else if (m.type === "progress" && typeof m.progress === "number") onProgress?.(Math.min(1, m.progress / 100))
      else if (m.type === "audio") {
        waiting.get(m.id)?.resolve(m.pcm)
        waiting.delete(m.id)
      } else if (m.type === "cancelled") {
        waiting.get(m.id)?.reject(new Error("cancelled"))
        waiting.delete(m.id)
      } else if (m.type === "error") {
        if (m.id != null) {
          waiting.get(m.id)?.reject(new Error(m.message))
          waiting.delete(m.id)
        } else reject(new Error(m.message))
      }
    }
    worker.postMessage({ type: "load", engine: cfg.tts.engine, model: cfg.tts.model, dtype: cfg.tts.dtype,
                         voice: cfg.tts.voice, steps: cfg.tts.steps, device, fake: cfg.fake })
  })
}

/** Mono audio at cfg.tts.rate (Kokoro 24 kHz, Supertonic 44.1 kHz) for one line of text the server stored. */
export function synthesise(text: string): Promise<Float32Array> {
  if (!worker) return Promise.reject(new Error("the voice isn't loaded"))
  const id = nextId++
  return new Promise((resolve, reject) => {
    waiting.set(id, { resolve, reject })
    worker!.postMessage({ type: "say", id, text })
  })
}

/** Drop every line still waiting (barge-in). A line mid-synthesis can't be interrupted; its result is discarded. */
export function cancelVoice() {
  worker?.postMessage({ type: "cancel" })
}

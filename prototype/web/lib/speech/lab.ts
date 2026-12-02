// The speech playground (Admin > Speech, §5.19): any speech model in this image, side by side, with timings. It runs
// the same two workers the Professor uses (worker.ts, tts-worker.ts) but its own instances, so trying a model here
// never changes what the students' Professor loads. Nothing is sent anywhere: audio and results stay in this tab.
import { webgpuF16 } from "./client"
import type { ManifestFile, SttChoice, TtsChoice } from "./model-files"

export { STT_CHOICES, TTS_CHOICES, choiceBytes, to16kFrom, type SttChoice, type TtsChoice } from "./model-files"


export async function manifest(): Promise<ManifestFile[]> {
  try {
    const r = await fetch("/speech/manifest.json", { cache: "no-store" })
    return r.ok ? (((await r.json()) as { files?: ManifestFile[] }).files ?? []) : []
  } catch {
    return []
  }
}


export async function canRun(c: SttChoice): Promise<boolean> {
  return c.gpu !== "only" || (await webgpuF16())
}

type Msg = { type: string; [k: string]: unknown }
function rpc(w: Worker) {
  let next = 1
  const waiting = new Map<number, (m: Msg) => void>()
  let onLoad: ((m: Msg) => void) | null = null
  let onProgress: ((pct: number) => void) | null = null
  w.onmessage = (e: MessageEvent<Msg>) => {
    const m = e.data
    if (m.type === "progress" && typeof m.progress === "number") onProgress?.(m.progress)
    else if (m.type === "ready" || (m.type === "error" && m.id == null)) onLoad?.(m)
    else if (typeof m.id === "number") {
      waiting.get(m.id)?.(m)
      waiting.delete(m.id)
    }
  }
  return {
    load(msg: Record<string, unknown>, progress: (pct: number) => void): Promise<number> {
      const t = performance.now()
      onProgress = progress
      return new Promise((resolve, reject) => {
        onLoad = (m) => (m.type === "ready" ? resolve(performance.now() - t) : reject(new Error(String(m.message))))
        w.postMessage({ type: "load", ...msg })
      })
    },
    call(msg: Record<string, unknown>, transfer: Transferable[] = []): Promise<Msg> {
      const id = next++
      return new Promise((resolve, reject) => {
        waiting.set(id, (m) => (m.type === "error" ? reject(new Error(String(m.message))) : resolve(m)))
        w.postMessage({ ...msg, id }, transfer)
      })
    },
    close: () => w.terminate(),
  }
}

export type SttRun = { text: string; dropped: string | null; ms: number }
export type Device = "wasm" | "webgpu"
export const hasWebgpu = webgpuF16

export function sttLab(c: SttChoice, device: Device) {
  const r = rpc(new Worker(new URL("./worker.ts", import.meta.url), { type: "module" }))
  return {
    load: (progress: (pct: number) => void) =>
      r.load({ engine: c.engine, model: c.model, dtype: c.dtype, device }, progress),
    async transcribe(audio: Float32Array): Promise<SttRun> {
      const copy = audio.slice() // the worker takes ownership of what it is sent
      const t = performance.now()
      const m = await r.call({ type: "transcribe", audio: copy }, [copy.buffer])
      return { text: String(m.text ?? ""), dropped: (m.dropped as string | null) ?? null, ms: performance.now() - t }
    },
    close: r.close,
  }
}

export type TtsRun = { pcm: Float32Array; rate: number; firstMs: number; totalMs: number }
export function ttsLab(c: TtsChoice, steps: number, device: Device) {
  const r = rpc(new Worker(new URL("./tts-worker.ts", import.meta.url), { type: "module" }))
  return {
    load: (progress: (pct: number) => void) =>
      r.load({ engine: c.engine, model: c.model, dtype: c.dtype, voice: c.voice, steps, device }, progress),
    /** Speaks the pieces the app would (voice-split.ts), one after another: firstMs is when the first could play. */
    async say(pieces: string[]): Promise<TtsRun> {
      const t = performance.now()
      let firstMs = 0
      const parts: Float32Array[] = []
      for (const p of pieces) {
        const m = await r.call({ type: "say", text: p, fresh: true }) // time the model, not the worker's cache
        if (!parts.length) firstMs = performance.now() - t
        parts.push(m.pcm as Float32Array)
      }
      const pcm = new Float32Array(parts.reduce((a, p) => a + p.length, 0))
      let at = 0
      for (const p of parts) {
        pcm.set(p, at)
        at += p.length
      }
      return { pcm, rate: c.rate, firstMs, totalMs: performance.now() - t }
    },
    close: r.close,
  }
}


export function play(pcm: Float32Array, rate: number): () => void {
  const ctx = new AudioContext()
  const buf = ctx.createBuffer(1, pcm.length, rate)
  buf.getChannelData(0).set(pcm)
  const src = ctx.createBufferSource()
  src.buffer = buf
  src.connect(ctx.destination)
  src.onended = () => void ctx.close()
  src.start()
  return () => {
    try {
      src.stop()
    } catch {}
  }
}

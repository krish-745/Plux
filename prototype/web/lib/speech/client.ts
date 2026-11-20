// The speech client (Part 5 v3): speech to text in a worker, the Professor's voice streamed from our own API.
// Audio from the mic never leaves the device; the browser only ever asks the voice for lines the server stored.

export type SpeechConfig = {
  enabled: boolean
  fake: boolean
  stt: { en?: string }
  tts: { available: boolean; voice: string; languages: string[]; rate: number; format: string }
  silence_ms: number
  confirm_seconds: number
  credit: string
  disclosure: string
}

export type SpeechPrefs = { speech_on: boolean; speech_lang: string; speech_light: boolean; voice_mode: "hold" | "hands_free" }

export const SPEECH_DOWNLOAD_MB = 63 // Moonshine base q8, plus the runtime (the voice itself runs on our server)
const MAX_CLIP_S = 30

let worker: Worker | null = null
let ready: Promise<void> | null = null
let nextId = 1
const waiting = new Map<number, { resolve: (t: string) => void; reject: (e: Error) => void }>()

export async function manifestHas(model: string): Promise<boolean> {
  try {
    const r = await fetch("/speech/manifest.json", { cache: "no-store" })
    if (!r.ok) return false
    const j = (await r.json()) as { models: string[] }
    return j.models.includes(model)
  } catch {
    return false
  }
}

/** Load speech input once. `onProgress` gets 0..1 while the model downloads the first time. */
export function loadSpeech(cfg: SpeechConfig, onProgress?: (p: number) => void): Promise<void> {
  if (ready) return ready
  ready = new Promise((resolve, reject) => {
    worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" })
    worker.onmessage = (e: MessageEvent) => {
      const m = e.data
      if (m.type === "ready") resolve()
      else if (m.type === "progress" && typeof m.progress === "number") onProgress?.(Math.min(1, m.progress / 100))
      else if (m.type === "transcript") {
        waiting.get(m.id)?.resolve(m.text)
        waiting.delete(m.id)
      } else if (m.type === "error") {
        if (m.id != null) {
          waiting.get(m.id)?.reject(new Error(m.message))
          waiting.delete(m.id)
        } else reject(new Error(m.message))
      }
    }
    worker.postMessage({ type: "load", model: cfg.stt.en, fake: cfg.fake })
  })
  ready.catch(() => {
    ready = null
  })
  return ready
}

export function transcribe(audio: Float32Array): Promise<string> {
  if (!worker) return Promise.reject(new Error("speech isn't loaded"))
  const id = nextId++
  return new Promise((resolve, reject) => {
    waiting.set(id, { resolve, reject })
    worker!.postMessage({ type: "transcribe", id, audio }, [audio.buffer])
  })
}

/** The mic with echo cancellation on. `echo` says whether the browser really turned it on (hands-free needs it). */
export async function openMic(): Promise<{ stream: MediaStream; echo: boolean }> {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  })
  const track = stream.getAudioTracks()[0]
  const echo = !!(track?.getSettings() as MediaTrackSettings & { echoCancellation?: boolean }).echoCancellation
  return { stream, echo }
}

/** Hold to talk: record until `stop()`, then decode to 16 kHz mono for the worker. */
export function recordClip(stream: MediaStream): { stop: () => Promise<Float32Array> } {
  const rec = new MediaRecorder(stream)
  const chunks: Blob[] = []
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data)
  rec.start()
  const cap = window.setTimeout(() => rec.state === "recording" && rec.stop(), MAX_CLIP_S * 1000)
  return {
    stop: () =>
      new Promise((resolve, reject) => {
        rec.onstop = async () => {
          window.clearTimeout(cap)
          try {
            resolve(await to16k(new Blob(chunks, { type: rec.mimeType })))
          } catch (e) {
            reject(e as Error)
          }
        }
        if (rec.state === "recording") rec.stop()
        else rec.onstop?.(new Event("stop"))
      }),
  }
}

export async function to16k(blob: Blob): Promise<Float32Array> {
  const ctx = new AudioContext()
  try {
    const decoded = await ctx.decodeAudioData(await blob.arrayBuffer())
    const frames = Math.ceil(decoded.duration * 16000)
    const off = new OfflineAudioContext(1, Math.max(frames, 1), 16000)
    const src = off.createBufferSource()
    src.buffer = decoded
    src.connect(off.destination)
    src.start()
    return (await off.startRendering()).getChannelData(0).slice()
  } finally {
    ctx.close()
  }
}

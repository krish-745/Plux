// The speech client (Part 5 v4 §5.3, v3): speech to text in a worker; the Professor's voice is Kokoro in a second
// worker (tts.ts) or Indus streamed from our own API. Audio from the mic never leaves the device; the browser only
// ever asks for lines the server stored, by reference.

export type SttEngine = "whisper_hinglish" | "whisper_swift" | "whisper_small_en" | "whisper_turbo" | "moonshine"
export type TtsEngine = "kokoro" | "indus" | "off"

export type SpeechConfig = {
  enabled: boolean
  fake: boolean
  stt: { engine?: SttEngine; model?: string; dtype?: string; languages?: string[]; script?: string; download_mb?: number }
  tts: {
    engine: TtsEngine
    available: boolean
    fallback_from: TtsEngine | null
    model?: string
    voice?: string
    dtype?: string
    languages: string[]
    rate: number
    format?: string
    download_mb: number
  }
  silence_ms: number
  confirm_seconds: number
  credit: string
  disclosure: string
}

export type SpeechPrefs = {
  speech_on: boolean
  speech_lang: string
  speech_light: boolean
  voice_mode: "hold" | "hands_free"
  voice_patience?: "quick" | "normal" | "patient" // hands-free: how long a thinking pause may be (endpoint.ts)
  speech_chosen?: boolean // onboarding only (kept in this browser): the student has said on or off
}

/** What the speech card says the device downloads: speech in, plus Kokoro when it is the voice (Indus runs on our
 *  server). About 157 MB with the defaults. */
export function downloadMb(cfg: SpeechConfig): number {
  return (cfg.stt.download_mb ?? 0) + (cfg.tts.engine === "kokoro" ? cfg.tts.download_mb : 0)
}

/** A transcript, or why the guard dropped the clip (guard.ts). */
export type Transcript = { text: string; dropped: string | null }

const MAX_CLIP_S = 30

let worker: Worker | null = null
let ready: Promise<void> | null = null
let nextId = 1
const waiting = new Map<number, { resolve: (t: Transcript) => void; reject: (e: Error) => void }>()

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
        waiting.get(m.id)?.resolve({ text: m.text, dropped: m.dropped ?? null })
        waiting.delete(m.id)
      } else if (m.type === "error") {
        if (m.id != null) {
          waiting.get(m.id)?.reject(new Error(m.message))
          waiting.delete(m.id)
        } else reject(new Error(m.message))
      }
    }
    worker.postMessage({ type: "load", engine: cfg.stt.engine, model: cfg.stt.model, dtype: cfg.stt.dtype, fake: cfg.fake })
  })
  ready.catch(() => {
    ready = null
  })
  return ready
}

export function transcribe(audio: Float32Array): Promise<Transcript> {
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

/** Record until `stop()` (a tap or a release ends it), then decode to 16 kHz mono for the worker. */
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

/** How loud the mic is right now, 0 to 1, read from the stream already open. On this device only: nothing is sent. */
export function meter(stream: MediaStream): { read: () => number; close: () => void } {
  const ctx = new AudioContext()
  const src = ctx.createMediaStreamSource(stream)
  const an = ctx.createAnalyser()
  an.fftSize = 1024
  src.connect(an)
  const buf = new Float32Array(an.fftSize)
  return {
    read: () => {
      an.getFloatTimeDomainData(buf)
      let sum = 0
      for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i]
      return Math.min(1, Math.sqrt(sum / buf.length) * 6) // speech sits around 0.02-0.15 RMS
    },
    close: () => {
      src.disconnect()
      void ctx.close()
    },
  }
}

/** A short tone when the mic opens (rising) and closes (falling), so the student hears the state as well as sees it. */
export function micTone(up: boolean): void {
  try {
    const ctx = new AudioContext()
    const o = ctx.createOscillator()
    const g = ctx.createGain()
    o.type = "sine"
    o.frequency.setValueAtTime(up ? 660 : 880, ctx.currentTime)
    o.frequency.linearRampToValueAtTime(up ? 880 : 660, ctx.currentTime + 0.08)
    g.gain.setValueAtTime(0.0001, ctx.currentTime)
    g.gain.exponentialRampToValueAtTime(0.08, ctx.currentTime + 0.01)
    g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.1)
    o.connect(g).connect(ctx.destination)
    o.start()
    o.stop(ctx.currentTime + 0.11)
    o.onended = () => void ctx.close()
  } catch {}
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

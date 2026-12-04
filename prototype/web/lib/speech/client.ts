// The speech client (Part 5 v4 §5.3, v3): speech to text in a worker; the Professor's voice is streamed from our own
// API (Supertonic 3 or Kokoro from the tts container, §5.20, or Indus), or made on this device in a second worker
// (tts.ts). Audio from the mic never leaves the device; the browser only
// ever asks for lines the server stored, by reference.

export type SttDevice = "wasm" | "webgpu"
export type SttEngine = "whisper_hinglish" | "whisper_swift" | "whisper_small_en" | "whisper_turbo" | "moonshine"
  | "parakeet"
export type TtsEngine = "kokoro" | "supertonic" | "indus" | "off"

/** Is the voice made in this browser from the web image's files (the TTS worker)? Kokoro and Supertonic are, unless
 *  the server makes them (`where: "server"`, §5.20); Indus is always the server's. */
export const browserVoice = (tts?: { engine?: TtsEngine | null; where?: TtsWhere | null } | null) =>
  !!tts && (tts.engine === "kokoro" || tts.engine === "supertonic") && tts.where !== "server"
export type TtsWhere = "server" | "browser"

export type SttConfig = {
  engine?: SttEngine
  model?: string
  dtype?: string
  device?: SttDevice
  languages?: string[]
  script?: string
  download_mb?: number
  fallback?: SttConfig // the CPU model to use where `device` (WebGPU) isn't there or fails to load
}

export type SpeechConfig = {
  enabled: boolean
  fake: boolean
  stt: SttConfig
  tts: {
    engine: TtsEngine
    where?: TtsWhere | null // server: streamed from our API as 24 kHz PCM; browser: made in this tab
    available: boolean
    fallback_from: TtsEngine | "server" | null
    model?: string
    voice?: string
    dtype?: string
    steps?: number // Supertonic's denoising steps
    device?: SttDevice // webgpu by default for a browser voice; tts.ts uses the CPU where WebGPU isn't there or fails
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
  return (cfg.stt.download_mb ?? 0) + (browserVoice(cfg.tts) ? cfg.tts.download_mb : 0)
}

/** Can this browser run a WebGPU model with fp16 weights (Whisper turbo q4f16)? An adapter alone isn't enough: without
 *  shader-f16 the fp16 parts of the model don't load. */
export async function webgpuF16(): Promise<boolean> {
  try {
    const gpu = (navigator as Navigator & { gpu?: { requestAdapter(): Promise<{ features: Set<string> } | null> } }).gpu
    const adapter = gpu ? await gpu.requestAdapter() : null
    return !!adapter && adapter.features.has("shader-f16")
  } catch {
    return false
  }
}

/** The speech-in model for this device: a WebGPU model where the browser can run it, else its CPU fallback. Call it on
 *  the config before anything reads cfg.stt, so the download size, the files and the worker all agree. */
export async function resolveStt(cfg: SpeechConfig): Promise<SpeechConfig> {
  const fb = cfg.stt.fallback
  if (!fb || cfg.stt.device !== "webgpu" || cfg.fake || (await webgpuF16())) return cfg
  return { ...cfg, stt: fb }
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
        } else onLoadError(m.message)
      }
    }
    const load = (s: SttConfig) =>
      worker!.postMessage({ type: "load", engine: s.engine, model: s.model, dtype: s.dtype, device: s.device ?? "wasm",
                            fake: cfg.fake })
    let fellBack = false
    const onLoadError = (message: string) => {
      // WebGPU said yes but the model still failed (a driver, memory): use the CPU model rather than no speech
      if (!fellBack && cfg.stt.fallback) {
        fellBack = true
        console.warn(`speech: ${cfg.stt.engine} didn't load on ${cfg.stt.device} (${message}); using ${cfg.stt.fallback.engine}`)
        load(cfg.stt.fallback)
      } else reject(new Error(message))
    }
    load(cfg.stt)
  })
  ready.catch(() => {
    ready = null
    worker?.terminate() // a failed load leaves nothing running; the next loadSpeech starts a fresh worker
    worker = null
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

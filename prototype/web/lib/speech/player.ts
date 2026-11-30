// The Professor's voice in the browser (Part 5 v4 §5.5 step 6, v3 §5.3): one stored line at a time, by reference.
// Two sources behind one interface:
//   IndusSource   16-bit PCM at 24 kHz streamed from our API (which streams it from the voice container); chunks play
//                 as they arrive, so the first words play before the line is finished.
//   KokoroSource  the line's stored text from our API (by ref), synthesised in the TTS worker on this device. While
//                 line n plays, line n+1 is synthesised (prefetch, §5.5 step 8).
// Queueing, stop() (barge-in) and the `played` count are the same for both. A line that fails stays a caption.
import type { SpeechConfig } from "@/lib/speech/client"
import { cancelVoice, loadVoice, synthesise } from "@/lib/speech/tts"

const RATE = 24000

export type Line = { ref: string; sid: string | null }

/** Hands audio to `play` as it becomes available; resolves when the line's audio has all been handed over. */
export interface Source {
  audio(line: Line, signal: AbortSignal, play: (pcm: Float32Array) => void): Promise<void>
  prefetch?(line: Line): void
  cancel?(): void
}

function lineUrl(kind: "tts" | "say", l: Line) {
  const q = `ref=${encodeURIComponent(l.ref)}`
  // onboarding lines (onb:<draft>:<key>), before a student exists: only that draft's route serves them. Indus has no
  // onboarding route, so with Indus such a line stays a caption.
  if (l.ref.startsWith("onb:")) return `/api/onboarding/${encodeURIComponent(l.ref.split(":")[1])}/say?${q}`
  return l.sid ? `/api/students/${encodeURIComponent(l.sid)}/speech/${kind}?${q}` : `/api/speech/${kind}?${q}`
}

export class IndusSource implements Source {
  async audio(line: Line, signal: AbortSignal, play: (pcm: Float32Array) => void) {
    const r = await fetch(lineUrl("tts", line), { signal, cache: "no-store" })
    if (!r.ok || !r.body) throw new Error(`voice ${r.status}`)
    const reader = r.body.getReader()
    let carry = new Uint8Array(0)
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      const bytes = new Uint8Array(carry.length + value.length)
      bytes.set(carry)
      bytes.set(value, carry.length)
      const even = bytes.length - (bytes.length % 2)
      carry = bytes.slice(even)
      if (!even) continue
      const pcm = new Int16Array(bytes.buffer, bytes.byteOffset, even / 2)
      const f = new Float32Array(pcm.length)
      for (let i = 0; i < pcm.length; i++) f[i] = pcm[i] / 32768
      play(f)
    }
  }
}

export class KokoroSource implements Source {
  private pending = new Map<string, Promise<Float32Array | null>>()
  constructor(private cfg: SpeechConfig) {}

  private key(l: Line) {
    return `${l.sid ?? ""}|${l.ref}`
  }

  private make(line: Line): Promise<Float32Array | null> {
    return (async () => {
      const r = await fetch(lineUrl("say", line), { cache: "no-store" })
      if (!r.ok) throw new Error(`say ${r.status}`)
      const { say, lang } = (await r.json()) as { say: string; lang: string }
      if (lang === "hi") return null // never feed Hindi to an English phonemiser: the line stays a caption (§5.5 step 7)
      await loadVoice(this.cfg)
      return synthesise(say)
    })()
  }

  private get(line: Line) {
    const k = this.key(line)
    let p = this.pending.get(k)
    if (!p) {
      p = this.make(line)
      p.catch(() => {})
      this.pending.set(k, p)
    }
    return p
  }

  prefetch(line: Line) {
    this.get(line)
  }

  async audio(line: Line, signal: AbortSignal, play: (pcm: Float32Array) => void) {
    const p = this.get(line)
    try {
      const pcm = await p
      if (pcm && !signal.aborted) play(pcm)
    } finally {
      this.pending.delete(this.key(line))
    }
  }

  cancel() {
    this.pending.clear()
    cancelVoice()
  }
}

export class Player {
  private ctx: AudioContext | null = null
  private queue: Line[] = []
  private busy = false
  private abort: AbortController | null = null
  private sources: AudioBufferSourceNode[] = []
  private endAt = 0
  played = 0 // lines finished, for spoken_upto
  onState: (playing: boolean) => void = () => {}

  constructor(private source: Source = new IndusSource()) {}

  get playing() {
    return this.busy
  }

  /** Must be called from a user gesture once (mobile Safari), e.g. the mic press. */
  unlock() {
    if (!this.ctx) this.ctx = new AudioContext({ sampleRate: RATE })
    if (this.ctx.state === "suspended") void this.ctx.resume()
  }

  enqueue(lines: Line[]) {
    this.queue.push(...lines)
    if (!this.busy) void this.next()
  }

  stop() {
    this.queue = []
    this.abort?.abort()
    this.source.cancel?.()
    for (const s of this.sources) {
      try {
        s.stop()
      } catch {}
    }
    this.sources = []
    this.busy = false
    this.onState(false)
  }

  private schedule(pcm: Float32Array) {
    const ctx = this.ctx!
    const buf = ctx.createBuffer(1, pcm.length, RATE)
    buf.getChannelData(0).set(pcm)
    const src = ctx.createBufferSource()
    src.buffer = buf
    src.connect(ctx.destination)
    const at = Math.max(ctx.currentTime, this.endAt)
    src.start(at)
    this.endAt = at + buf.duration
    this.sources.push(src)
  }

  private async next(): Promise<void> {
    const line = this.queue.shift()
    if (!line) {
      this.busy = false
      this.onState(false)
      return
    }
    this.busy = true
    this.onState(true)
    this.unlock()
    const ctx = this.ctx!
    const abort = (this.abort = new AbortController())
    try {
      this.endAt = Math.max(ctx.currentTime + 0.05, this.endAt)
      const audio = this.source.audio(line, abort.signal, (pcm) => this.schedule(pcm))
      if (this.queue[0]) this.source.prefetch?.(this.queue[0]) // line n+1 is made while line n plays
      await audio
      const wait = Math.max(0, (this.endAt - ctx.currentTime) * 1000)
      await new Promise((res) => window.setTimeout(res, wait))
      if (abort.signal.aborted) return
      this.played += 1
    } catch {
      if (abort.signal.aborted) return
    }
    this.sources = []
    await this.next()
  }
}

/** Where the browser's own voices can stand in when the voice service is down: only voices marked local. */
export function speakLocally(text: string, lang = "en-IN"): boolean {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return false
  const v = window.speechSynthesis.getVoices().find((x) => x.localService && x.lang.startsWith(lang.slice(0, 2)))
  if (!v) return false
  const u = new SpeechSynthesisUtterance(text)
  u.voice = v
  window.speechSynthesis.speak(u)
  return true
}

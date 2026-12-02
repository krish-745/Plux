// The Professor's voice in the browser (Part 5 v4 §5.5 step 6, v3 §5.3): one stored line at a time, by reference.
// Two sources behind one interface:
//   ServerSource  16-bit PCM at 24 kHz streamed from our API, which streams it from the tts container (Supertonic 3 or
//                 Kokoro, one sentence per chunk, §5.20) or the voice container (Indus); chunks play as they arrive,
//                 so the first sentence plays while the rest are still being made.
//   KokoroSource  the line's stored text from our API (by ref), synthesised in the TTS worker on this device. While
//                 line n plays, line n+1 is synthesised (prefetch, §5.5 step 8).
// Queueing, stop() (barge-in) and the `played` count are the same for both. A line that fails stays a caption.
import type { SpeechConfig } from "@/lib/speech/client"
import { cancelVoice, loadVoice, synthesise } from "@/lib/speech/tts"
import { splitForVoice } from "@/lib/speech/voice-split"

const RATE = 24000
const LOOKAHEAD = 6 // lines made ahead of the one playing

export type Line = { ref: string; sid: string | null }

// Timings per line, only with this browser's `funda.debug.voice` flag (e2e/voice-gaps.mjs reads them): when the line
// was queued, its text came back, its audio was made, and when its sound started and ended. Off, it costs nothing.
type Mark = "queued" | "text" | "made" | "start" | "end"
const debugOn = () => typeof window !== "undefined" && window.localStorage?.getItem("funda.debug.voice") === "1"
export function mark(ref: string, what: Mark, extra: Record<string, number> = {}) {
  if (!debugOn()) return
  const w = window as unknown as { __fundaVoiceLog?: Record<string, unknown>[] }
  ;(w.__fundaVoiceLog ??= []).push({ ref, what, t: Math.round(performance.now()), ...extra })
}

/** Hands audio to `play` as it becomes available; resolves when the line's audio has all been handed over. */
export interface Source {
  /** the sample rate of the audio it hands over; the AudioContext resamples anything that isn't 24 kHz */
  rate?: number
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

type Buffered = { chunks: Float32Array[]; done: boolean; error: unknown; wake: (() => void) | null; ctrl: AbortController }

/** 16-bit PCM from our API, decoded as it arrives. Lines are fetched ahead (prefetch) one at a time, in queue order:
 *  while line n plays, line n+1's audio is already arriving (2026-12-03, e2e/voice-gaps.mjs: fetching each line only
 *  when its turn came left 0.5-0.8 s of silence between lines, the server's time to its first sentence). One at a time,
 *  because the server makes one line at a time per voice and answers 503 after 5 s of waiting. */
export class ServerSource implements Source {
  private pending = new Map<string, Buffered>()
  private order: Promise<unknown> = Promise.resolve()
  private now: Buffered | null = null // the line playing: a barge-in stops its download too, so the next line can start

  private key(l: Line) {
    return `${l.sid ?? ""}|${l.ref}`
  }

  private start(line: Line): Buffered {
    const b: Buffered = { chunks: [], done: false, error: null, wake: null, ctrl: new AbortController() }
    const poke = () => {
      const w = b.wake
      b.wake = null
      w?.()
    }
    this.order = this.order.then(async () => {
      try {
        if (b.ctrl.signal.aborted) throw new Error("cancelled")
        const r = await fetch(lineUrl("tts", line), { signal: b.ctrl.signal, cache: "no-store" })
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
          b.chunks.push(f)
          poke()
        }
      } catch (e) {
        b.error = e
      } finally {
        b.done = true
        poke()
      }
    })
    this.pending.set(this.key(line), b)
    while (this.pending.size > 12) { // lines made ahead and never played (barge-in): drop the oldest
      const [k, old] = this.pending.entries().next().value as [string, Buffered]
      old.ctrl.abort()
      this.pending.delete(k)
    }
    return b
  }

  prefetch(line: Line) {
    if (!this.pending.has(this.key(line))) this.start(line)
  }

  async audio(line: Line, signal: AbortSignal, play: (pcm: Float32Array) => void) {
    const k = this.key(line)
    const b = this.pending.get(k) ?? this.start(line)
    this.pending.delete(k)
    this.now = b
    let i = 0
    for (;;) {
      while (i < b.chunks.length) play(b.chunks[i++])
      if (b.done || signal.aborted) break
      await new Promise<void>((res) => (b.wake = res))
    }
    if (b.error && !signal.aborted) throw b.error
  }

  cancel() {
    this.now?.ctrl.abort()
    for (const b of this.pending.values()) b.ctrl.abort()
    this.pending.clear()
  }
}

/** A voice made in the browser's TTS worker: Kokoro (24 kHz) or Supertonic 3 (44.1 kHz). */
export class KokoroSource implements Source {
  // per line, its pieces' audio, each a promise (made in the worker, one at a time, in queue order)
  private pending = new Map<string, Promise<Promise<Float32Array>[]>>()
  // lines are handed to the worker in the order they were queued, even if their text comes back out of order
  private order: Promise<unknown> = Promise.resolve()
  constructor(private cfg: SpeechConfig) {}

  get rate() {
    return this.cfg.tts.rate || RATE
  }

  private key(l: Line) {
    return `${l.sid ?? ""}|${l.ref}`
  }

  private make(line: Line): Promise<Promise<Float32Array>[]> {
    const text = (async () => {
      const r = await fetch(lineUrl("say", line), { cache: "no-store" })
      if (!r.ok) throw new Error(`say ${r.status}`)
      const got = (await r.json()) as { say: string; lang: string }
      mark(line.ref, "text", { chars: got.say.length })
      return got
    })()
    const turn = this.order.then(() => text).then(async ({ say, lang }) => {
      if (lang === "hi") return [] // never feed Hindi to an English phonemiser: the line stays a caption (§5.5 step 7)
      await loadVoice(this.cfg)
      // shorter pieces: the first sound comes sooner and each next piece is ready sooner (voice-split.ts)
      return splitForVoice(say).map((piece) => {
        const p = synthesise(piece)
        p.catch(() => {})
        return p
      })
    })
    this.order = turn.catch(() => {})
    return turn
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
    try {
      const pieces = await this.get(line)
      let ms = 0
      for (const piece of pieces) {
        const pcm = await piece
        if (signal.aborted) return
        ms += (pcm.length / this.rate) * 1000
        play(pcm) // pieces play back to back: Player.schedule queues each after the last
      }
      mark(line.ref, "made", { audio_ms: Math.round(ms) })
    } finally {
      this.pending.delete(this.key(line))
    }
  }

  cancel() {
    this.pending.clear()
    this.order = Promise.resolve()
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

  constructor(private source: Source = new ServerSource()) {}

  get playing() {
    return this.busy
  }

  /** Must be called from a user gesture once (mobile Safari), e.g. the mic press. */
  unlock() {
    if (!this.ctx) this.ctx = new AudioContext({ sampleRate: RATE })
    if (this.ctx.state === "suspended") void this.ctx.resume()
  }

  enqueue(lines: Line[]) {
    for (const l of lines) mark(l.ref, "queued")
    this.queue.push(...lines)
    if (!this.busy) void this.next()
    this.lookahead()
  }

  /** Make a line's audio now without queueing it (the reflex lane's next line), so it plays at once when queued. */
  prefetch(line: Line) {
    this.source.prefetch?.(line)
  }

  /** Start making the next few lines now, not when each one's turn comes (2026-11-30: a line that arrived while
   *  another played used to wait for its turn, then for its audio: seconds of silence). The worker makes them one
   *  at a time in order, so this only removes idle time. */
  private lookahead() {
    for (const l of this.queue.slice(0, LOOKAHEAD)) this.source.prefetch?.(l)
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

  private current: string | null = null

  private schedule(pcm: Float32Array) {
    const ctx = this.ctx!
    const buf = ctx.createBuffer(1, pcm.length, this.source.rate ?? RATE)
    buf.getChannelData(0).set(pcm)
    const src = ctx.createBufferSource()
    src.buffer = buf
    src.connect(ctx.destination)
    const at = Math.max(ctx.currentTime, this.endAt)
    src.start(at)
    if (this.current) {
      const now = performance.now()
      mark(this.current, "start", { t_audio: Math.round(now + (at - ctx.currentTime) * 1000) })
      mark(this.current, "end", { t_audio: Math.round(now + (at + buf.duration - ctx.currentTime) * 1000) })
    }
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
    this.current = line.ref
    try {
      this.endAt = Math.max(ctx.currentTime + 0.05, this.endAt)
      const audio = this.source.audio(line, abort.signal, (pcm) => this.schedule(pcm))
      this.lookahead() // the lines after this one are made while it plays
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

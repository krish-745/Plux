/**
 * Plux's voice out: s16le 24 kHz PCM streamed per spoken line (`audio_start` → binary frames → `audio_end`), played
 * through Web Audio. A clip buffers until the Board's line claims it, then starts on its first frame; it exposes a
 * clock (ms of the line heard so far) and its real duration, which the line clock reads (lineClock.ts).
 *
 * The AudioContext is injectable so the tests drive a fake one in Node.
 */
import { RATE, decodeS16 } from './pcm'
import type { LineClock } from './lineClock'

/** The slice of an AudioContext the player uses. */
export interface Ctx {
  readonly currentTime: number
  readonly state: string
  readonly destination: unknown
  createBuffer(channels: number, length: number, rate: number): { copyToChannel(src: Float32Array, ch: number): void }
  createBufferSource(): {
    buffer: unknown
    connect(dest: unknown): unknown
    start(when: number): void
    stop(when?: number): void
    disconnect(): void
  }
  suspend(): Promise<void>
  resume(): Promise<void>
}

/** ms a char of Plux's voice, for a duration guess while a clip's audio still streams, until the session's own
 *  clips have measured it (PcmPlayer.msPerChar). */
export const MS_PER_CHAR = 1000 / 15
/** Scheduling slack: a chunk that arrives late starts this far ahead of now, not in the past. */
const SLACK_S = 0.02

export class Clip implements LineClock {
  readonly seq: number
  text: string
  private carry: Uint8Array = new Uint8Array(0)
  private waiting: Float32Array[] = []
  private nodes: ReturnType<Ctx['createBufferSource']>[] = []
  /** Samples received so far. */
  samples = 0
  /** Real duration from audio_end, in ms. */
  endMs: number | null = null
  ended = false
  private startAt: number | null = null
  private nextAt = 0
  private gapS = 0
  private stoppedAt: number | null = null
  claimed = false
  private firstWake: (() => void)[] = []

  constructor(
    seq: number,
    text: string,
    private ctx: () => Ctx | null,
    readonly rate = RATE,
    private msPerChar: () => number = () => MS_PER_CHAR
  ) {
    this.seq = seq
    this.text = text
  }

  get hasAudio() {
    return this.samples > 0
  }
  get started() {
    return this.startAt !== null
  }
  get stopped() {
    return this.stoppedAt !== null
  }

  /** Resolves on the first frame, or when the clip ends or stops with none. */
  firstFrame(): Promise<void> {
    if (this.hasAudio || this.ended || this.stopped) return Promise.resolve()
    return new Promise((r) => this.firstWake.push(r))
  }
  private wake() {
    const w = this.firstWake
    this.firstWake = []
    w.forEach((f) => f())
  }

  push(bytes: Uint8Array) {
    if (this.stopped) return
    const { pcm, carry } = decodeS16(bytes, this.carry)
    this.carry = carry
    if (!pcm.length) return
    this.samples += pcm.length
    if (this.started) this.schedule(pcm)
    else this.waiting.push(pcm)
    this.wake()
  }

  end(durationMs?: number) {
    this.ended = true
    this.endMs = durationMs && durationMs > 0 ? durationMs : (this.samples / this.rate) * 1000
    this.wake()
  }

  /** Starts playback now: whatever has arrived is scheduled back to back, later frames join the end. */
  start() {
    const c = this.ctx()
    if (!c || this.started || this.stopped) return
    this.startAt = c.currentTime + SLACK_S
    this.nextAt = this.startAt
    for (const pcm of this.waiting) this.schedule(pcm)
    this.waiting = []
  }

  private schedule(pcm: Float32Array) {
    const c = this.ctx()
    if (!c) return
    /* An underrun (the next chunk came after the last one finished) leaves a gap; the clock leaves it out. */
    const floor = c.currentTime + SLACK_S
    if (this.nextAt < floor) {
      this.gapS += floor - this.nextAt
      this.nextAt = floor
    }
    const buf = c.createBuffer(1, pcm.length, this.rate)
    buf.copyToChannel(pcm, 0)
    const node = c.createBufferSource()
    node.buffer = buf
    node.connect(c.destination)
    node.start(this.nextAt)
    this.nodes.push(node)
    this.nextAt += pcm.length / this.rate
  }

  /** ms of this line heard so far. */
  now(): number {
    if (this.stoppedAt !== null) return this.stoppedAt
    const c = this.ctx()
    if (!c || this.startAt === null) return 0
    const heard = (c.currentTime - this.startAt - this.gapS) * 1000
    return Math.max(0, Math.min(heard, (this.samples / this.rate) * 1000))
  }

  /** The real duration once audio_end came; until then the longer of the audio so far and a guess from the text. */
  duration(): number {
    if (this.endMs !== null) return this.endMs
    return Math.max((this.samples / this.rate) * 1000, this.text.length * this.msPerChar())
  }

  done(): boolean {
    if (this.stopped) return true
    if (!this.ended || !this.started) return false
    const c = this.ctx()
    return !c || c.currentTime >= this.nextAt
  }

  cut() {
    return this.stopped
  }

  /** Stops the sound at once; returns the ms that were heard (spoken_upto_ms). */
  stop(): number {
    if (this.stopped) return this.stoppedAt!
    const heard = this.now()
    this.stoppedAt = heard
    for (const n of this.nodes) {
      try {
        n.stop()
        n.disconnect()
      } catch {
        /* already finished */
      }
    }
    this.nodes = []
    this.waiting = []
    this.wake()
    return heard
  }
}

/** Every clip by seq, the one playing, and the context they share. */
export class PcmPlayer {
  private clips = new Map<number, Clip>()
  /** Seqs at or below this were interrupted: their late frames are dropped. */
  private deadBelow = -1
  current: Clip | null = null

  /** This voice's pace, learned from each finished clip (a running mean), so a streaming line's duration guess is
   *  close from the second line on and its caption barely moves when the real duration lands. */
  msPerChar = MS_PER_CHAR
  private measured = 0

  constructor(private ctx: () => Ctx | null) {}

  /** A `say` line arrived: its clip exists before its audio does. */
  expect(seq: number, text: string): Clip | null {
    if (seq <= this.deadBelow) return null
    let c = this.clips.get(seq)
    if (!c) {
      c = new Clip(seq, text, this.ctx, RATE, () => this.msPerChar)
      this.clips.set(seq, c)
      while (this.clips.size > 24) this.clips.delete(this.clips.keys().next().value!)
    } else if (text) c.text = text
    return c
  }

  audioStart(seq: number) {
    return this.expect(seq, '')
  }

  audio(seq: number, bytes: Uint8Array) {
    if (seq <= this.deadBelow) return
    ;(this.clips.get(seq) ?? this.expect(seq, ''))?.push(bytes)
  }

  audioEnd(seq: number, ms?: number) {
    if (seq <= this.deadBelow) return
    const c = this.clips.get(seq)
    if (!c) return
    c.end(ms)
    const len = c.text.trim().length
    if (len >= 12 && c.endMs) {
      const pace = c.endMs / len
      this.measured = Math.min(this.measured + 1, 5)
      this.msPerChar += (pace - this.msPerChar) / this.measured
    }
  }

  /** The first unclaimed clip whose text is this line (spacing and focus tags aside). */
  find(text: string): Clip | null {
    const key = norm(text)
    for (const c of this.clips.values()) if (!c.claimed && !c.stopped && norm(c.text) === key) return c
    return null
  }

  get(seq: number) {
    return this.clips.get(seq) ?? null
  }

  /** True while a line's sound is going. */
  get speaking() {
    const c = this.current
    return !!c && c.started && !c.done()
  }

  /** Barge-in: the line playing stops at once and every queued clip goes. Returns what to tell the server. */
  stopAll(): { seq: number; spoken_upto_ms: number } | null {
    const c = this.current
    const out = c && c.started && !c.done() ? { seq: c.seq, spoken_upto_ms: Math.round(c.stop()) } : null
    for (const k of this.clips.values()) {
      k.stop()
      this.deadBelow = Math.max(this.deadBelow, k.seq)
    }
    this.clips.clear()
    this.current = null
    return out
  }

  /** A new session or turn numbering: forget the dead-seq floor. */
  reset() {
    this.stopAll()
    this.deadBelow = -1
  }
}

const norm = (t: string) => t.replace(/<\/?f\b[^>]*>/g, '').replace(/\s+/g, ' ').trim()

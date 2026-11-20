// The Professor's voice in the browser (Part 5 v3 §5.3): one stored line at a time, by reference, streamed as 16-bit
// PCM at 24 kHz from our own API (which streams it from the voice container). Chunks are scheduled back to back as
// they arrive, so the first words play before the line is finished. stop() ends playback and aborts the fetch
// (barge-in); the voice service stops synthesising when the connection drops.

const RATE = 24000

export type Line = { ref: string; sid: string | null }

export class Player {
  private ctx: AudioContext | null = null
  private queue: Line[] = []
  private busy = false
  private abort: AbortController | null = null
  private sources: AudioBufferSourceNode[] = []
  private endAt = 0
  played = 0 // lines finished, for spoken_upto
  onState: (playing: boolean) => void = () => {}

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
    for (const s of this.sources) {
      try {
        s.stop()
      } catch {}
    }
    this.sources = []
    this.busy = false
    this.onState(false)
  }

  private url(l: Line) {
    const q = `ref=${encodeURIComponent(l.ref)}`
    return l.sid ? `/api/students/${encodeURIComponent(l.sid)}/speech/tts?${q}` : `/api/speech/tts?${q}`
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
    this.abort = new AbortController()
    try {
      const r = await fetch(this.url(line), { signal: this.abort.signal, cache: "no-store" })
      if (!r.ok || !r.body) throw new Error(`voice ${r.status}`) // the line stays as a caption
      const reader = r.body.getReader()
      let carry = new Uint8Array(0)
      this.endAt = Math.max(ctx.currentTime + 0.05, this.endAt)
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
        const buf = ctx.createBuffer(1, pcm.length, RATE)
        const ch = buf.getChannelData(0)
        for (let i = 0; i < pcm.length; i++) ch[i] = pcm[i] / 32768
        const src = ctx.createBufferSource()
        src.buffer = buf
        src.connect(ctx.destination)
        const at = Math.max(ctx.currentTime, this.endAt)
        src.start(at)
        this.endAt = at + buf.duration
        this.sources.push(src)
      }
      const wait = Math.max(0, (this.endAt - ctx.currentTime) * 1000)
      await new Promise((res) => window.setTimeout(res, wait))
      this.played += 1
    } catch {
      if (this.abort?.signal.aborted) return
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

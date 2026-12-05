/**
 * PCM helpers for Plux's voice (04b §A.4, the live contract): the server streams 16-bit little-endian mono at 24 kHz,
 * each binary frame led by its line's seq as a uint32 LE. Pure, so the tests run them in Node.
 */

export const RATE = 24000

/** A binary frame from the live socket: its line's seq and the PCM bytes after the 4-byte header. */
export function splitFrame(buf: ArrayBuffer | Uint8Array): { seq: number; pcm: Uint8Array } | null {
  const b = buf instanceof Uint8Array ? buf : new Uint8Array(buf)
  if (b.length < 4) return null
  const seq = new DataView(b.buffer, b.byteOffset, 4).getUint32(0, true)
  return { seq, pcm: b.subarray(4) }
}

/** s16le bytes to floats. A frame can end mid-sample: the odd byte comes back as `carry` for the next frame. */
export function decodeS16(bytes: Uint8Array, carry: Uint8Array = new Uint8Array(0)): { pcm: Float32Array; carry: Uint8Array } {
  const all = carry.length ? concat(carry, bytes) : bytes
  const even = all.length - (all.length % 2)
  const view = new DataView(all.buffer, all.byteOffset, even)
  const pcm = new Float32Array(even / 2)
  for (let i = 0; i < pcm.length; i++) pcm[i] = view.getInt16(i * 2, true) / 32768
  return { pcm, carry: all.slice(even) }
}

/** Floats to s16le bytes (for the synthetic clip the timing run plays, and for tests). */
export function encodeS16(pcm: Float32Array): Uint8Array {
  const out = new Uint8Array(pcm.length * 2)
  const view = new DataView(out.buffer)
  for (let i = 0; i < pcm.length; i++) view.setInt16(i * 2, Math.round(Math.max(-1, Math.min(1, pcm[i]!)) * 0x7fff), true)
  return out
}

/** A binary frame as the server sends it: seq header, then PCM bytes. */
export function makeFrame(seq: number, pcm: Uint8Array): Uint8Array {
  const out = new Uint8Array(4 + pcm.length)
  new DataView(out.buffer).setUint32(0, seq, true)
  out.set(pcm, 4)
  return out
}

/** Linear resample to 16 kHz mono, what speech to text takes. */
export function to16k(pcm: Float32Array, rate: number): Float32Array {
  if (rate === 16000) return pcm
  const n = Math.floor((pcm.length * 16000) / rate)
  const out = new Float32Array(n)
  const step = rate / 16000
  for (let i = 0; i < n; i++) {
    const x = i * step
    const j = Math.floor(x)
    const f = x - j
    out[i] = (pcm[j] ?? 0) * (1 - f) + (pcm[j + 1] ?? 0) * f
  }
  return out
}

/**
 * A stand-in voice for a line when the backend isn't up: a soft tone, one pulse per word, the pulse lengths in
 * proportion to each word's letters, so a word's sound sits where the char-offset maths says it does.
 * Used only by the timing run (`funda.voice.synth`), never in a real session.
 */
export function synthLine(text: string, msPerChar = 62): Float32Array {
  const words = text.split(' ')
  const chars = Math.max(1, text.length)
  const total = Math.round((chars * msPerChar * RATE) / 1000)
  const out = new Float32Array(total)
  let at = 0
  for (const w of words) {
    const len = Math.round(((w.length + 1) / chars) * total)
    const on = Math.round(len * 0.8)
    for (let i = 0; i < on && at + i < total; i++) {
      const env = Math.sin((Math.PI * i) / on)
      out[at + i] = 0.18 * env * Math.sin((2 * Math.PI * 220 * (at + i)) / RATE)
    }
    at += len
  }
  return out
}

function concat(a: Uint8Array, b: Uint8Array) {
  const out = new Uint8Array(a.length + b.length)
  out.set(a)
  out.set(b, a.length)
  return out
}

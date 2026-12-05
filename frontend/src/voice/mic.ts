/**
 * The microphone: raw frames with their loudness, so push-to-talk keeps the clip and the call can hear speech start
 * and end. Echo cancellation on, so Plux's own voice is taken out before anything listens.
 *
 * The call's speech detector is the one the tech lead's demo settled on (prototype/demo/board.html, VOICE BLOCK): it
 * follows the room's noise floor, needs louder and longer sound to cut Plux off than to start a turn (a cough or the
 * speaker's echo doesn't barge in), and ends a turn after 900 ms of quiet. Pure, so the tests drive it with numbers.
 */

export interface Mic {
  rate: number
  close(): void
}

export async function openMic(onFrame: (f: Float32Array, db: number) => void): Promise<Mic> {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
  const ctx = new AudioContext()
  const src = ctx.createMediaStreamSource(stream)
  const proc = ctx.createScriptProcessor(2048, 1, 1)
  const sink = ctx.createGain()
  sink.gain.value = 0
  proc.onaudioprocess = (e) => {
    const f = new Float32Array(e.inputBuffer.getChannelData(0))
    let sum = 0
    for (let i = 0; i < f.length; i++) sum += f[i]! * f[i]!
    onFrame(f, 20 * Math.log10(Math.sqrt(sum / f.length) + 1e-9))
  }
  src.connect(proc)
  proc.connect(sink)
  sink.connect(ctx.destination)
  return {
    rate: ctx.sampleRate,
    close() {
      try {
        proc.disconnect()
        src.disconnect()
      } catch {
        /* already gone */
      }
      stream.getTracks().forEach((t) => t.stop())
      void ctx.close().catch(() => {})
    }
  }
}

export function joinFrames(frames: Float32Array[]): Float32Array {
  let n = 0
  for (const f of frames) n += f.length
  const out = new Float32Array(n)
  let at = 0
  for (const f of frames) {
    out.set(f, at)
    at += f.length
  }
  return out
}

/** Sound held this long cuts Plux off (a cough or an echo blip doesn't). */
export const BARGE_MS = 350
/** Sound held this long starts a turn while Plux is quiet. */
export const START_MS = 130
/** Quiet this long ends the turn. */
export const END_QUIET_MS = 900
/** A turn longer than this is cut and sent. */
export const MAX_TURN_MS = 25_000

export type Heard = 'barge' | 'start' | 'end' | null

/** The call's speech detector: one frame in, at most one event out. */
export class Detector {
  floor = -60
  private loud = 0
  private quiet = 0
  private turnMs = 0
  hearing = false

  /** `speaking`: Plux's voice is playing, so the bar to cut in is higher. */
  frame(db: number, ms: number, speaking: boolean): Heard {
    if (this.hearing) {
      this.turnMs += ms
      this.quiet = db < Math.max(this.floor + 8, -55) ? this.quiet + ms : 0
      if (this.quiet >= END_QUIET_MS || this.turnMs >= MAX_TURN_MS) {
        this.hearing = false
        this.quiet = 0
        this.turnMs = 0
        return 'end'
      }
      return null
    }
    if (db < this.floor + 6) this.floor = this.floor * 0.95 + db * 0.05
    const over = speaking ? Math.max(this.floor + 22, -38) : Math.max(this.floor + 14, -50)
    this.loud = db > over ? this.loud + ms : 0
    if (this.loud >= (speaking ? BARGE_MS : START_MS)) {
      this.loud = 0
      this.hearing = true
      this.turnMs = 0
      return speaking ? 'barge' : 'start'
    }
    return null
  }

  reset() {
    this.loud = 0
    this.quiet = 0
    this.turnMs = 0
    this.hearing = false
  }
}

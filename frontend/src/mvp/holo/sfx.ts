/**
 * The pack's sound, all synthesised so nothing is fetched. Ported from the team's own card-pack demo (NOTICE.md),
 * without its mascot's voice. Foil is noise shaped by folds giving way; the rest is a toy chime on one pentatonic
 * scale, so whatever overlaps still agrees.
 *
 * Off by default. `sound.on` is only ever set from a click on the sound button, and that click is the gesture that
 * starts the audio, so nothing plays before someone asks for it.
 */
import { clamp } from './spring'

export interface Sfx {
  rip(v: number): void
  grab(): void
  boing(): void
  pop(flies: boolean): void
  arrive(): void
  tick(): void
  stop(): void
}

const VOLUME = 0.8
/** i steps up a C major pentatonic from C5 */
const note = (i: number) => 440 * 2 ** ((72 + 12 * ((i / 5) | 0) + [0, 2, 4, 7, 9][i % 5]! - 69) / 12)
const coarse = () => typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches

function voices(ctx: AudioContext): Sfx {
  const sr = ctx.sampleRate
  const now = () => ctx.currentTime
  const master = ctx.createGain()
  const limit = ctx.createDynamicsCompressor()
  const room = ctx.createConvolver()
  const wet = ctx.createGain()
  limit.threshold.value = -9
  limit.knee.value = 6
  limit.ratio.value = 8
  limit.attack.value = 0.002
  limit.release.value = 0.1
  master.gain.value = VOLUME
  wet.gain.value = 0.3
  master.connect(limit).connect(ctx.destination)
  room.connect(wet).connect(master)
  const sheet = (channels: number, seconds: number, fill: (d: Float32Array) => void) => {
    const b = ctx.createBuffer(channels, (seconds * sr) | 0, sr)
    for (let c = 0; c < channels; c++) fill(b.getChannelData(c))
    return b
  }
  const hiss = sheet(1, 2, (d) => {
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  })
  /* hundreds of tiny ticks, a few loud and most faint: each is one fold of foil giving way */
  const foil = sheet(1, 2, (d) => {
    for (let n = 0; n < 900; n++) {
      const start = (Math.random() * (d.length - 400)) | 0
      const amp = Math.random() ** 3 * (Math.random() < 0.5 ? -1 : 1)
      const len = (30 + Math.random() * 260) | 0
      for (let i = 0; i < len; i++) d[start + i]! += amp * (Math.random() * 2 - 1) * Math.exp((-i / len) * 5)
    }
  })
  /* a small bright room that darkens as it dies */
  room.buffer = sheet(2, coarse() ? 0.5 : 0.9, (d) => {
    let soft = 0
    for (let i = 0; i < d.length; i++) {
      const k = i / d.length
      soft += (Math.random() * 2 - 1 - soft) * (0.5 - 0.42 * k)
      d[i] = soft * (1 - k) ** 3
    }
  })
  const env = (param: AudioParam, at: number, peak: number, attack: number, dur: number) => {
    param.setValueAtTime(0.0001, at)
    param.exponentialRampToValueAtTime(peak, at + attack)
    param.exponentialRampToValueAtTime(0.0001, at + dur)
  }
  const out = (node: AudioNode, send: number) => {
    node.connect(master)
    if (send) {
      const s = ctx.createGain()
      s.gain.value = send
      node.connect(s).connect(room)
    }
  }
  /** a shaped puff of noise */
  function air({ at = now(), buffer = hiss, from, to, Q = 1, gain, attack = 0.004, dur, send = 0, pan = [0, 0] }: { at?: number; buffer?: AudioBuffer; from: number; to: number; Q?: number; gain: number; attack?: number; dur: number; send?: number; pan?: [number, number] }) {
    const s = ctx.createBufferSource()
    const f = ctx.createBiquadFilter()
    const g = ctx.createGain()
    const p = ctx.createStereoPanner()
    s.buffer = buffer
    s.loop = true
    f.type = 'bandpass'
    f.Q.value = Q
    f.frequency.setValueAtTime(from, at)
    f.frequency.exponentialRampToValueAtTime(to, at + dur)
    env(g.gain, at, gain, attack, dur)
    p.pan.setValueAtTime(pan[0], at)
    p.pan.linearRampToValueAtTime(pan[1], at + dur)
    s.connect(f).connect(g).connect(p)
    out(p, send)
    s.start(at, Math.random() * 1.8)
    s.stop(at + dur + 0.02)
  }
  /** a toy xylophone bar: the note and the two overtones a bar has, which die sooner */
  function chime(freq: number, { at = now(), gain = 0.1, dur = 0.5, send = 0.5, pan = 0 } = {}) {
    const g = ctx.createGain()
    const p = ctx.createStereoPanner()
    g.gain.value = gain
    p.pan.value = pan
    g.connect(p)
    out(p, send)
    for (const [ratio, level, life] of [
      [1, 1, 1],
      [3.9, 0.18, 0.22],
      [9.2, 0.05, 0.08]
    ] as const) {
      const o = ctx.createOscillator()
      const a = ctx.createGain()
      const d = Math.max(0.03, dur * life)
      o.frequency.value = freq * ratio
      env(a.gain, at, level, 0.002, d)
      o.connect(a).connect(g)
      o.start(at)
      o.stop(at + d + 0.02)
    }
  }
  /** a round tone following a contour of [seconds, pitch] points */
  function coo(freq: number, shape: [number, number][], { at = now(), gain = 0.06, attack = 0.008, wobble = 0, send = 0.25 } = {}) {
    const o = ctx.createOscillator()
    const g = ctx.createGain()
    const dur = shape.at(-1)![0] + 0.05
    o.type = 'triangle'
    for (const [s, m] of shape) {
      if (s) o.frequency.exponentialRampToValueAtTime(freq * m, at + s)
      else o.frequency.setValueAtTime(freq * m, at)
    }
    env(g.gain, at, gain, attack, dur)
    if (wobble) {
      const l = ctx.createOscillator()
      const d = ctx.createGain()
      l.frequency.value = 24
      d.gain.value = freq * wobble
      l.connect(d).connect(o.frequency)
      l.start(at)
      l.stop(at + dur + 0.02)
    }
    o.connect(g)
    out(g, send)
    o.start(at)
    o.stop(at + dur + 0.02)
  }
  const sparkle = (n: number, at: number, spread: number, level: number) => {
    for (let i = 0; i < n; i++) chime(note((8 + Math.random() * 5) | 0), { at: at + Math.random() ** 1.4 * spread, gain: level * (0.6 + Math.random() * 0.8), dur: 0.35, send: 0.9, pan: Math.random() * 1.4 - 0.7 })
  }
  /* the tear itself never stops playing, it just sits at silence until the hand moves */
  const ripBody = ctx.createBufferSource()
  const ripShape = ctx.createBiquadFilter()
  const ripTop = ctx.createBiquadFilter()
  const ripGain = ctx.createGain()
  ripBody.buffer = foil
  ripBody.loop = true
  ripShape.type = 'bandpass'
  ripShape.Q.value = 0.6
  ripTop.type = 'lowpass'
  ripTop.frequency.value = 6000
  ripGain.gain.value = 0
  ripBody.connect(ripShape).connect(ripTop).connect(ripGain)
  out(ripGain, 0.12)
  ripBody.start()
  let level = 0
  return {
    /* the foil is only as loud as the hand is fast: slow is single crackles, a flick is one long rip */
    rip(v) {
      v = clamp(v, 0, 1)
      if (Math.abs(v - level) < 0.01 && (v || !level)) return
      const rising = v > level
      level = v
      const at = now()
      ripGain.gain.setTargetAtTime(v ** 0.8 * 0.15, at, rising ? 0.008 : 0.05)
      ripShape.frequency.setTargetAtTime(1800 + 2000 * v, at, 0.02)
      ripBody.playbackRate.setTargetAtTime(0.7 + 0.8 * v, at, 0.02)
    },
    grab() {
      air({ buffer: foil, from: 3000, to: 2200, Q: 0.7, gain: 0.3, attack: 0.003, dur: 0.09 })
    },
    /* pulled about and let go */
    boing() {
      coo(340, [[0, 0.8], [0.05, 1.6], [0.12, 0.85], [0.2, 1.25], [0.3, 1]], { gain: 0.12, send: 0.2 })
    },
    pop(flies) {
      const at = now()
      air({ at, from: 5000, to: 1800, Q: 0.9, gain: 0.14, attack: 0.002, dur: 0.1 })
      coo(300, [[0, 0.8], [0.05, 3.4]], { at, gain: 0.3, send: 0.15 })
      if (!flies) return
      air({ at: at + 0.01, from: 500, to: 3200, Q: 0.8, gain: 0.09, attack: 0.2, dur: 0.7, send: 0.6 })
      coo(540, [[0, 1], [0.6, 3]], { at: at + 0.02, gain: 0.03, attack: 0.22, wobble: 0.012, send: 0.6 })
      sparkle(3, at + 0.12, 0.5, 0.018)
    },
    /* comes in from the right and settles with a crinkle */
    arrive() {
      const at = now()
      air({ at, from: 900, to: 2600, gain: 0.06, attack: 0.3, dur: 0.75, send: 0.4, pan: [0.7, 0] })
      air({ at: at + 0.72, buffer: foil, from: 3000, to: 2200, Q: 0.7, gain: 0.16, attack: 0.003, dur: 0.09 })
    },
    tick() {
      coo(880, [[0, 0.9], [0.05, 1.12]], { gain: 0.04, send: 0 })
    },
    stop() {
      master.gain.setTargetAtTime(0, now(), 0.015)
      setTimeout(() => void ctx.close().catch(() => {}), 400)
    }
  }
}

/** sound for the pack, while it is on. Starting it needs a user gesture, so call `start` from a click. */
export const sound = { on: false, sfx: undefined as Sfx | undefined }

export function startSound() {
  if (sound.sfx) return
  const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
  if (!AC) return
  try {
    const ctx = new AC({ latencyHint: 'interactive' })
    const v = voices(ctx)
    /* sound is a nicety: if a voice ever fails, the animation carries on without it */
    sound.sfx = Object.fromEntries(
      Object.entries(v).map(([k, f]) => [
        k,
        (...a: unknown[]) => {
          try {
            ;(f as (...x: unknown[]) => void)(...a)
          } catch {
            /* silent */
          }
        }
      ])
    ) as unknown as Sfx
    void ctx.resume()
  } catch {
    sound.sfx = undefined
  }
}
export function stopSound() {
  sound.sfx?.stop()
  sound.sfx = undefined
}
/** what the pack calls: nothing at all while sound is off */
export const sfx = () => (sound.on ? sound.sfx : undefined)

import { describe, expect, it } from 'vitest'
import { proxy } from 'valtio/vanilla'
import { createVoice } from './voice'
import { encodeS16, makeFrame } from './pcm'
import { fakeCtx } from './fakeCtx'
import { Detector } from './mic'
import type { VoiceOut } from './types'

const LINE = 'Every key left of the root is smaller.'
const tone = (ms: number) => encodeS16(new Float32Array(Math.round(24 * ms)).fill(0.1))
const flush = () => new Promise((r) => setTimeout(r, 0))

function rig(opts: { stt?: string } = {}) {
  const { c, started } = fakeCtx()
  const sent: VoiceOut[] = []
  const frames: ((f: Float32Array, db: number) => void)[] = []
  const v = createVoice({
    ctx: () => c,
    sttAvailable: async () => true,
    stt: { ready: () => true, load: async () => {}, transcribe: async () => opts.stt ?? 'why is it on the left' },
    mic: async (onFrame) => {
      frames.push(onFrame)
      return { rate: 16000, close() {} }
    }
  })
  v.connect({ send: (m) => sent.push(m), conversationId: () => 'conv-1' })
  const S = proxy({ listening: false, muted: false, paused: false })
  v.attach(S)
  v.onEvent({ type: 'speech', up: true })
  return { v, c, sent, S, frames, started }
}

/** Starts LINE on the voice with a clip streaming in; returns the running line and a clock mover. */
function speak(r: ReturnType<typeof rig>, seq = 3) {
  r.v.onEvent({ type: 'say', seq, text: LINE })
  r.v.onEvent({ type: 'audio_start', seq, rate: 24000, format: 'pcm_s16le' })
  r.v.onBinary(makeFrame(seq, tone(1000)))
  r.v.onAudio(seq, tone(1500))
  r.v.onAudioEnd(seq, 2500)
  const words: number[] = []
  const running = r.v.line(LINE, {
    tick: async () => {
      r.c.currentTime += 0.01
      await flush()
      return 10
    },
    show: (n) => words.push(n)
  })
  return { running, words }
}

describe('barge-in', () => {
  it('pressing to talk while Plux speaks stops the sound at once and sends interrupt with what was heard', async () => {
    const r = rig()
    const { running } = speak(r)
    while (r.c.currentTime < 0.9) await flush()
    expect(r.v.player.speaking).toBe(true)
    r.S.listening = true // hold Space
    await flush()
    expect(r.started.every((s) => s.stopped)).toBe(true)
    const it = r.sent.find((m) => m.type === 'interrupt')
    expect(it).toMatchObject({ type: 'interrupt', seq: 3 })
    const upto = (it as { spoken_upto_ms: number }).spoken_upto_ms
    expect(upto).toBeGreaterThan(820)
    expect(upto).toBeLessThan(920)
    const res = await running
    expect(res).toMatchObject({ cut: true, voiced: true })
    expect(r.S.paused).toBe(true) // the lesson holds while the student talks
  })

  it('frames that arrive for a line after the barge-in are dropped', async () => {
    const r = rig()
    speak(r)
    while (r.c.currentTime < 0.3) await flush()
    r.v.barge()
    const n = r.started.length
    r.v.onBinary(makeFrame(3, tone(200)))
    expect(r.started.length).toBe(n)
    expect(r.v.player.get(3)).toBeNull()
  })

  it('release sends the transcribed turn with mode "ptt"', async () => {
    const r = rig()
    r.S.listening = true
    await flush()
    await flush()
    for (let i = 0; i < 10; i++) r.frames[0]!(new Float32Array(1600).fill(0.05), -26) // 1 s at 16 kHz
    r.S.listening = false
    await flush()
    await flush()
    expect(r.sent).toContainEqual({ type: 'turn', text: 'why is it on the left', conversation_id: 'conv-1', voice: true, mode: 'ptt' })
  })

  it('a tap with no speech sends nothing and lets a held lesson go on', async () => {
    const r = rig()
    const { running } = speak(r)
    while (r.c.currentTime < 0.2) await flush()
    r.S.listening = true
    await flush()
    await flush()
    r.S.listening = false
    await flush()
    await running
    expect(r.sent.filter((m) => m.type === 'turn')).toHaveLength(0)
    expect(r.S.paused).toBe(false)
  })

  it('voice off: no clip is played and the line runs on the timer', async () => {
    const r = rig()
    r.S.muted = true
    await flush()
    const { running, words } = speak(r)
    const res = await running
    expect(res.voiced).toBe(false)
    expect(r.started).toHaveLength(0)
    expect(words.at(-1)).toBe(LINE.split(' ').length)
  })

  it('the call detector cuts in only on sound held 350 ms over Plux, and starts a turn sooner when quiet', () => {
    const d = new Detector()
    for (let i = 0; i < 20; i++) d.frame(-62, 40, false) // the room
    let out = null
    let ms = 0
    while (!out) {
      out = d.frame(-20, 40, true)
      ms += 40
    }
    expect(out).toBe('barge')
    expect(ms).toBeGreaterThanOrEqual(350)
    const q = new Detector()
    ms = 0
    out = null
    while (!out) {
      out = q.frame(-20, 40, false)
      ms += 40
    }
    expect(out).toBe('start')
    expect(ms).toBeLessThan(350)
  })
})

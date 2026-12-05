import { describe, expect, it } from 'vitest'
import { proxy } from 'valtio/vanilla'
import { createVoice } from './voice'
import { encodeS16, makeFrame } from './pcm'
import { fakeCtx } from './fakeCtx'
import { Detector } from './mic'
import type { AudioSink, VoiceOut } from './types'
import type { ServerEvent } from '@/live/types'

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
  r.v.onEvent({ type: 'say', seq, text: LINE, focus: [], beat: 1 })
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

describe('on the live client (src/live AudioSink)', () => {
  it('takes Int16 frames through the sink, finds the line by seq, and sends interrupt and ptt turns back through the client', async () => {
    const { c, started } = fakeCtx()
    const calls: unknown[] = []
    let emit: (e: ServerEvent) => void = () => {}
    let sink: AudioSink | null = null
    const client = {
      speechUp: true,
      conversationId: 'conv-9',
      setAudioSink: (s: AudioSink | null) => void (sink = s),
      on: (fn: (e: ServerEvent) => void) => ((emit = fn), () => {}),
      turn: (text: string, opts?: unknown) => void calls.push({ turn: text, opts }),
      interrupt: (seq: number, ms: number) => void calls.push({ interrupt: seq, ms })
    }
    const frames: ((f: Float32Array, db: number) => void)[] = []
    const v = createVoice({
      ctx: () => c,
      sttAvailable: async () => true,
      stt: { ready: () => true, load: async () => {}, transcribe: async () => 'show me again' },
      mic: async (onFrame) => (frames.push(onFrame), { rate: 16000, close() {} })
    })
    const S = proxy({ listening: false, muted: false, paused: false })
    v.attach(S)
    v.bindClient(client, { seqOf: (t) => (t === 'Seven is smaller than eight.' ? 12 : undefined) })
    expect(sink).not.toBeNull()
    emit({ type: 'say', seq: 12, text: 'Seven is smaller than eight.', focus: [], beat: 2 })
    sink!.onAudioStart?.(12, 24000, 'pcm_s16le')
    sink!.onAudio(12, new Int16Array(24 * 1500).fill(3000))
    sink!.onAudioEnd(12, 1500)
    const running = v.line('Seven is smaller than eight.', {
      tick: async () => {
        c.currentTime += 0.01
        await flush()
        return 10
      },
      show: () => {}
    })
    while (c.currentTime < 0.5) await flush()
    expect(started.length).toBeGreaterThan(0)
    S.listening = true
    await flush()
    await flush()
    expect(calls[0]).toMatchObject({ interrupt: 12 })
    expect((calls[0] as { ms: number }).ms).toBeGreaterThan(400)
    expect(await running).toMatchObject({ cut: true, voiced: true })
    for (let i = 0; i < 10; i++) frames[0]!(new Float32Array(1600).fill(0.05), -26)
    S.listening = false
    await flush()
    await flush()
    expect(calls[1]).toEqual({ turn: 'show me again', opts: { voice: true, mode: 'ptt' } })
  })
})

describe('chat-reply lines', () => {
  it('a say with no beat plays on its own, and barge-in stops it too', async () => {
    const r = rig()
    r.v.onEvent({ type: 'say', seq: 20, text: 'Smaller keys go left.', focus: [] })
    r.v.onAudio(20, tone(800))
    r.v.onAudioEnd(20, 800)
    await new Promise((res) => setTimeout(res, 20))
    expect(r.started.length).toBeGreaterThan(0)
    expect(r.v.state.phase).toBe('speaking')
    r.c.currentTime += 0.3
    r.v.barge()
    expect(r.sent[0]).toMatchObject({ type: 'interrupt', seq: 20 })
    expect(r.started.every((s) => s.stopped)).toBe(true)
  })

  it('a beat’s board_say lines (say_seq) wait for the Board’s line clock, even with no beat on the say', async () => {
    const r = rig()
    r.v.onEvent({ type: 'beat', session_id: 's', index: 0, beat: { name: 'placement', commands: [{ command: 'board_say', text: 'Smaller keys go left.', say_seq: [30] }] } })
    r.v.onEvent({ type: 'say', seq: 30, text: 'Smaller keys go left.', focus: [] })
    r.v.onAudio(30, tone(800))
    await new Promise((res) => setTimeout(res, 20))
    expect(r.started).toHaveLength(0)
    expect(r.v.player.get(30)?.claimed).toBe(false)
  })

  it('the server’s grade feedback line is the Board’s to speak: its text is found by seq, and it is never played loose', async () => {
    const r = rig()
    r.v.onEvent({ type: 'graded', session_id: 's', beat: 0, correct: false, feedback_say_seq: 41 })
    const text = r.v.lineText(41, 500)
    setTimeout(() => r.v.onEvent({ type: 'say', seq: 41, text: 'Not this time. It’s 7.', focus: [] }), 60)
    expect(await text).toBe('Not this time. It’s 7.')
    r.v.onAudio(41, tone(500))
    await new Promise((res) => setTimeout(res, 20))
    expect(r.started).toHaveLength(0)
    expect(await r.v.lineText(99, 0)).toBeNull()
  })
})

describe('a cold voice', () => {
  it('a beat line the Board starts before its say event still gets its audio when the first frame comes 3 s late', async () => {
    const r = rig()
    r.v.onEvent({ type: 'beat', session_id: 's', index: 0, beat: { name: 'placement', commands: [{ command: 'board_say', text: LINE, say_seq: [7] }] } })
    let ms = 0
    const running = r.v.line(LINE, {
      tick: async () => {
        r.c.currentTime += 0.02
        ms += 20
        if (ms === 3000) {
          r.v.onEvent({ type: 'say', seq: 7, text: LINE, focus: [] })
          r.v.onAudio(7, tone(1200))
          r.v.onAudioEnd(7, 1200)
        }
        await flush()
        return 20
      },
      show: () => {}
    })
    expect(await running).toMatchObject({ voiced: true })
    expect(r.started.length).toBeGreaterThan(0)
  })
})

describe('speech to text down', () => {
  it('pressing Talk says so on the Board’s toast, lets the mic go at once, and never stops Plux', async () => {
    const { c, started } = fakeCtx()
    const v = createVoice({ ctx: () => c, sttAvailable: async () => false, mic: async () => ({ rate: 16000, close() {} }) })
    const S = proxy({ listening: false, muted: false, paused: false })
    v.attach(S)
    await flush()
    S.listening = true
    await flush()
    await flush()
    expect(S.listening).toBe(false)
    expect(v.state.problem).toMatch(/Speech isn’t on/)
    expect(v.state.phase).not.toBe('recording')
    expect(started).toHaveLength(0)
  })
})

/* voice/talk.ts with fakes: no mic, no model, no audio device. */
import { describe, expect, it, vi } from 'vitest'
import { createTalkVoice } from './talk'
import { encodeS16 } from './pcm'

/** A fake audio context: each source "plays" until the test ends it (or stop() is called). */
function fakeCtx() {
  const live: { onended: (() => void) | null; stopped: boolean }[] = []
  const ctx = {
    state: 'running',
    resume: async () => {},
    destination: {},
    createBuffer: (_c: number, n: number) => ({ getChannelData: () => new Float32Array(n) }),
    createBufferSource: () => {
      const s = { buffer: null, onended: null as (() => void) | null, stopped: false, connect() {}, start() { live.push(s) }, stop() { s.stopped = true; s.onended?.() } }
      return s
    }
  }
  const endCurrent = () => live.shift()?.onended?.()
  return { ctx: () => ctx as never, endCurrent, live }
}

const clip = () => new Response(encodeS16(new Float32Array(2400)) as unknown as BodyInit)
const tick = () => new Promise((r) => setTimeout(r, 0))

describe('createTalkVoice', () => {
  it('plays each line by ref in order, fetching the next ahead, and counts what finished', async () => {
    const f = fakeCtx()
    const fetchMock = vi.fn(async (_u: string) => clip())
    const v = createTalkVoice({ ctx: f.ctx, fetch: fetchMock as never, sid: () => 'S9' })
    const done = v.speak('T1', [{ say: 'A.', ref: 'turn:pT1:1' }, { say: 'B.', ref: 'turn:pT1:2' }])
    await tick(); await tick()
    expect(fetchMock.mock.calls.map((c) => c[0])).toEqual(['/api/students/S9/speech/tts?ref=turn%3ApT1%3A1', '/api/students/S9/speech/tts?ref=turn%3ApT1%3A2'])
    expect(v.phase()).toBe('speaking')
    f.endCurrent()
    await tick(); await tick()
    // cut in during the second line: one line was heard whole
    expect(v.stop()).toEqual({ turnId: 'T1', upto: 1 })
    await done
    expect(v.phase()).toBe('idle')
  })

  it('queues the next line to start the moment the last one ends, not after it (no gap)', async () => {
    const at: number[] = []
    const ctx = {
      currentTime: 5,
      state: 'running',
      resume: async () => {},
      destination: {},
      createBuffer: (_c: number, n: number) => ({ getChannelData: () => new Float32Array(n) }),
      createBufferSource: () => ({ buffer: null, onended: null, connect() {}, start(w: number) { at.push(w) }, stop() {} })
    }
    const v = createTalkVoice({ ctx: () => ctx as never, fetch: vi.fn(async () => clip()) as never })
    void v.speak('T1', [{ say: 'A.', ref: 'turn:pT1:1' }, { say: 'B.', ref: 'turn:pT1:2' }, { say: 'C.', ref: 'turn:pT1:3' }])
    for (let i = 0; i < 6; i++) await tick()
    // each clip is 2400 samples at 24 kHz = 0.1 s; both later lines are queued before the first has ended
    expect(at.length).toBe(3)
    expect(at[1]! - at[0]!).toBeCloseTo(0.1, 6)
    expect(at[2]! - at[1]!).toBeCloseTo(0.1, 6)
  })

  it('a line whose audio fails is skipped (captions only), the rest still plays', async () => {
    const f = fakeCtx()
    const fetchMock = vi.fn(async (u: string) => (u.includes('%3A1') ? new Response('', { status: 503 }) : clip()))
    const v = createTalkVoice({ ctx: f.ctx, fetch: fetchMock as never })
    const done = v.speak('T1', [{ say: 'A.', ref: 'turn:pT1:1' }, { say: 'B.', ref: 'turn:pT1:2' }])
    await tick(); await tick(); await tick()
    expect(f.live.length).toBe(1)
    f.endCurrent()
    await done
    expect(v.stop()).toBeNull()
  })

  it('a fixed reflex line plays from the no-student route', async () => {
    const f = fakeCtx()
    const fetchMock = vi.fn(async (_u: string) => clip())
    const v = createTalkVoice({ ctx: f.ctx, fetch: fetchMock as never })
    v.reflex('tpl:reflex.got_it')
    await tick(); await tick()
    expect(fetchMock.mock.calls[0]![0]).toBe('/api/speech/tts?ref=tpl%3Areflex.got_it')
    expect(f.live.length).toBe(1)
  })

  it('hold then release turns the clip into text; a tap gives nothing', async () => {
    let push: ((f: Float32Array, db: number) => void) | null = null
    const mic = vi.fn(async (on: (f: Float32Array, db: number) => void) => ((push = on), { rate: 16000, close() {} }))
    const stt = { ready: () => true, load: async () => {}, transcribe: vi.fn(async () => 'why is this here') }
    const v = createTalkVoice({ mic: mic as never, stt, ctx: () => null })
    await v.hold()
    push!(new Float32Array(16000), -20) // one second
    expect(await v.release()).toBe('why is this here')
    await v.hold()
    push!(new Float32Array(1600), -20) // a tenth of a second
    expect(await v.release()).toBe('')
    expect(stt.transcribe).toHaveBeenCalledTimes(1)
  })
})

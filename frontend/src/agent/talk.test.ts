/* T263 / T279 C38: the turn's request and response shapes (router.py's SSE), and the speech gate. */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { dock } from '@/mvp/dock'
import { holdOffLine, parseTurnStream, pluxTurn } from './api'
import { talkDeeper, talkTurn } from './TalkScreen'

const sse = (...events: object[]) => events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join('')

afterEach(() => {
  vi.unstubAllGlobals()
  dock.offRecord = false
})

describe('parseTurnStream', () => {
  it('reads the context room and the saved memories off done, and drops malformed ones', () => {
    const r = parseTurnStream(
      sse(
        { type: 'text', delta: 'Noted.' },
        { type: 'done', turn_id: 't', fallback: false, cites: [], sources: [], context: { used: 9000, cap: 50000, sees: ['card', 3, 'plan'], gathered: true }, remembered: [{ id: 7, text: 'Viva on Friday' }, { id: 'x' }] }
      )
    )
    expect(r.room).toEqual({ used: 9000, cap: 50000, sees: ['card', 'plan'], gathered: true })
    expect(r.remembered).toEqual([{ id: 7, text: 'Viva on Friday' }])
    const searched = parseTurnStream(
      sse(
        { type: 'tool', name: 'search_notes', result: { notes: [{ id: 'N1', text: 'Heaps keep the min on top.', pages: [4], sources: [{ kind: 'note', label: 'DSA notes' }] }, { id: 'N2', text: '' }] } },
        { type: 'text', delta: 'Heaps.' },
        { type: 'done', turn_id: 't', fallback: false, cites: [], sources: [], thread_id: 'th-9' }
      )
    )
    expect(searched.threadId).toBe('th-9')
    expect(searched.reads).toEqual([{ id: 'N1', source: 'DSA notes', where: 'p. 4', kind: 'note', excerpt: 'Heaps keep the min on top.', match: 'close' }])
    expect(r.reads).toBeUndefined()
    const bare = parseTurnStream(sse({ type: 'text', delta: 'Hi.' }, { type: 'done', turn_id: 't', fallback: false, cites: [], sources: [], context: null }))
    expect(bare.room).toBeNull()
    expect(bare.remembered).toEqual([])
  })

  it('reads the fallback flag, exactly as the stack sends it with the model off', () => {
    const raw = sse(
      { type: 'status', line: 'Thinking' },
      { type: 'text', delta: 'I’ll have that in a moment. Meanwhile, your plan is right here, and you can ask me again. ' },
      { type: 'done', turn_id: '01951e0bafa2', lane: 'main', cites: [], sources: [], fallback: true }
    )
    const r = parseTurnStream(raw)
    expect(r.fallback).toBe(true)
    expect(r.turnId).toBe('01951e0bafa2')
    expect(r.text).toMatch(/^I’ll have that in a moment/)
  })

  it('keeps the sources (sources.py shape) and takes the cited [id] markers out of the shown text', () => {
    const raw = sse(
      { type: 'text', delta: 'A hash table looks up in O(1) on average [N_hash_01]. ' },
      { type: 'text', delta: 'Collisions cost more [N_hash_02].' },
      {
        type: 'done', turn_id: 't1', lane: 'main', fallback: false, cites: ['N_hash_01', 'N_hash_02'],
        sources: [
          { kind: 'note', label: 'CLRS ch. 11, p. 253', url: null, recorded: true },
          { kind: 'resource', label: 'Hashing lecture', url: 'http://example.invalid/h', recorded: true },
          { kind: 'note' }
        ]
      }
    )
    const r = parseTurnStream(raw)
    expect(r.fallback).toBe(false)
    expect(r.text).toBe('A hash table looks up in O(1) on average. Collisions cost more.')
    expect(r.cites).toEqual(['N_hash_01', 'N_hash_02'])
    expect(r.sources.map((s) => s.label)).toEqual(['CLRS ch. 11, p. 253', 'Hashing lecture'])
  })

  it('leaves a reply with no cites exactly as sent (code, spacing)', () => {
    const code = 'Use `x ? y : z` here.\n    if (a) {  b  }'
    const r = parseTurnStream(sse({ type: 'text', delta: code }, { type: 'done', turn_id: 't', fallback: false, cites: [], sources: [] }))
    expect(r.text).toBe(code)
  })

  it('throws when the stream is cut before done, so a part reply never shows as a whole one', () => {
    expect(() => parseTurnStream(sse({ type: 'status', line: 'Thinking' }, { type: 'text', delta: 'Half a sent' }))).toThrow(/before done/)
  })

  it('throws when the stream has no text', () => {
    expect(() => parseTurnStream(sse({ type: 'done', turn_id: null, fallback: true }))).toThrow()
  })
})

describe('pluxTurn', () => {
  it('binds the turn to the thread and sends off_record: false on the record', async () => {
    const fetchMock = vi.fn(async () => new Response(sse({ type: 'text', delta: 'Hi.' }, { type: 'done', turn_id: 'x', fallback: false, cites: [], sources: [] })))
    vi.stubGlobal('fetch', fetchMock)
    const r = await talkTurn('hello', Promise.resolve('9b6b1ba0557d'))
    expect(r).toEqual({ text: 'Hi.', fallback: false, sources: [], turnId: 'x', ask: 'hello', spoken: false })
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)
    expect(body).toMatchObject({ text: 'hello', session_id: '9b6b1ba0557d', thread_id: '9b6b1ba0557d', off_record: false, lane: 'main' })
  })

  it('off the record, names no thread even when one is open', async () => {
    const fetchMock = vi.fn(async () => new Response(sse({ type: 'text', delta: 'Hi.' }, { type: 'done', turn_id: 'x', fallback: false, cites: [], sources: [] })))
    vi.stubGlobal('fetch', fetchMock)
    dock.offRecord = true
    await talkTurn('hello', Promise.resolve('9b6b1ba0557d'))
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)
    expect(body.off_record).toBe(true)
    expect(body.thread_id).toBeUndefined()
    expect(body.session_id).toBeUndefined()
  })

  it('passes the abort signal to fetch', async () => {
    const fetchMock = vi.fn(async () => new Response(sse({ type: 'text', delta: 'Hi.' }, { type: 'done', turn_id: 'x', fallback: false, cites: [], sources: [] })))
    vi.stubGlobal('fetch', fetchMock)
    const ctl = new AbortController()
    await pluxTurn('hello', { signal: ctl.signal })
    expect((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].signal).toBe(ctl.signal)
  })

  it('throws on a non-2xx, so the screen shows an error', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('nope', { status: 422 })))
    await expect(pluxTurn('hello')).rejects.toThrow('422')
  })
})

describe('holdOffLine', () => {
  it('says voice is off only when the config says so; neutral while loading or on error', () => {
    expect(holdOffLine({ enabled: false, stt: {} })).toMatch(/Voice is off/)
    expect(holdOffLine('loading')).not.toMatch(/off/)
    expect(holdOffLine('error')).not.toMatch(/off/)
    expect(holdOffLine('error')).toMatch(/Couldn’t check voice/)
  })
  it('stays off when this build has no speech to text, and opens when it has', () => {
    expect(holdOffLine({ enabled: true, stt: { engine: 'parakeet', device: 'wasm' } })).toMatch(/can’t hear speech/)
    expect(holdOffLine({ enabled: true, stt: { engine: 'parakeet', device: 'wasm' } }, true)).toBeNull()
    expect(holdOffLine({ enabled: false, stt: {} }, true)).toMatch(/Voice is off/)
  })
})

describe('a spoken Talk turn (PRD v2 §3.4)', () => {
  it('asks for voice with mode ptt, plays the reflex as it arrives, and returns the lines to speak', async () => {
    const fetchMock = vi.fn(async () => new Response(sse(
      { type: 'status', line: 'Thinking' }, { type: 'reflex', ref: 'tpl:reflex.got_it' },
      { type: 'text', delta: 'First. ' }, { type: 'text', delta: 'Second. ' },
      { type: 'say', say: 'First.', ref: 'turn:pT1:1' }, { type: 'say', say: 'Second.', ref: 'turn:pT1:2' },
      { type: 'done', turn_id: 'T1', fallback: false, cites: [], sources: [] })))
    vi.stubGlobal('fetch', fetchMock)
    const reflex = vi.fn()
    const voice = { reflex } as unknown as import('@/voice/talk').TalkVoice
    const r = await talkTurn('why this', Promise.resolve('th1'), undefined, voice)
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)
    expect(body).toMatchObject({ voice: true, mode: 'ptt' })
    expect(reflex).toHaveBeenCalledWith('tpl:reflex.got_it')
    expect(r.turnId).toBe('T1')
    expect(r.says).toEqual([{ say: 'First.', ref: 'turn:pT1:1' }, { say: 'Second.', ref: 'turn:pT1:2' }])
  })

  it('a typed turn asks for no voice and gets no lines', async () => {
    const fetchMock = vi.fn(async () => new Response(sse({ type: 'text', delta: 'Hi.' }, { type: 'done', turn_id: 'x', fallback: false, cites: [], sources: [] })))
    vi.stubGlobal('fetch', fetchMock)
    const r = await talkTurn('hello', Promise.resolve('th1'))
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)
    expect(body.voice).toBeUndefined()
    expect(r.says).toBeUndefined()
  })
})

describe('talkDeeper', () => {
  it('asks the deeper pass for a spoken reply and returns the better answer with its say lines', async () => {
    const fetchMock = vi.fn(async () => new Response(sse(
      { type: 'text', delta: 'Better.' }, { type: 'say', say: 'Better.', ref: 'turn:px1d:1' },
      { type: 'done', turn_id: 'd1', fallback: false, cites: ['n1'], sources: [{ kind: 'note', label: 'Notes p.2' }], improved: true }
    )))
    vi.stubGlobal('fetch', fetchMock)
    const r = await talkDeeper({ text: 'First.', turnId: 'x1', ask: 'why', spoken: true }, Promise.resolve('th1'), new AbortController().signal)
    expect(r?.text).toBe('Better.')
    expect(r?.says).toEqual([{ say: 'Better.', ref: 'turn:px1d:1' }])
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)
    expect(body).toMatchObject({ text: 'why', deeper_of: 'x1', voice: true, mode: 'ptt', thread_id: 'th1' })
  })

  it('nothing better: null, and the first answer stays', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(sse({ type: 'done', turn_id: 'd1', fallback: false, cites: [], sources: [], improved: false }))))
    expect(await talkDeeper({ text: 'First.', turnId: 'x1', ask: 'why' }, Promise.resolve(null), new AbortController().signal)).toBeNull()
  })
})

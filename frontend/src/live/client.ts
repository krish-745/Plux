/**
 * The Board's live channel client. One WebSocket per Board session; when a socket can't open, the same events come as
 * a `text/event-stream` from `POST /api/board/live/turn`; when the backend can't be reached at all, the mock server
 * replays a recorded stock lesson, so the Board always works.
 *
 * - Reconnects a dropped socket with backoff; turns sent while it is down go over the stream fallback.
 * - Keeps per-turn state (reply text, tool trail, latency) and hands every event to listeners in order.
 * - Strips the seq off binary audio frames and hands the PCM to the voice lane's `AudioSink`.
 *
 * The backend is ours (PS §5 allows no other outbound call): the base is same-origin unless the build or a local
 * `?api=` names the backend's own address.
 */
import { MockServer } from './mock'
import { checked } from './schema/commands'
import type { AudioSink, ClientMsg, EventOf, Latency, LiveStudent, ServerEvent, Transport, TurnMode } from './types'

export interface TurnState {
  id: string
  text: string
  tools: { name: string; summary: string }[]
  latency: Latency | null
  done: boolean
  error?: string
}

type Listener = (e: ServerEvent) => void

const LOCAL = /^(https?|wss?):\/\/(127\.0\.0\.1|localhost)(:\d+)?$/

/** The backend's HTTP and socket bases. Same origin by default; `NEXT_PUBLIC_BOARD_API` in a build, or `?api=` on a
 *  local page, points at a backend on another local port. `?mock` forces the mock. */
export function bases(search = typeof location === 'undefined' ? '' : location.search) {
  const q = new URLSearchParams(search)
  const fromQuery = q.get('api') ?? ''
  const api = (LOCAL.test(fromQuery) ? fromQuery : process.env.NEXT_PUBLIC_BOARD_API ?? '').replace(/\/$/, '')
  const origin = typeof location === 'undefined' ? 'http://localhost' : location.origin
  const ws = (process.env.NEXT_PUBLIC_BOARD_WS || api || origin).replace(/^http/, 'ws').replace(/\/$/, '')
  return { api, ws, mock: q.has('mock') }
}

const withTimeout = <T,>(p: Promise<T>, ms: number, fallback: T) => Promise.race([p, new Promise<T>((ok) => setTimeout(() => ok(fallback), ms))])

export class LiveClient {
  transport: Transport | null = null
  speechUp = false
  conversationId: string | null = null
  readonly turns = new Map<string, TurnState>()
  private listeners = new Set<Listener>()
  private sink: AudioSink | null = null
  private ws: WebSocket | null = null
  private mock: MockServer | null = null
  private closed = false
  private retry = 0
  private retryTimer: ReturnType<typeof setTimeout> | undefined
  private pinger: ReturnType<typeof setInterval> | undefined
  private readonly b = bases()

  constructor(private studentId: string | null = null) {}

  on(fn: Listener) {
    this.listeners.add(fn)
    return () => void this.listeners.delete(fn)
  }
  /** The voice lane plugs its player in here. Frames that arrive with no sink are dropped (captions still play). */
  setAudioSink(sink: AudioSink | null) {
    this.sink = sink
  }

  /** Opens the best channel there is: the socket, else the stream fallback, else the mock. */
  async connect(): Promise<Transport> {
    this.closed = false
    if (this.b.mock) return this.useMock()
    if (await this.openSocket()) return (this.transport = 'ws')
    if (await this.reachable()) {
      this.emit({ type: 'speech', up: false })
      return (this.transport = 'sse')
    }
    return this.useMock()
  }

  close() {
    this.closed = true
    clearTimeout(this.retryTimer)
    clearInterval(this.pinger)
    this.ws?.close()
    this.ws = null
    this.mock?.stop()
  }

  /** Changes the student; the socket reopens for them. */
  async setStudent(id: string | null) {
    if (id === this.studentId) return this.transport
    this.studentId = id
    this.ws?.close()
    this.ws = null
    return this.connect()
  }

  /** A turn: the chat reply streams in, and a lesson, if the agent opens one, arrives beat by beat. Resolves at
   *  turn_end (or error). `skill` asks for that lesson; only the mock reads it until the backend takes it. */
  turn(text: string, opts: { voice?: boolean; mode?: TurnMode; skill?: string; aside?: boolean } = {}): Promise<TurnState | null> {
    const msg: ClientMsg = { type: 'turn', text, conversation_id: this.conversationId, voice: !!opts.voice, mode: opts.mode ?? 'type', ...(opts.aside ? { aside: true } : {}) }
    const done = new Promise<TurnState | null>((ok) => {
      let id = ''
      const off = this.on((e) => {
        if (e.type === 'turn_start' && !id) id = e.turn_id ?? ''
        if (id && e.turn_id === id && (e.type === 'turn_end' || e.type === 'error')) {
          off()
          ok(this.turns.get(id) ?? null)
        }
      })
      setTimeout(() => (off(), ok(id ? (this.turns.get(id) ?? null) : null)), 60_000)
    })
    if (this.transport === 'mock') this.mock!.send({ ...msg, skill_id: opts.skill })
    else if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(msg))
    else void this.stream('/api/board/live/turn', { ...msg, student_id: this.studentId })
    return done
  }

  /** An answer, graded on the server. Null when no grade came back in time (the Board then grades it locally). */
  answer(session_id: string, beat: number, response: unknown, ms = 2500): Promise<EventOf<'graded'> | null> {
    const graded = new Promise<EventOf<'graded'> | null>((ok) => {
      const off = this.on((e) => {
        if (e.type === 'graded' && e.session_id === session_id && e.beat === beat) off(), ok(e)
      })
      setTimeout(() => (off(), ok(null)), ms)
    })
    const msg: ClientMsg = { type: 'answer', session_id, beat, response }
    if (this.transport === 'mock' || session_id.startsWith('mock')) (this.mock ??= new MockServer((e) => this.emit(e))).send(msg)
    else if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(msg))
    else void this.stream('/api/board/live/answer', { ...msg, student_id: this.studentId })
    return graded
  }

  /** Barge-in: the student talked over line `seq`; the server stops its audio and stores how far it got. */
  interrupt(seq: number, spoken_upto_ms: number) {
    const msg: ClientMsg = { type: 'interrupt', seq, spoken_upto_ms }
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(msg))
    else if (this.transport === 'sse') void fetch(`${this.b.api}/api/board/live/interrupt`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ...msg, student_id: this.studentId }) }).catch(() => {})
  }

  /** GET /api/board/students: the synthetic students the Board can follow. Empty when the backend is down. */
  async students(): Promise<LiveStudent[]> {
    try {
      const r = await withTimeout(fetch(`${this.b.api}/api/board/students`), 2000, null)
      return r?.ok ? ((await r.json()) as LiveStudent[]) : []
    } catch {
      return []
    }
  }

  /* ── internals ── */

  private emit(raw: ServerEvent) {
    /* P1: every board command is parsed with its Zod schema before it reaches the Board; a bad one is dropped and
       logged (schema/commands.ts), never rendered. */
    const e = checked(raw)
    if (!e) return
    this.track(e)
    for (const fn of [...this.listeners]) {
      try {
        fn(e)
      } catch (err) {
        console.error('live listener', err)
      }
    }
  }

  private track(e: ServerEvent) {
    if (e.type === 'speech') this.speechUp = e.up
    if (e.type === 'turn_start') this.conversationId = e.conversation_id
    const id = e.turn_id
    if (!id) return
    const t = this.turns.get(id) ?? { id, text: '', tools: [], latency: null, done: false }
    if (e.type === 'text_delta') t.text += e.text
    else if (e.type === 'tool') t.tools.push({ name: e.name, summary: e.result_summary ?? '' })
    else if (e.type === 'turn_end') (t.latency = e.latency), (t.done = true)
    else if (e.type === 'error') (t.error = e.message), (t.done = true)
    this.turns.set(id, t)
    if (this.turns.size > 40) this.turns.delete(this.turns.keys().next().value!)
  }

  private useMock(): Transport {
    this.mock?.stop()
    this.mock = new MockServer((e) => this.emit(e))
    this.mock.hello()
    return (this.transport = 'mock')
  }

  private openSocket(): Promise<boolean> {
    if (typeof WebSocket === 'undefined') return Promise.resolve(false)
    return new Promise((ok) => {
      let ws: WebSocket
      try {
        ws = new WebSocket(`${this.b.ws}/api/board/live${this.studentId ? `?student_id=${encodeURIComponent(this.studentId)}` : ''}`)
      } catch {
        return ok(false)
      }
      ws.binaryType = 'arraybuffer'
      let opened = false
      const timer = setTimeout(() => (opened ? null : (ws.close(), ok(false))), 1500)
      ws.onopen = () => {
        opened = true
        clearTimeout(timer)
        this.ws = ws
        this.retry = 0
        clearInterval(this.pinger)
        this.pinger = setInterval(() => ws.readyState === WebSocket.OPEN && ws.send(JSON.stringify({ type: 'ping' } satisfies ClientMsg)), 20_000)
        ok(true)
      }
      ws.onmessage = (m) => this.onMessage(m.data)
      ws.onerror = () => !opened && (clearTimeout(timer), ok(false))
      ws.onclose = () => {
        if (!opened) return ok(false)
        if (this.ws === ws) this.ws = null
        if (!this.closed) this.reconnect()
      }
    })
  }

  private reconnect() {
    clearTimeout(this.retryTimer)
    const wait = Math.min(8000, 500 * 2 ** this.retry++)
    this.retryTimer = setTimeout(async () => {
      if (this.closed || this.ws) return
      if (await this.openSocket()) this.transport = 'ws'
      else {
        this.transport = (await this.reachable()) ? 'sse' : 'mock'
        if (this.transport === 'mock' && !this.mock) this.mock = new MockServer((e) => this.emit(e))
        this.reconnect()
      }
    }, wait)
  }

  private onMessage(data: unknown) {
    if (data instanceof ArrayBuffer) {
      if (data.byteLength < 4) return
      const seq = new DataView(data).getUint32(0, true)
      this.sink?.onAudio(seq, new Int16Array(data.slice(4, 4 + ((data.byteLength - 4) & ~1))))
      return
    }
    try {
      const e = JSON.parse(String(data)) as ServerEvent
      if (e.type === 'audio_start') this.sink?.onAudioStart?.(e.seq, e.rate, e.format)
      else if (e.type === 'audio_end') this.sink?.onAudioEnd(e.seq, e.duration_ms)
      this.emit(e)
    } catch {
      /* A malformed message is dropped; the socket stays up. */
    }
  }

  private async reachable() {
    try {
      const r = await withTimeout(fetch(`${this.b.api}/api/board/students`, { method: 'GET' }), 1500, null)
      return !!r?.ok
    } catch {
      return false
    }
  }

  /** The stream fallback: POST, then read `data:` events (or one JSON event) as they come. */
  private async stream(path: string, body: unknown) {
    try {
      const r = await fetch(`${this.b.api}${path}`, { method: 'POST', headers: { 'content-type': 'application/json', accept: 'text/event-stream' }, body: JSON.stringify(body) })
      if (!r.ok || !r.body) throw new Error(`HTTP ${r.status}`)
      if (!(r.headers.get('content-type') ?? '').includes('event-stream')) {
        const one = (await r.json()) as ServerEvent | ServerEvent[] | { events: ServerEvent[] }
        const list = Array.isArray(one) ? one : 'events' in one ? one.events : [one]
        for (const e of list) this.onMessage(JSON.stringify(e))
        return
      }
      const reader = r.body.pipeThrough(new TextDecoderStream()).getReader()
      let buf = ''
      for (;;) {
        const { value, done } = await reader.read()
        if (done) break
        buf += value
        let cut: number
        while ((cut = buf.search(/\r?\n\r?\n/)) >= 0) {
          const block = buf.slice(0, cut)
          buf = buf.slice(cut).replace(/^\r?\n\r?\n/, '')
          const data = block.split(/\r?\n/).filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trimStart()).join('\n')
          if (data) this.onMessage(data)
        }
      }
    } catch (err) {
      /* The backend went away mid-turn: say so once, and the next turn goes to the mock. */
      this.emit({ type: 'error', code: 'unreachable', message: (err as Error).message || 'The Board server can’t be reached' })
      if (!(await this.reachable())) this.useMock()
    }
  }
}

/** Which backend student the Board follows for this persona. The frontend's personas are 'sde' and 'pm'; the backend
 *  names its synthetic students by persona (the software switcher leads the demo, then quant and founder). */
const PERSONA_WORDS: Record<string, RegExp> = { sde: /\b(sde|software|switcher|swe|engineer)/i, pm: /\b(pm|founder|product)/i }
export function studentFor(personaId: string, list: LiveStudent[]) {
  const words = PERSONA_WORDS[personaId]
  return list.find((s) => s.persona === personaId) ?? (words ? list.find((s) => words.test(s.persona) || words.test(s.label)) : undefined) ?? list[0] ?? null
}

/** GET /api/board/scenes: the lessons the backend writes live, as {skill_id, title}. Empty when it is down. */
export async function liveScenes(): Promise<{ skill_id: string; title: string }[]> {
  try {
    const r = await withTimeout(fetch(`${bases().api}/api/board/scenes`), 2000, null)
    return r?.ok ? ((await r.json()) as { skill_id: string; title: string }[]) : []
  } catch {
    return []
  }
}

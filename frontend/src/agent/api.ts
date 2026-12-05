import { api, get, post, sid } from '@/api/client'

/** One page cite, as the backend's `sources.py` builds it (kind, label, url and a few more fields). */
export interface Source {
  kind: string
  label: string
  url?: string | null
  recorded?: boolean
}

export interface PluxReply {
  text: string
  /** The backend's id for this turn (the SSE `done` event's turn_id). Not a thread id. */
  turnId?: string
  /** The model didn't answer: the text is the backend's stand-in line, not a reply. */
  fallback: boolean
  lane?: string
  /** Passage ids the reply cites as [id] (T228), and their page cites. */
  cites: string[]
  sources: Source[]
  /** The names of the tools the turn ran (`tool` events), in order. */
  tools?: string[]
  /** What the turn wants drawn (`show` events). */
  shows?: Show[]
  /** How full Plux's context was this turn and what it had (`done.context`); null when the turn built none. */
  room?: Room | null
  /** The memories this turn saved (`done.remembered`). */
  remembered?: Remembered[]
}

/** `done.context` (router.room): tokens the call used against its cap, and what it had by name (agent_context.sees). */
export interface Room {
  used: number
  cap: number
  sees: string[]
  gathered: boolean
}

/** A memory this turn saved: its id (DELETE /api/students/{sid}/memory/{id} forgets it) and its words. */
export interface Remembered {
  id: number
  text: string
}

const asRoom = (v: unknown): Room | null => {
  const r = v as Partial<Room> | null
  if (!r || typeof r !== 'object' || typeof r.used !== 'number' || typeof r.cap !== 'number' || r.cap <= 0) return null
  return { used: r.used, cap: r.cap, sees: Array.isArray(r.sees) ? r.sees.filter((s): s is string => typeof s === 'string') : [], gathered: Boolean(r.gathered) }
}
const asRemembered = (v: unknown): Remembered[] =>
  Array.isArray(v) ? v.filter((m): m is Remembered => !!m && typeof m === 'object' && typeof (m as Remembered).id === 'number' && typeof (m as Remembered).text === 'string' && !!(m as Remembered).text) : []

/** Forget one memory (main.py DELETE /api/students/{sid}/memory/{id}). */
export const forgetMemory = (id: number) => api<{ ok: boolean }>(`/api/students/${encodeURIComponent(sid())}/memory/${id}`, { method: 'DELETE' })

type TurnEvent = { type?: string; delta?: string; fallback?: boolean; turn_id?: string | null; lane?: string; cites?: unknown; sources?: unknown; name?: string; kind?: string; data?: unknown; context?: unknown; remembered?: unknown }

/** A `show` event (tools.py): something the reply wants drawn next to its words (lesson, cards, map, choice, …). */
export interface Show {
  kind: string
  data: Record<string, unknown>
}
const asShow = (e: TurnEvent): Show | null => (typeof e.kind === 'string' && e.kind ? { kind: e.kind, data: e.data && typeof e.data === 'object' ? (e.data as Record<string, unknown>) : {} } : null)

/** One `data:` line to its event, or null for anything else (a comment, a cut line). */
export function parseEventLine(line: string): TurnEvent | null {
  if (!line.startsWith('data:')) return null
  try {
    return JSON.parse(line.slice(5).trim()) as TurnEvent
  } catch {
    return null
  }
}

const isSource = (s: unknown): s is Source => !!s && typeof s === 'object' && typeof (s as Source).label === 'string' && !!(s as Source).label

/** Reads the `data:` lines of POST /api/plux/turn (router.py): text deltas, then one `done`. Cited ids come out of
 *  the shown text, because the sources show as chips under it. Throws when no text came back, or when the stream
 *  was cut before `done` (a part reply must never show as a whole one). */
export function parseTurnStream(raw: string): PluxReply {
  let text = ''
  let done: TurnEvent | null = null
  const tools: string[] = []
  const shows: Show[] = []
  for (const line of raw.split(/\r?\n/)) {
    // A malformed record is ignored; the rest of the stream still counts.
    const event = parseEventLine(line)
    if (!event) continue
    if (event.type === 'text') text += event.delta ?? ''
    if (event.type === 'tool' && event.name) tools.push(event.name)
    if (event.type === 'show') {
      const sh = asShow(event)
      if (sh) shows.push(sh)
    }
    if (event.type === 'done') done = event
  }
  if (!done) throw new Error('Plux stream ended before done')
  const cites = Array.isArray(done?.cites) ? done.cites.filter((c): c is string => typeof c === 'string') : []
  const sources = Array.isArray(done?.sources) ? done.sources.filter(isSource) : []
  for (const c of cites) text = text.split(` [${c}]`).join('').split(`[${c}]`).join('')
  text = text.trim()
  if (!text) throw new Error('Plux returned no text')
  return { text, turnId: done?.turn_id ?? undefined, fallback: Boolean(done?.fallback), lane: done?.lane, cites, sources, tools, shows, room: asRoom(done?.context), remembered: asRemembered(done?.remembered) }
}

export interface TurnOpts {
  /** The thread the Talk screen opened (POST /threads). */
  threadId?: string
  /** The dock's off-the-record switch (KNW-35), read at send time. */
  offRecord?: boolean
  /** End or leaving the screen aborts the turn. */
  signal?: AbortSignal
  /** The page the student is on (TurnBody.page): `{ screen, subject }`. Talk sends `{ screen: 'talk' }`. */
  page?: Record<string, unknown>
  /** Called with the words so far each time a text event arrives (the sidebar streams them). */
  onText?: (soFar: string) => void
}

/** The backend can't be reached: no connection, or a gateway that says so (502/503/504). The sidebar falls back to
 *  its offline sample only for this; any other failure is an error line. */
export class Unreachable extends Error {}
export const isUnreachable = (e: unknown) => e instanceof Unreachable

/** One typed or spoken turn. Throws on a non-2xx so the screen shows the error instead of a sample line. */
export async function pluxTurn(text: string, opts: TurnOpts = {}): Promise<PluxReply> {
  let response: Response
  try {
    response = await fetch('/api/plux/turn', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      signal: opts.signal,
      body: JSON.stringify({
        student_id: sid(),
        text,
        // GAP: TurnBody has no thread_id and agent.py ignores session_id, so the backend doesn't bind the turn to this
        // thread or store it there (GET /api/threads/{tid} stays at 0 turns). Both go out so the patch in the TALK
        // report needs no frontend change.
        session_id: opts.threadId,
        thread_id: opts.threadId,
        off_record: Boolean(opts.offRecord),
        page: opts.page ?? { screen: 'talk' },
        lane: 'main'
      })
    })
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') throw e
    throw new Unreachable(e instanceof Error ? e.message : 'unreachable')
  }
  if ([502, 503, 504].includes(response.status)) throw new Unreachable(`Plux turn failed: ${response.status}`)
  if (!response.ok) throw new Error(`Plux turn failed: ${response.status}`)
  if (!response.body || !opts.onText) return parseTurnStream(await response.text())
  // Read the stream as it comes, handing the words so far to the caller; the whole body is parsed once at the end.
  const reader = response.body.getReader()
  const dec = new TextDecoder()
  let raw = ''
  let soFar = ''
  let tail = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    const chunk = dec.decode(value, { stream: true })
    raw += chunk
    tail += chunk
    const lines = tail.split(/\r?\n/)
    tail = lines.pop() ?? ''
    for (const l of lines) {
      const ev = parseEventLine(l)
      if (ev?.type === 'text') {
        soFar += ev.delta ?? ''
        opts.onText(soFar)
      }
    }
  }
  return parseTurnStream(raw + tail)
}

/** Open-or-resume (threads.open_or_resume): returns the student's open dock thread, opening one if none is open. */
export const openTalkThread = () => post<{ id: string; status?: string }>(`/api/students/${encodeURIComponent(sid())}/threads`, { kind: 'dock' })

/** GET /api/speech/config (speech/config.py), the parts Talk reads. */
export interface SpeechConfig {
  enabled: boolean
  stt?: { engine?: string; device?: string } | Record<string, never>
  tts?: { engine?: string; available?: boolean }
}
export const speechConfig = () => get<SpeechConfig>('/api/speech/config')

/** TurnBody.text's max_length (router.py): longer text is a 422. */
export const TURN_MAX = 4000

/** Why hold-to-talk is off in a live call, or null when it can be used. While the config loads, or when it can't be
 *  read, the line stays neutral: it doesn't claim voice is off. */
export function holdOffLine(cfg: SpeechConfig | 'loading' | 'error'): string | null {
  if (cfg === 'loading') return 'Checking voice. You can type meanwhile.'
  if (cfg === 'error') return 'Couldn’t check voice just now. Type instead.'
  if (!cfg.enabled) return 'Voice is off on this server. Type instead.'
  // GAP: speech-to-text runs in the browser (config.stt.device "wasm"), and this build has no STT runtime to load it,
  // and the server has no audio route to send speech to. Until one lands, a live call can't hear the student.
  return 'Plux can’t hear speech yet. Type instead.'
}

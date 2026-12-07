import { api, get, post, sid } from '@/api/client'
import type { Chunk } from '@/base/chat/parts/types'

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
  /** The student's thread the turn joined (`done.thread_id`; chat_store), so the next turn and New chat name it. */
  threadId?: string
  /** The plan changes this turn proposed, as stored cards (empty when the stream carried none). */
  proposals?: ProposalCard[]
  /** propose_change ran without an error: a proposal waits for the student's yes. */
  proposed?: boolean
  /** What `search_notes` read, as the chat's retrieval rows; undefined when the turn didn't search. */
  reads?: Chunk[]
  /** The reply cites no note, so a deeper search may find a better one (`done.deeper`). */
  deeper?: boolean
  /** A deeper pass's reply cites a note and replaces the first one (`done.improved`). */
  improved?: boolean
  /** A voiced turn (TurnOpts.voice): one stored line per spoken sentence, played by ref (router.py `say`). */
  says?: { say: string; ref: string }[]
}

/** search_notes' result (tools.py: `{notes: [{id, text, pages, sources}]}`) as retrieval rows, best first. */
export function readsOf(result: unknown): Chunk[] {
  const notes = (result as { notes?: unknown } | null)?.notes
  if (!Array.isArray(notes)) return []
  return notes.flatMap((n, i) => {
    const r = n as { id?: unknown; text?: unknown; pages?: unknown; sources?: unknown }
    if (r == null || typeof r.text !== 'string' || !r.text.trim()) return []
    const src = Array.isArray(r.sources) ? (r.sources[0] as Source | undefined) : undefined
    const pages = Array.isArray(r.pages) ? r.pages.filter((p): p is number => typeof p === 'number') : []
    const text = r.text.trim()
    return [{
      id: String(r.id ?? i),
      source: src?.label || 'Your notes',
      where: pages.length ? `p. ${pages.join(', ')}` : '',
      kind: 'note' as const,
      excerpt: text.length > 240 ? `${text.slice(0, 240).trimEnd()}…` : text,
      // search_notes hands them back best first; the words say how close, by place in that order
      match: i < 2 ? ('close' as const) : i < 4 ? ('related' as const) : ('loose' as const)
    }]
  })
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

/** A chat in the student's list (threads.list_threads). */
export interface ApiThread {
  id: string
  title?: string | null
  status: string
  last_turn_at?: string | null
  turns?: number
}
/** One stored turn (threads.TURN_COLS): the student's words, or Plux's with its cites in `reply` (chat_store). */
export interface ApiTurn {
  id: number
  role: string
  text: string
  kind?: string
  reply?: unknown
  created_at?: string
}
const me = () => `/api/students/${encodeURIComponent(sid())}`
/** The student's Plux chats, newest first (GET /api/students/{sid}/threads?kind=dock). */
export const listChats = () => get<ApiThread[]>(`${me()}/threads?kind=dock&limit=30`)
/** One chat's turns, oldest first (GET /api/threads/{tid}). */
export const chatTurns = (tid: string) => get<{ id: string; turns: ApiTurn[] }>(`/api/threads/${encodeURIComponent(tid)}?asides=false&limit=80`)
/** New chat: close the open thread so the next turn opens a fresh one (POST /api/threads/{tid}/close). */
export const closeChat = (tid: string) => post<{ closed: boolean }>(`/api/threads/${encodeURIComponent(tid)}/close`, { reason: 'new_chat' })
/** What Plux keeps (GET /api/students/{sid}/memory; memory_store.list_for_you). */
export interface ApiMemoryRow {
  id: number
  name: string
  description: string
  created_at?: string
}
export const listMemories = () => get<{ paused?: boolean; active: ApiMemoryRow[] }>(`${me()}/memory`)

/** Forget one memory (main.py DELETE /api/students/{sid}/memory/{id}). */
export const forgetMemory = (id: number) => api<{ ok: boolean }>(`/api/students/${encodeURIComponent(sid())}/memory/${id}`, { method: 'DELETE' })

/** A busy day's preview (calendar_busy.preview): the day kept free, the study it frees and the days that take it. */
export interface BusyPreview {
  on: string
  minutes_free: number
  label: string
  freed: number
  moved_to: { on: string; minutes: number }[]
  words?: string
}
/** One open proposal as proposals.card returns it (GET /api/students/{sid}/proposals, or a turn's `proposal`). */
export interface ProposalCard {
  id: number
  kind: string
  payload?: Record<string, unknown>
  reason?: string
  status?: string
  only_you?: boolean
  /** professor.change_reply's mark for a change that applied at once (apply-with-undo): no question left */
  applied?: boolean
  preview?: { added?: string[]; removed?: string[]; moved?: string[]; week_changes?: number }
  busy?: BusyPreview
}
const isProposal = (v: unknown): v is ProposalCard => !!v && typeof v === 'object' && typeof (v as ProposalCard).id === 'number' && typeof (v as ProposalCard).kind === 'string'
/** A proposal wherever a turn carries one: the card itself, or `{ card }` / `{ proposal }` around it. */
export const proposalIn = (v: unknown): ProposalCard | null => {
  if (isProposal(v)) return v
  if (!v || typeof v !== 'object') return null
  const o = v as { card?: unknown; proposal?: unknown }
  return isProposal(o.card) ? o.card : isProposal(o.proposal) ? o.proposal : proposalIn(o.proposal)
}
/** The student's open proposals, oldest first (main.py GET /api/students/{sid}/proposals). */
export const openProposals = () => get<ProposalCard[]>(`${me()}/proposals`)
/** Yes to a proposal (POST …/proposals/{id}/approve): the same route the plan's own card uses. */
export const approveProposal = (id: number) => post<{ status: string; id?: number }>(`${me()}/proposals/${id}/approve`, {})
/** Not now (POST …/proposals/{id}/decline). */
export const declineProposal = (id: number) => post<{ status: string }>(`${me()}/proposals/${id}/decline`, { reason: 'something_else' })

/** What a finished live turn carries beyond the dock's Turn type: the lane that answered and the passage ids it cited.
 *  Set only on a turn that finished here (agent.ts runLive); a restored history turn has neither. */
export type LiveMeta = { lane?: string; cites?: string[] }

type TurnEvent = { type?: string; delta?: string; fallback?: boolean; turn_id?: string | null; lane?: string; cites?: unknown; sources?: unknown; name?: string; kind?: string; data?: unknown; context?: unknown; remembered?: unknown; thread_id?: string | null; result?: unknown; proposal?: unknown; deeper?: boolean; improved?: boolean; say?: string; ref?: string }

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
export function parseTurnStream(raw: string, allowEmpty = false): PluxReply {
  let text = ''
  let done: TurnEvent | null = null
  const tools: string[] = []
  const shows: Show[] = []
  let reads: Chunk[] | undefined
  const proposals: ProposalCard[] = []
  let proposed = false
  const keep = (p: ProposalCard | null) => { if (p && !proposals.some((x) => x.id === p.id)) proposals.push(p) }
  const says: { say: string; ref: string }[] = []
  for (const line of raw.split(/\r?\n/)) {
    // A malformed record is ignored; the rest of the stream still counts.
    const event = parseEventLine(line)
    if (!event) continue
    if (event.type === 'text') text += event.delta ?? ''
    if (event.type === 'tool' && event.name) tools.push(event.name)
    if (event.type === 'tool' && event.name === 'search_notes') reads = [...(reads ?? []), ...readsOf(event.result)]
    // propose_change only stages a change; the card the student answers is the stored proposal, carried by the turn
    // (the tool result, a `proposal` show or done.proposal) or else read back from GET …/proposals once it ends.
    if (event.type === 'tool' && event.name === 'propose_change') {
      const res = event.result as { error?: unknown } | null | undefined
      if (!res || typeof res !== 'object' || !res.error) proposed = true
      keep(proposalIn(event.result))
    }
    if (event.type === 'show') {
      const sh = asShow(event)
      if (sh?.kind === 'proposal') keep(proposalIn(sh.data))
      else if (sh) shows.push(sh)
    }
    if (event.type === 'say' && typeof event.ref === 'string' && typeof event.say === 'string') says.push({ say: event.say, ref: event.ref })
    if (event.type === 'done') (done = event), keep(proposalIn(event.proposal))
  }
  if (!done) throw new Error('Plux stream ended before done')
  const cites = Array.isArray(done?.cites) ? done.cites.filter((c): c is string => typeof c === 'string') : []
  const sources = Array.isArray(done?.sources) ? done.sources.filter(isSource) : []
  for (const c of cites) text = text.split(` [${c}]`).join('').split(`[${c}]`).join('')
  text = text.trim()
  if (!text && !allowEmpty) throw new Error('Plux returned no text')
  return { text, turnId: done?.turn_id ?? undefined, fallback: Boolean(done?.fallback), lane: done?.lane, cites, sources, tools, shows, room: asRoom(done?.context), remembered: asRemembered(done?.remembered), threadId: typeof done?.thread_id === 'string' && done.thread_id ? done.thread_id : undefined, reads, proposals, proposed: proposed || proposals.length > 0, deeper: done?.deeper === true, improved: done?.improved === true, ...(says.length ? { says } : {}) }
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
  /** The deeper pass for this turn id: the backend searches first and answers again; no text unless it improved. */
  deeperOf?: string
  /** PRD v2 §3.4: speak the reply (`say` events) and, for a spoken turn, a reflex line first. */
  voice?: boolean
  /** How the words arrived: typed, held to talk, or a hands-free call. */
  mode?: 'type' | 'ptt' | 'call'
  /** The reflex line's ref, as soon as it arrives (before the reply), so it can play while Plux thinks (R-101). */
  onReflex?: (ref: string) => void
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
        // thread_id binds the turn to the dock thread the screen opened: the backend stores the turn there and reads the
        // recent turns back (6 Dec). Off the record names no thread and stores nothing.
        session_id: opts.threadId,
        thread_id: opts.threadId,
        off_record: Boolean(opts.offRecord),
        page: opts.page ?? { screen: 'talk' },
        lane: 'main',
        ...(opts.deeperOf ? { deeper_of: opts.deeperOf } : {}),
        ...(opts.voice ? { voice: true, mode: opts.mode ?? 'type' } : {})
      })
    })
  } catch (e) {
    if (e instanceof DOMException && e.name === 'AbortError') throw e
    throw new Unreachable(e instanceof Error ? e.message : 'unreachable')
  }
  if ([502, 503, 504].includes(response.status)) throw new Unreachable(`Plux turn failed: ${response.status}`)
  if (!response.ok) throw new Error(`Plux turn failed: ${response.status}`)
  if (!response.body || !(opts.onText || opts.onReflex)) return parseTurnStream(await response.text(), !!opts.deeperOf)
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
        opts.onText?.(soFar)
      }
      if (ev?.type === 'reflex' && typeof ev.ref === 'string') opts.onReflex?.(ev.ref)
    }
  }
  return parseTurnStream(raw + tail, !!opts.deeperOf)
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
export function holdOffLine(cfg: SpeechConfig | 'loading' | 'error', canHear = false): string | null {
  if (cfg === 'loading') return 'Checking voice. You can type meanwhile.'
  if (cfg === 'error') return 'Couldn’t check voice just now. Type instead.'
  if (!cfg.enabled) return 'Voice is off on this server. Type instead.'
  // Speech to text runs on this device (Parakeet, voice/stt.ts): only a build with SPEECH=parakeet carries it.
  return canHear ? null : 'This build can’t hear speech. Type instead.'
}

/** Barge-in (R-102): the stored reply becomes the lines the student heard. Never throws. */
export const markHeard = (turnId: string, upto: number) =>
  post<{ stored: boolean }>('/api/plux/heard', { student_id: sid(), turn_id: turnId, upto }).catch(() => null)

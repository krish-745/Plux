import { get, post, sid } from '@/api/client'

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
}

type TurnEvent = { type?: string; delta?: string; fallback?: boolean; turn_id?: string | null; lane?: string; cites?: unknown; sources?: unknown }

const isSource = (s: unknown): s is Source => !!s && typeof s === 'object' && typeof (s as Source).label === 'string' && !!(s as Source).label

/** Reads the `data:` lines of POST /api/plux/turn (router.py): text deltas, then one `done`. Cited ids come out of
 *  the shown text, because the sources show as chips under it. Throws when no text came back, or when the stream
 *  was cut before `done` (a part reply must never show as a whole one). */
export function parseTurnStream(raw: string): PluxReply {
  let text = ''
  let done: TurnEvent | null = null
  for (const line of raw.split(/\r?\n/)) {
    if (!line.startsWith('data:')) continue
    try {
      const event = JSON.parse(line.slice(5).trim()) as TurnEvent
      if (event.type === 'text') text += event.delta ?? ''
      if (event.type === 'done') done = event
    } catch {
      // Ignore a malformed record; the rest of the stream still counts.
    }
  }
  if (!done) throw new Error('Plux stream ended before done')
  const cites = Array.isArray(done?.cites) ? done.cites.filter((c): c is string => typeof c === 'string') : []
  const sources = Array.isArray(done?.sources) ? done.sources.filter(isSource) : []
  for (const c of cites) text = text.split(` [${c}]`).join('').split(`[${c}]`).join('')
  text = text.trim()
  if (!text) throw new Error('Plux returned no text')
  return { text, turnId: done?.turn_id ?? undefined, fallback: Boolean(done?.fallback), lane: done?.lane, cites, sources }
}

export interface TurnOpts {
  /** The thread the Talk screen opened (POST /threads). */
  threadId?: string
  /** The dock's off-the-record switch (KNW-35), read at send time. */
  offRecord?: boolean
  /** End or leaving the screen aborts the turn. */
  signal?: AbortSignal
}

/** One typed or spoken turn. Throws on a non-2xx so the screen shows the error instead of a sample line. */
export async function pluxTurn(text: string, opts: TurnOpts = {}): Promise<PluxReply> {
  const response = await fetch('/api/plux/turn', {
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
      page: { screen: 'talk' },
      lane: 'main'
    })
  })
  if (!response.ok) throw new Error(`Plux turn failed: ${response.status}`)
  return parseTurnStream(await response.text())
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

/**
 * The agent's conversation (sidebar, multi-turn). A prompt sent from the dock becomes a turn here; the sidebar shows
 * the conversation on the left while the product surface stays live on the right, and Plux acts on that surface:
 * it opens the place the answer lives in and points at the thing it changed. Every act has Undo.
 *
 * `turn()` in `src/mvp/dock.ts` stays the single source of what a prompt does (it files the note, drafts the change,
 * counts the ask). This store only remembers the turns, works out where on the surface each one lands (`actOf`), and
 * takes it back. Pure apart from `location.hash`, so it has tests (`agent.test.ts`).
 */
import { proxy, ref } from 'valtio/vanilla'
import { aboutSubject, dock, guard, turn, type Subject, type Turn } from '@/mvp/dock'
import { chatTurns, closeChat, isUnreachable, pluxTurn, type ApiTurn, type Source } from './api'
import { emitPlanChanged } from '@/base/planChanged'
import { find, undo as undoChange } from '@/mvp/log'
import { notebook, uncapture } from '@/mvp/notebook'
import { placeOf } from '@/base/places'

/** What Plux did on the surface for one turn: where it went, what it points at, and the words on the tool card. */
export interface Act {
  kind: 'open' | 'file' | 'draft'
  /** The place it opened. */
  href: string
  /** Text the surface shows for the thing it acted on; the spotlight finds the smallest element holding it. */
  needle?: string
  /** The tool card: while it works, and once it's done. */
  doing: string
  done: string
  /** Where the student was before, so Undo can take them back. */
  from: string
}

export interface AgentTurn {
  id: string
  q: string
  t: Turn
  about: Subject | null
  act: Act | null
  /** Taken back with Undo. */
  undone: boolean
  /** Streamed once; reopening the sidebar shows it whole. */
  seen: boolean
  /** Said off the record (KNW-35): dropped when the student goes back on the record. */
  off?: boolean
  /** When it was sent (performance.now()), so the wait can say how long it has been. */
  started: number
  /** Stopped by the student before Plux moved the surface: what had arrived stays. */
  stopped?: boolean
  /** The backend couldn't be reached, so the words are the offline sample (labelled on screen), not the Professor's. */
  offline?: boolean
}

export const agent = proxy({
  /** The sidebar is open and the surface has made room for it. */
  open: false,
  turns: [] as AgentTurn[],
  /** Plux is working on the newest turn: the sidebar and the target glow. Presentation only. */
  working: false,
  /** The element Plux is acting on, found on the surface after it moved there. */
  target: null as Element | null,
  /** Where the prompt was typed (the dock's box), so it can fly from there into the conversation. */
  from: null as DOMRect | null,
  /** Talk (Just talk) is open full screen: a mode of the dock, not a place (NAV-02). */
  talk: false,
  /** The student's chat thread the backend keeps these turns on (done.thread_id); null until the first live turn. */
  threadId: null as string | null
})

/** Sets the element Plux points at. DOM nodes stay out of the proxy. */
export function point(el: Element | null) {
  agent.target = el ? ref(el) : null
}
/** Remembers where the prompt was typed, for the flight into the sidebar. */
export function launchedFrom(r: DOMRect | null) {
  agent.from = r ? ref(r) : null
}

let ids = 0
const here = () => (typeof location === 'undefined' ? '' : location.hash.slice(1))
const place = (h: string) => h.split('/')[0] ?? ''

const PLACE_WORD: Record<string, string> = { today: 'Today', map: 'your plan', board: 'the Board', arena: 'Arena', notebook: 'your notebook', you: 'You' }

/** Where a turn lands on the surface. A capture opens the notebook on the new note, a drafted change opens Today on
 *  its card, a lesson opens the Board. Words, cards, a blocked request and a capped day stay in the sidebar. */
export function actOf(t: Turn, from = here()): Act | null {
  if (t.kind === 'captured') {
    const b = notebook.blocks.find((x) => x.id === t.block)
    return { kind: 'file', href: 'notebook', needle: b?.text.slice(0, 40), doing: 'Filing it in your notebook', done: `Filed under ${t.where}`, from }
  }
  if (t.kind !== 'reply') return null
  const r = t.r
  if (r.kind === 'change') return { kind: 'draft', href: 'today', needle: r.change.title, doing: 'Drafting a plan change', done: 'Drafted a change on Today. It waits for your yes.', from }
  if (r.kind === 'lesson') return { kind: 'open', href: `board/${r.card}`, doing: 'Finding a board lesson', done: `Opened ${r.title} on the Board`, from }
  if (r.kind === 'step') {
    const to = r.href.replace(/^#/, '')
    return { kind: 'open', href: to, doing: 'Checking your plan', done: `Opened ${PLACE_WORD[place(to)] ?? 'it'}`, from }
  }
  return null
}

/** The place the current route opens (base/places), or null off a place or when the URL can't be read. */
const routePlace = () => {
  try {
    return typeof location === 'undefined' || !location.href ? null : placeOf(new URL(location.href))
  } catch {
    return null
  }
}

/** The place the student is on, as TurnBody.page.screen names it. */
export function screenOf(h?: string): string {
  // A place on its riff route (/riffs/plan/v3) has no hash: the path names it. /mvp still names it by its hash.
  const p = h !== undefined ? place(h) : (routePlace() ?? place(here()))
  return p === 'map' ? 'plan' : p || 'today'
}

const aborts = new Map<string, AbortController>()

/** Sends a prompt. The fixed guard replies (distress, harassment) stay by code. Everything else is a real turn,
 *  POST /api/plux/turn with the place and the selected subject; its words stream into the sidebar. Only when the
 *  backend can't be reached does the offline sample answer (labelled), and a backend error is an error line.
 *  `offline` is what to show in that case instead of the dock's sample reply (You's rows pass their own). */
export function ask(raw: string, subject: Subject | null = dock.subject, offline?: Turn): AgentTurn | null {
  const q = raw.trim()
  if (!q) return null
  const about = subject && aboutSubject(q, subject) ? { ...subject } : null
  const g = guard(q)
  const live: Turn = { kind: 'live', text: '', state: 'wait', sources: [], tools: [], shows: [], fallback: false }
  const t = g ?? live
  const at: AgentTurn = { id: `at-${++ids}`, q, t: g ? ref(g) : live, about, act: null, undone: false, seen: false, off: dock.offRecord, started: now() }
  for (const id of [...deepAborts.keys()]) stopDeepen(id) // a new question: the last answer stays as it is
  agent.turns.push(at)
  agent.open = true
  agent.working = true
  if (t === live) void runLive(at.id, q, subject, offline)
  return agent.turns[agent.turns.length - 1]!
}

async function runLive(id: string, q: string, subject: Subject | null, offline?: Turn) {
  const ctl = new AbortController()
  aborts.set(id, ctl)
  const mine = () => agent.turns.find((x) => x.id === id)
  const finish = () => {
    const at = mine()
    if (at) at.seen = true
    if (agent.turns.at(-1)?.id === id) agent.working = false
    aborts.delete(id)
  }
  try {
    const r = await pluxTurn(q, {
      signal: ctl.signal,
      threadId: dock.offRecord ? undefined : (agent.threadId ?? undefined),
      offRecord: dock.offRecord,
      page: { screen: screenOf(), subject },
      onText: (soFar) => {
        const at = mine()
        if (at && at.t.kind === 'live' && !at.stopped) (at.t.state = 'stream'), (at.t.text = soFar)
      }
    })
    const at = mine()
    // lane and cites ride along (LiveMeta) so the reply can say when it isn't from the student's notes
    if (at && at.t.kind === 'live' && !at.stopped) Object.assign(at.t, { state: 'done', text: r.text, sources: r.sources, tools: r.tools ?? [], shows: r.shows ?? [], fallback: r.fallback, room: r.room ?? null, remembered: r.remembered ?? [], reads: r.reads, proposals: r.proposals ?? [], proposed: r.proposed, lane: r.lane, cites: r.cites })
    if (r.threadId && !at?.off) agent.threadId = r.threadId
    /* A turn that ran a tool or drew something may have changed the plan: the pages showing it reload. */
    if ((r.tools?.length || r.shows?.length) && !r.fallback) emitPlanChanged({ from: 'plux' })
    if (r.deeper && r.turnId && at && !at.stopped && !at.off && !r.fallback) void deepen(id, q, subject, r.turnId, r.threadId)
  } catch (e) {
    const at = mine()
    if (at && !at.stopped) {
      if (isUnreachable(e)) {
        // Offline: the sample answers, and says so. Nothing is filed or drafted from a sample.
        const t = offline ?? turn(q, subject)
        at.t = ref(t)
        at.act = actOf(t)
        at.offline = true
      } else if (at.t.kind === 'live') {
        at.t.state = 'error'
        at.t.error = e instanceof Error ? e.message : 'Something went wrong'
      }
    }
  }
  finish()
}

const now = () => (typeof performance === 'undefined' ? 0 : performance.now())

const deepAborts = new Map<string, AbortController>()
/** The longest the deeper search may take before the first answer simply stays (the backend's turn deadline). */
export const DEEPEN_CAP_MS = 12_000

/** The answer cited no note: the first answer stays on screen while the backend searches the notes again, model
 *  choosing the words (POST /api/plux/turn with deeper_of). A cited answer replaces it, words and sources; anything
 *  else leaves it as it is. The student can stop it (`stopDeepen`); so can leaving the chat. */
export async function deepen(id: string, q: string, subject: Subject | null, firstTurnId: string, threadId?: string) {
  const live = () => {
    const at = agent.turns.find((x) => x.id === id)
    return at && at.t.kind === 'live' ? at.t : null
  }
  const t = live()
  if (!t) return
  const ctl = new AbortController()
  deepAborts.set(id, ctl)
  t.deepening = 'run'
  const cap = setTimeout(() => ctl.abort(), DEEPEN_CAP_MS)
  try {
    const r = await pluxTurn(q, { signal: ctl.signal, threadId, deeperOf: firstTurnId, page: { screen: screenOf(), subject } })
    const now = live()
    if (!now || now.deepening !== 'run') return
    if (r.improved && r.text) Object.assign(now, { text: r.text, sources: r.sources, reads: r.reads ?? now.reads, deepening: 'done' })
    else now.deepening = 'same'
  } catch {
    const now = live()
    if (now && now.deepening === 'run') now.deepening = undefined // timed out or failed: the first answer just stays
  } finally {
    clearTimeout(cap)
    deepAborts.delete(id)
  }
}

/** Stop searching: the first answer stays, and the backend keeps it stored (the stream closes before it can swap). */
export function stopDeepen(id: string) {
  const at = agent.turns.find((x) => x.id === id)
  if (at && at.t.kind === 'live' && at.t.deepening === 'run') at.t.deepening = 'stopped'
  deepAborts.get(id)?.abort()
  deepAborts.delete(id)
}

/** Stop, in the place send was: aborts here at once (no wait on anything), keeps what had arrived, and leaves the
 *  surface where it is. The turn can be sent again from the same place. */
export function stopTurn(id: string) {
  const at = agent.turns.find((x) => x.id === id)
  if (!at || at.seen) return
  at.stopped = true
  at.seen = true
  agent.working = false
  aborts.get(id)?.abort()
  aborts.delete(id)
}

/** Sends a stopped turn's words again, as typed. */
export function retryTurn(id: string) {
  const at = agent.turns.find((x) => x.id === id)
  return at ? ask(at.q, at.about ?? dock.subject) : null
}

/** KNW-35: back on the record deletes what was said off it. */
export function dropOffRecord() {
  agent.turns = agent.turns.filter((t) => !t.off)
}

/** Moves the surface for a turn's act. Called by the sidebar once the tool line has had its moment. */
export function perform(a: Act) {
  if (typeof location === 'undefined') return
  if (place(here()) !== place(a.href) || here() !== a.href) {
    location.hash = a.href
  }
}

/** Takes one turn back: the note leaves the notebook, the drafted change is withdrawn, and the surface goes back to
 *  where the student was. */
export function undoTurn(id: string) {
  const at = agent.turns.find((x) => x.id === id)
  if (!at || at.undone || !at.act) return
  at.undone = true
  if (at.t.kind === 'captured') uncapture(at.t.block)
  if (at.t.kind === 'reply' && at.t.r.kind === 'change') {
    const c = find(at.t.r.change.id)
    if (c && c.state === 'proposed') undoChange(c.id)
  }
  agent.target = null
  if (typeof location !== 'undefined' && here() === at.act.href && at.act.from !== at.act.href) {
    location.hash = at.act.from || 'today'
  }
}

export function openAgent() {
  agent.open = true
}
/** Hands the space back. The conversation stays, so reopening picks it up. */
export function closeAgent() {
  agent.open = false
  agent.working = false
  agent.target = null
}
/** Starts over: a fresh conversation. */
export function clearAgent() {
  agent.turns = []
  agent.working = false
  agent.target = null
  // New chat closes the backend's thread (it folds into a session note), so the next turn opens a fresh one.
  const tid = agent.threadId
  agent.threadId = null
  if (tid) void closeChat(tid).catch(() => {})
}

/** A stored turn pair as a finished sidebar turn: the student's words, then Plux's with the cites chat_store kept. */
export function turnsOfChat(rows: readonly ApiTurn[]): AgentTurn[] {
  const out: AgentTurn[] = []
  for (const r of rows) {
    if (r.role === 'student') {
      out.push({ id: `h-${r.id}`, q: r.text, t: ref({ kind: 'live', text: '', state: 'done', sources: [], tools: [], shows: [], fallback: false }), about: null, act: null, undone: false, seen: true, started: 0 })
      continue
    }
    const last = out[out.length - 1]
    if (!last || last.t.kind !== 'live' || last.t.text) continue
    let sources: Source[] = []
    try {
      const d = typeof r.reply === 'string' ? JSON.parse(r.reply) : r.reply
      if (Array.isArray(d?.sources)) sources = d.sources.filter((s: Source) => s && typeof s.label === 'string')
    } catch {
      /* a reply without its detail still shows its words */
    }
    last.t = ref({ ...last.t, text: r.text, sources })
  }
  return out.filter((t) => t.t.kind === 'live' && t.t.text)
}

/** Opens a past chat: its turns fill the sidebar and the next turn names its thread. The backend continues a closed
 *  thread as the open one (threads.resolve), with the old one's summary and notes as recalled context. */
export async function openChat(tid: string) {
  const v = await chatTurns(tid)
  stopAll()
  agent.turns = turnsOfChat(v.turns)
  agent.working = false
  agent.threadId = tid
}
const stopAll = () => {
  for (const c of aborts.values()) c.abort()
  aborts.clear()
  for (const c of deepAborts.values()) c.abort()
  deepAborts.clear()
}

/**
 * The agent's conversation (full-screen chat or left sidebar, multi-turn).
 *
 * A prompt sent from the dock is classified by intent (`classifyIntent`):
 * - Prompts that interact with or guide the student into the product (filing a note, drafting a plan change,
 *   opening a Board lesson or section) go directly to the left **sidebar** with the orange border beam & surface wave
 *   while Plux acts on the live right-hand surface.
 * - Conversational prompts that talk back and answer inline (explanations, card summaries, readiness, Q&A) open
 *   **full-screen chat** with the bottom-up orange wave / border beam animation.
 *
 * Switching manually from full-screen chat to the sidebar (`popToSidebar`) moves the conversation over quietly
 * without re-playing the border beam animation.
 */
import { proxy, ref } from 'valtio/vanilla'
import { aboutSubject, dock, turn, type Subject, type Turn } from '@/mvp/dock'
import { find, undo as undoChange } from '@/mvp/log'
import { notebook, uncapture } from '@/mvp/notebook'

export type PromptIntent = 'chat' | 'app'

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
  intent: PromptIntent
  /** Taken back with Undo. */
  undone: boolean
  /** Streamed once; reopening or switching views shows it whole. */
  seen: boolean
  /** Said off the record (KNW-35): dropped when the student goes back on the record. */
  off?: boolean
}

export const agent = proxy({
  /** The sidebar is open and the surface has made room for it. */
  open: false,
  /** Full-screen chat is open (conversational answers). */
  fullscreen: false,
  /** Whether the bottom dock prompt bar is open on /mvp. */
  promptOpen: false,
  /** Dock capsule bounds, used as origin for the prompt wave and prompt flight. */
  promptAnchor: null as DOMRect | null,
  /** Bumps ONLY on prompt-driven openings so manual view toggles (e.g. full screen -> sidebar) skip the border beam. */
  fx: { fullscreen: 0, sidebar: 0 },
  turns: [] as AgentTurn[],
  /** Plux is working on the newest turn: the sidebar/compose beam and the target glow. Presentation only. */
  working: false,
  /** The element Plux is acting on, found on the surface after it moved there. */
  target: null as Element | null,
  /** Bumps when Plux swaps the view, so the surface can play its wave. */
  swaps: 0,
  /** Where the prompt was typed (the dock's box), so it can fly from there into the conversation. */
  from: null as DOMRect | null,
  /** Talk (Just talk) is open full screen: a mode of the dock, not a place (NAV-02). */
  talk: false
})

/** Sets the element Plux points at. DOM nodes stay out of the proxy. */
export function point(el: Element | null) {
  agent.target = el ? ref(el) : null
}
/** Remembers where the prompt was typed, for the flight into the conversation. */
export function launchedFrom(r: DOMRect | null) {
  agent.from = r ? ref(r) : null
}
/** Tracks whether the bottom dock prompt bar is open and its last resting/open rectangle. */
export function setPromptState(open: boolean, rect?: DOMRect | null) {
  agent.promptOpen = open
  if (rect !== undefined) agent.promptAnchor = rect ? ref(rect) : null
}

let ids = 0
const here = () => (typeof location === 'undefined' ? '' : location.hash.slice(1))
const place = (h: string) => h.split('/')[0] ?? ''

const PLACE_WORD: Record<string, string> = { today: 'Today', map: 'your plan', board: 'the Board', arena: 'Arena', notebook: 'your notebook', you: 'You' }

/** Where a turn lands on the surface. A capture opens the notebook on the new note, a drafted change opens Today on
 *  its card, a lesson opens the Board, a section step guides there. Words, cards, blocked requests and capped days stay in chat. */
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
    const dest = PLACE_WORD[place(to)] ?? 'it'
    const guide = to === 'map' || to === 'arena' || to === 'notebook' || to === 'you' || to.startsWith('today/') || to === 'board'
    return {
      kind: 'open',
      href: to,
      doing: guide ? `Opening ${dest}` : 'Checking your plan',
      done: `Opened ${dest}`,
      from
    }
  }
  return null
}

/** Classifies whether a prompt interacts with / guides into the app ('app' -> sidebar) or asks for a conversational
 *  answer ('chat' -> full-screen chat). Pure, so routing is deterministic and testable. */
export function classifyIntent(_raw: string, _t: Turn, act: Act | null): PromptIntent {
  return act ? 'app' : 'chat'
}

/** Sends a prompt: runs the turn, classifies intent, and routes to full-screen chat or the sidebar. */
export function ask(raw: string, subject: Subject | null = dock.subject, opts?: { from?: 'dock' | 'fullscreen' | 'sidebar' }): AgentTurn | null {
  const q = raw.trim()
  if (!q) return null
  const source = opts?.from ?? (agent.open ? 'sidebar' : agent.fullscreen ? 'fullscreen' : 'dock')
  const about = subject && aboutSubject(q, subject) ? { ...subject } : null
  const t = turn(q, subject)
  const act = actOf(t)
  const intent = classifyIntent(q, t, act)
  const at: AgentTurn = { id: `at-${++ids}`, q, t: ref(t), about, act, intent, undone: false, seen: false, off: dock.offRecord }
  agent.turns.push(at)
  if (source === 'sidebar') {
    agent.open = true
    agent.fullscreen = false
  } else if (intent === 'app') {
    const wasSidebar = agent.open
    agent.open = true
    agent.fullscreen = false
    if (!wasSidebar) agent.fx.sidebar += 1
  } else {
    agent.fullscreen = true
    agent.open = false
    if (source === 'dock') agent.fx.fullscreen += 1
  }
  agent.working = !!act || t.kind === 'reply'
  return at
}

/** KNW-35: back on the record deletes what was said off it. */
export function dropOffRecord() {
  agent.turns = agent.turns.filter((t) => !t.off)
}

/** Moves the surface for a turn's act. Called by the sidebar once the tool line has had its moment. */
export function perform(a: Act) {
  if (typeof location === 'undefined') return
  if (place(here()) !== place(a.href) || here() !== a.href) {
    agent.swaps += 1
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
    agent.swaps += 1
    location.hash = at.act.from || 'today'
  }
}

export function openAgent() {
  agent.fullscreen = false
  agent.open = true
  agent.fx.sidebar += 1
}
/** Pops full-screen chat over into the sidebar quietly — never triggers the border beam animation. */
export function popToSidebar() {
  launchedFrom(null)
  agent.target = null
  agent.fullscreen = false
  agent.open = true
}
/** Expands the sidebar into full-screen chat quietly without re-firing the submit beam. */
export function expandToFullScreen() {
  launchedFrom(null)
  agent.target = null
  agent.open = false
  agent.fullscreen = true
}
/** Hands the space back. The conversation stays, so reopening picks it up. */
export function closeAgent() {
  agent.open = false
  agent.fullscreen = false
  agent.working = false
  agent.target = null
}
/** Starts over: a fresh conversation. */
export function clearAgent() {
  agent.turns = []
  agent.working = false
  agent.target = null
}

/**
 * The agent sidebar: a turn-based conversation with Plux on the left while the product stays live on the right.
 * A prompt sent from the dock flies into it; Plux answers in the conversation and acts on the surface (opens the
 * place, points at what it changed), and a tool card names what it did, with Undo. Esc or the close control hands the
 * space back. Not in the PRD yet: it's the dock's answer in place (PROF-03, NAV-02) moved to the side.
 *
 * Drawn with the chat layer (src/base/chat, assistant-ui): its bubbles, its reply action bar, its tool box, its
 * composer and send key, its follow-the-end and jump-to-latest. agent.ts stays the store; assistant-ui only renders it.
 */
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { usePathname } from 'next/navigation'
import { AssistantRuntimeProvider, ComposerPrimitive, MessagePrimitive, ThreadPrimitive, useAui, useExternalStoreRuntime, type FeedbackAdapter, type ThreadMessageLike, type ToolCallMessagePartProps } from '@assistant-ui/react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { ContextChips, ContextMeter, JumpToLatest, LineBand, ReplyActions, SendKey, ToolBox, ToolRow, UserMessage, type ContextItem } from '@/base/chat'
import { TurnBody } from '@/mvp/DockReply'
import { SUBJECT_WORD, dock } from '@/mvp/dock'
import { agent, ask, clearAgent, closeAgent, dropOffRecord, launchedFrom, perform, point, retryTurn, screenOf, stopTurn, undoTurn, type AgentTurn } from './agent'
import type { Room } from './api'
import { PastChats, Remembers } from './SidePanels'
import { elapsedLabel } from './follow'
import { OffRecord } from '@/mvp/DockMore'
import { Beam, useReducedMotion } from './fx'
import { findOnSurface } from './spot'

/** The tool card holds "doing" this long before Plux moves the surface, then the place needs a beat to arrive. */
const DOING_MS = 640
const ARRIVE_MS = 620

/** One turn becomes a pair: the student's line, and Plux's reply as one part that draws the turn (TurnPart). */
type Msg = { id: string; at: AgentTurn; role: 'user' | 'assistant' }
const toThread = (m: Msg, rated?: 'positive' | 'negative'): ThreadMessageLike => ({
  id: m.id,
  role: m.role,
  ...(rated ? { metadata: { submittedFeedback: { type: rated } } } : {}),
  content:
    m.role === 'user'
      ? [{ type: 'text', text: m.at.about ? `${m.at.q}\n${SUBJECT_WORD[m.at.about.kind]}: ${m.at.about.label}` : m.at.q }]
      : [{ type: 'tool-call', toolCallId: `${m.at.id}-turn`, toolName: 'agent-turn', args: { id: m.at.id }, argsText: '', result: m.at.seen ? { ok: true } : undefined }]
})

export default function AgentSidebar() {
  useTrack(agent, dock)
  const n = agent.turns.length
  const last = agent.turns[n - 1]
  const busy = agent.working
  const msgs = useMemo<Msg[]>(() => agent.turns.flatMap((at) => [{ id: `${at.id}-q`, at, role: 'user' as const }, { id: `${at.id}-a`, at, role: 'assistant' as const }]), [agent.turns, n]) // eslint-disable-line react-hooks/exhaustive-deps
  const [rated, setRated] = useState<Record<string, 'positive' | 'negative'>>({})
  // TICKET: no route takes feedback on a dock reply (the only feedback route is POST /changes/{version}/feedback, for
  // plan changes), so a reply's thumbs stay in this component.
  const feedback = useRef<FeedbackAdapter>({ submit: () => {} })
  feedback.current.submit = ({ message, type }) => setRated((r) => ({ ...r, [message.id]: type }))
  const box = useRef<HTMLDivElement>(null)
  /* The sidebar shows the chat, the past chats or what Plux remembers; a new turn always brings the chat back. */
  const [view, setView] = useState<'chat' | 'past' | 'kept'>('chat')
  useEffect(() => setView('chat'), [n])
  const toggle = (v: 'past' | 'kept') => setView((x) => (x === v ? 'chat' : v))
  /* The newest turn's context, as the backend measured it (done.context). New chat clears the turns, so this too. */
  const room = latestRoom(agent.turns)

  const runtime = useExternalStoreRuntime<Msg>({
    messages: msgs,
    isRunning: busy && !!last && !last.seen,
    convertMessage: (m) => toThread(m, rated[m.id]),
    adapters: { feedback: feedback.current },
    onNew: async (m) => {
      const t = m.content.map((c) => (c.type === 'text' ? c.text : '')).join('').trim()
      if (!t) return
      launchedFrom(box.current?.getBoundingClientRect() ?? null)
      ask(t)
    },
    onCancel: async () => {
      if (last) stopTurn(last.id)
    }
  })

  /* Esc hands the space back, unless something is half typed. */
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (!agent.open || agent.talk || e.key !== 'Escape') return
      const t = e.target as HTMLTextAreaElement | null
      if (t?.id === 'ag-input' && t.value.trim()) return
      e.stopPropagation()
      closeAgent()
    }
    addEventListener('keydown', k, { capture: true })
    return () => removeEventListener('keydown', k, { capture: true })
  }, [])

  return (
    <aside className={cx('ag-side', { open: agent.open })} inert={!agent.open} aria-label="Plux" data-dock-keep="">
      <header className="ag-head">
        <span className="ag-who">
          <MascotIcon size={30} className="ag-face" />
          <b>Plux</b>
          <small className="ag-state" role="status">
            {busy && last ? <Waiting since={last.started} /> : ''}
          </small>
        </span>
        <button type="button" className={cx('ag-icon', { on: view === 'past' })} style={{ '--i': 0 } as CSSProperties} aria-label="Past chats" aria-pressed={view === 'past'} data-tip="Past chats" onClick={() => toggle('past')}>
          <Icon name="clock" bold size={20} />
        </button>
        <button type="button" className={cx('ag-icon', { on: view === 'kept' })} style={{ '--i': 0 } as CSSProperties} aria-label="What Plux remembers" aria-pressed={view === 'kept'} data-tip="What Plux remembers" onClick={() => toggle('kept')}>
          <Icon name="bulb" bold size={20} />
        </button>
        <button type="button" className={cx('ag-icon', { on: dock.offRecord })} style={{ '--i': 0 } as CSSProperties} aria-label={dock.offRecord ? 'Off the record' : 'Go off the record'} aria-pressed={dock.offRecord} data-tip={dock.offRecord ? 'Off the record' : 'Go off the record'} onClick={() => (dock.offRecord ? ((dock.offRecord = false), dropOffRecord()) : (dock.offRecord = true))}>
          <Icon name="lock" bold size={20} />
        </button>
        <button type="button" className="ag-icon" style={{ '--i': 0 } as CSSProperties} aria-label="New chat" data-tip="New chat" onClick={clearAgent} disabled={!n}>
          <Icon name="plus" bold size={20} />
        </button>
        <button type="button" className="ag-icon" style={{ '--i': 1 } as CSSProperties} aria-label="Close, Esc" data-tip="Close · Esc" onClick={closeAgent}>
          <Icon name="panel" bold size={20} />
        </button>
      </header>

      <OffRecord onBack={dropOffRecord} />
      {view === 'past' && <PastChats onDone={() => setView('chat')} />}
      {view === 'kept' && <Remembers />}
      <AssistantRuntimeProvider runtime={runtime}>
        <ThreadPrimitive.Root className="cht ag-cht" hidden={view !== 'chat'}>
          <ThreadPrimitive.Viewport className="cht-log" aria-label="Conversation with Plux" turnAnchor="top">
            <ThreadPrimitive.Empty>
              <p className="cht-empty">Ask about anything on the page. I’ll show you what I change.</p>
            </ThreadPrimitive.Empty>
            <ThreadPrimitive.Messages components={{ UserMessage, AssistantMessage }} />
            <LineBand />
            <JumpToLatest />
          </ThreadPrimitive.Viewport>
          <div className="cht-foot-area">
            <Sees room={room} />
            <Beam active={busy} size="md" strength={0.9} className="ag-field-beam">
              <div ref={box} className="cht-dock">
                <div className="cht-layer">
                  <Compose first={!n} room={room} />
                </div>
              </div>
            </Beam>
          </div>
        </ThreadPrimitive.Root>
      </AssistantRuntimeProvider>
    </aside>
  )
}

/** The newest turn's measured context, or null before any live turn has one. */
export function latestRoom(turns: readonly AgentTurn[]): Room | null {
  for (let i = turns.length - 1; i >= 0; i--) {
    const t = turns[i]!.t
    if (t.kind === 'live' && t.room) return t.room
  }
  return null
}

/** What the backend's context builder had, by name (agent_context.sees), as chips. */
const SEES: Record<string, Omit<ContextItem, 'id'>> = {
  card: { label: 'Your profile', kind: 'card', icon: 'user' },
  goal: { label: 'Today’s goal', kind: 'note', icon: 'flag' },
  plan: { label: 'Your plan', kind: 'page', icon: 'map' },
  memories: { label: 'What it remembers', kind: 'note', icon: 'bulb' },
  notebook: { label: 'Your notebook', kind: 'note', icon: 'notes' },
  summary: { label: 'Earlier in this chat', kind: 'note', icon: 'quotes' },
  past_chats: { label: 'Past chats', kind: 'note', icon: 'clock' },
  habits: { label: 'Your habits', kind: 'note', icon: 'sprout' }
}
const PAGE_WORD: Record<string, string> = { today: 'Today', plan: 'Plan', board: 'The Board', you: 'You', notebook: 'Notebook' }

/** "Plux can see": the page and what's selected (both sent with the turn), then what the last turn's context had. The
 *  selection's chip is removable, with Undo. Off the record Plux sees only the chat (agent.py sends it no page). */
function Sees({ room }: { room: Room | null }) {
  useTrack(dock)
  usePathname() // a move to another place redraws the page chip (screenOf reads the route)
  const [dropped, setDropped] = useState<typeof dock.subject>(null)
  if (dock.offRecord) return <ContextChips items={[]} />
  const screen = screenOf()
  const items: ContextItem[] = []
  if (dock.subject) items.push({ id: 'subject', label: `${SUBJECT_WORD[dock.subject.kind]}: ${dock.subject.label}`, kind: 'selection', icon: 'node-tree' })
  const pageWord = PAGE_WORD[screen] ?? (screen ? screen[0]!.toUpperCase() + screen.slice(1) : '')
  if (pageWord && !(screen === 'plan' && room?.sees.includes('plan'))) items.push({ id: 'page', label: `${pageWord} page`, kind: 'page', icon: 'panel' })
  for (const k of room?.sees ?? []) if (SEES[k]) items.push({ id: k, ...SEES[k]! })
  return (
    <ContextChips
      items={items}
      removed={dropped && !dock.subject ? [{ id: 'subject', label: dropped.label, kind: 'selection', icon: 'node-tree' }] : []}
      canRemove={(c) => c.id === 'subject'}
      onRemove={(c) => {
        if (c.id !== 'subject' || !dock.subject) return
        setDropped(dock.subject)
        dock.subject = null
      }}
      onUndo={() => {
        dock.subject = dropped
        setDropped(null)
      }}
    />
  )
}

/** The chat layer's composer: words, then a bar with Talk and the send key (Stop while Plux works on the newest turn). */
function Compose({ first, room }: { first: boolean; room: Room | null }) {
  const aui = useAui()
  const field = useRef<HTMLTextAreaElement>(null)
  useTrack(agent)
  /* Opening puts the cursor in the field, so the next turn is one keystroke away. */
  useEffect(() => {
    if (agent.open) window.setTimeout(() => field.current?.focus({ preventScroll: true }), 120)
  }, [agent.open]) // eslint-disable-line react-hooks/exhaustive-deps
  /* A suggestion inside a reply ("Ask: …") drops its words into the field to edit before sending. */
  useEffect(() => {
    drafter.set = (x: string) => (aui.composer().setText(x), field.current?.focus())
    return () => void (drafter.set = () => {})
  }, [aui])
  const placeholder = first ? 'What do you need help with?' : 'Reply to Plux'
  return (
    <ComposerPrimitive.Root className="cht-compose">
      <ComposerPrimitive.Input ref={field} id="ag-input" className="cht-input-text" aria-label="Message Plux" placeholder={placeholder} rows={1} autoFocus={false} />
      <div className="cht-bar">
        <span className="cht-bar-note">{room && !dock.offRecord && <ContextMeter used={room.used} total={room.cap} />}</span>
        <button type="button" className="cht-icon" aria-label="Talk" data-tip="Talk" onClick={() => (agent.talk = true)}>
          <Icon name="mic" size={18} />
        </button>
        <SendKey />
      </div>
    </ComposerPrimitive.Root>
  )
}
const drafter = { set: (_x: string) => {} }

/** Plux's side: the turn, then the chat layer's action bar (only under the newest reply; right-click for an older one). */
function AssistantMessage() {
  return (
    <MessagePrimitive.Root className="cht-msg cht-a">
      <div className="cht-a-body">
        <MessagePrimitive.Parts components={{ tools: { by_name: { 'agent-turn': TurnPart } } }} />
        <ReplyActions />
      </div>
    </MessagePrimitive.Root>
  )
}

/** One turn's reply: what Plux did on the surface (the chat layer's tool box), then its answer. */
function TurnPart({ args }: ToolCallMessagePartProps<{ id: string }, unknown>) {
  useTrack(agent)
  const at = agent.turns.find((x) => x.id === args.id)
  return at ? <TurnItem at={at} newest={at === agent.turns.at(-1)} /> : null
}

function TurnItem({ at, newest }: { at: AgentTurn; newest: boolean }) {
  const reduced = useReducedMotion()
  const me = useRef<HTMLDivElement>(null)
  const [phase, setPhase] = useState<'doing' | 'done'>(() => (at.seen || !at.act ? 'done' : 'doing'))
  /* It still sends "seen" after the first paint, so a turn streams once and never again. */
  const [still] = useState(at.seen)

  /* The prompt flies from where it was typed into its bubble in the conversation. */
  useLayoutEffect(() => {
    const from = agent.from
    const el = me.current?.closest('.cht-msg')?.previousElementSibling?.querySelector<HTMLElement>('.cht-bubble')
    if (!newest || at.seen || !from || !el || reduced) return
    launchedFrom(null)
    const to = el.getBoundingClientRect()
    const dx = from.left - to.left
    const dy = from.top + from.height / 2 - (to.top + to.height / 2)
    el.animate([{ transform: `translate(${dx}px, ${dy}px) scale(0.94)`, opacity: 0.4 }, { transform: 'none', opacity: 1 }], { duration: 520, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /* Plux acts: the tool row says what it's doing, the surface moves, then it points at what changed. */
  useEffect(() => {
    if (at.seen) return
    const timers: number[] = []
    if (at.t.kind === 'live') return // a live turn ends when its stream does (agent.ts runLive)
    if (!at.act) {
      timers.push(window.setTimeout(() => !at.stopped && ((agent.working = false), (at.seen = true)), 900))
    } else {
      const act = at.act
      timers.push(
        window.setTimeout(() => !at.stopped && perform(act), DOING_MS),
        window.setTimeout(() => {
          if (at.stopped) return
          const el = act.needle ? findOnSurface(act.needle) : null
          point(el)
          setPhase('done')
          agent.working = false
          at.seen = true
        }, DOING_MS + ARRIVE_MS)
      )
    }
    return () => timers.forEach(clearTimeout)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div ref={me} className={cx('ag-turn', { undone: at.undone })}>
      {at.act && <ActRow at={at} phase={phase} />}
      {at.offline && <p className="cht-faint">Offline: Plux can’t be reached, so this is a sample answer, not from your record.</p>}
      {at.t.kind !== 'captured' && <TurnBody t={at.t} turnId={at.id} still={still} halt={!!at.stopped} onAsk={(x) => drafter.set(x)} onSurface={!!at.act} />}
    </div>
  )
}

/** What Plux did on the surface, as the chat layer's tool box: named, with Undo and Show me (or Try again once stopped). */
function ActRow({ at, phase }: { at: AgentTurn; phase: 'doing' | 'done' }) {
  const act = at.act!
  const icon = act.kind === 'file' ? 'notes' : act.kind === 'draft' ? 'list' : 'chevron'
  const running = phase === 'doing' && !at.stopped
  const label = at.stopped ? 'Stopped. Nothing moved.' : at.undone ? 'Taken back.' : running ? act.doing : act.done
  const actions = at.stopped ? (
    <button type="button" className="pill small ghosted" onClick={() => retryTurn(at.id)}>
      Try again
    </button>
  ) : phase === 'done' && !at.undone ? (
    <>
      <button type="button" className="pill small ghosted" onClick={() => undoTurn(at.id)}>
        Undo
      </button>
      <a className="pill small ghosted" href={`#${act.href}`} onClick={() => window.setTimeout(() => point(act.needle ? findOnSurface(act.needle) : null), ARRIVE_MS)}>
        Show me
      </a>
    </>
  ) : undefined
  return (
    <ToolBox icons={[at.stopped ? 'pause' : at.undone ? 'undo' : icon]} title={running ? 'Working on the page' : 'Did on the page'} shine={running} open>
      <ToolRow icon={at.stopped ? 'pause' : at.undone ? 'undo' : icon} label={label} state={running ? 'run' : at.stopped || at.undone ? 'denied' : 'done'} actions={actions} plain />
    </ToolBox>
  )
}

/** "On it", then from 4 s how long it has been: read off the clock (performance.now()), the interval only says when to look. */
function Waiting({ since }: { since: number }) {
  const [, tick] = useState(0)
  useEffect(() => {
    const id = window.setInterval(() => tick((x) => x + 1), 500)
    return () => clearInterval(id)
  }, [])
  const e = elapsedLabel(performance.now() - since)
  return (
    <>
      On it{e && <span className="ag-elapsed"> · {e}</span>}
    </>
  )
}

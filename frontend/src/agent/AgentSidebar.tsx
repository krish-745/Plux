/**
 * The agent sidebar: a turn-based conversation with Plux on the left while the product stays live on the right.
 * A prompt sent from the dock flies into it; Plux answers in the conversation and acts on the surface (opens the
 * place, points at what it changed), and a tool card names what it did, with Undo. Esc or the close control hands the
 * space back. Not in the PRD yet: it's the dock's answer in place (PROF-03, NAV-02) moved to the side.
 */
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { TurnBody } from '@/mvp/DockReply'
import { SUBJECT_WORD, dock } from '@/mvp/dock'
import { agent, ask, clearAgent, closeAgent, dropOffRecord, launchedFrom, perform, point, undoTurn, type AgentTurn } from './agent'
import { OffRecord } from '@/mvp/DockMore'
import { Beam, useReducedMotion } from './fx'
import { findOnSurface } from './spot'

/** The tool card holds "doing" this long before Plux moves the surface, then the place needs a beat to arrive. */
const DOING_MS = 640
const ARRIVE_MS = 620

export default function AgentSidebar() {
  useTrack(agent, dock)
  const log = useRef<HTMLOListElement>(null)
  const field = useRef<HTMLTextAreaElement>(null)
  const [draft, setDraft] = useState('')

  /* Esc hands the space back, unless something is half typed. */
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (!agent.open || agent.talk) return
      if (e.key === 'Escape' && !(e.target === field.current && draft.trim())) {
        e.stopPropagation()
        closeAgent()
      }
    }
    addEventListener('keydown', k, { capture: true })
    return () => removeEventListener('keydown', k, { capture: true })
  }, [draft])

  /* The newest turn stays in view. */
  const n = agent.turns.length
  useEffect(() => {
    const el = log.current
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' })
  }, [n])
  /* Opening puts the cursor in the field, so the next turn is one keystroke away. */
  useEffect(() => {
    if (agent.open) window.setTimeout(() => field.current?.focus({ preventScroll: true }), 120)
  }, [agent.open])

  function send() {
    if (!draft.trim()) return
    launchedFrom(field.current?.getBoundingClientRect() ?? null)
    ask(draft)
    setDraft('')
  }

  const busy = agent.working
  return (
    <aside className={cx('ag-side', { open: agent.open })} inert={!agent.open} aria-label="Plux" data-dock-keep="">
      <header className="ag-head">
        <span className="ag-who">
          <MascotIcon size={30} className="ag-face" />
          <b>Plux</b>
          <small className="ag-state" role="status">
            {busy ? 'On it' : ''}
          </small>
        </span>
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
      <ol className="ag-log" ref={log} aria-live="polite">
        {n === 0 && (
          <li className="ag-empty">
            <p>Ask about anything on the page. I’ll open the place and show you what I changed.</p>
          </li>
        )}
        {agent.turns.map((t, i) => (
          <TurnItem key={t.id} at={t} newest={i === n - 1} onAsk={(x) => (setDraft(x), field.current?.focus())} />
        ))}
      </ol>

      <form
        className="ag-compose"
        onSubmit={(e) => {
          e.preventDefault()
          send()
        }}
      >
        {dock.subject && (
          <span className="fa-subject ag-subject">
            <small>{SUBJECT_WORD[dock.subject.kind]}</small> {dock.subject.label}
            <button type="button" aria-label="Clear what’s selected" onClick={() => (dock.subject = null)}>
              <Icon name="close" size={12} />
            </button>
          </span>
        )}
        <Beam active={busy} size="md" strength={0.9} className="ag-field-beam">
          <div className="ag-field">
            <label className="mv-sr" htmlFor="ag-input">
              Ask Plux
            </label>
            <textarea
              id="ag-input"
              ref={field}
              rows={1}
              value={draft}
              placeholder={n ? 'Reply to Plux' : 'What do you need help with?'}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  send()
                }
              }}
            />
            <button type="button" className="ag-icon ag-talk" aria-label="Talk" data-tip="Talk" onClick={() => (agent.talk = true)}>
              <Icon name="mic" bold size={20} />
            </button>
            <button type="submit" className={cx('round send ag-send', { off: !draft.trim() })} aria-label="Send" disabled={!draft.trim()}>
              <Icon name="send" size={18} />
            </button>
          </div>
        </Beam>
      </form>
    </aside>
  )
}

/** One turn: the student's words, what Plux did on the surface, then its answer. */
function TurnItem({ at, newest, onAsk }: { at: AgentTurn; newest: boolean; onAsk: (x: string) => void }) {
  const reduced = useReducedMotion()
  const q = useRef<HTMLParagraphElement>(null)
  const [phase, setPhase] = useState<'doing' | 'done'>(() => (at.seen || !at.act ? 'done' : 'doing'))
  /* It still sends "seen" after the first paint, so a turn streams once and never again. */
  const [still] = useState(at.seen)

  /* The prompt flies from where it was typed into its place in the conversation. */
  useLayoutEffect(() => {
    const from = agent.from
    const el = q.current
    if (!newest || at.seen || !from || !el || reduced) return
    launchedFrom(null)
    const to = el.getBoundingClientRect()
    const dx = from.left - to.left
    const dy = from.top + from.height / 2 - (to.top + to.height / 2)
    el.animate([{ transform: `translate(${dx}px, ${dy}px) scale(0.94)`, opacity: 0.4 }, { transform: 'none', opacity: 1 }], { duration: 520, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /* Plux acts: the tool card says what it's doing, the surface moves, then it points at what changed. */
  useEffect(() => {
    if (at.seen) return
    const timers: number[] = []
    if (!at.act) {
      timers.push(window.setTimeout(() => ((agent.working = false), (at.seen = true)), 900))
    } else {
      const act = at.act
      timers.push(
        window.setTimeout(() => perform(act), DOING_MS),
        window.setTimeout(() => {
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
    <li className={cx('ag-turn', { undone: at.undone })}>
      <p className="ag-q" ref={q}>
        {at.q}
        {at.about && (
          <small className="ag-about">
            {SUBJECT_WORD[at.about.kind]}: {at.about.label}
          </small>
        )}
      </p>
      <div className="ag-a">
        <MascotIcon size={22} className="ag-a-face" />
        <div className="ag-a-body">
          {at.act && <ToolCard at={at} phase={phase} />}
          {at.t.kind !== 'captured' && <TurnBody t={at.t} still={still} onAsk={onAsk} onSurface={!!at.act} />}
        </div>
      </div>
    </li>
  )
}

/** What Plux did on the surface, named, with Undo (and Open, to go back to it after looking elsewhere). */
function ToolCard({ at, phase }: { at: AgentTurn; phase: 'doing' | 'done' }) {
  const act = at.act!
  const icon = act.kind === 'file' ? 'notes' : act.kind === 'draft' ? 'list' : 'chevron'
  return (
    <div className={cx('ag-tool', `is-${phase}`, { undone: at.undone })} role="status">
      <span className="ag-tool-mark" aria-hidden="true">
        {phase === 'doing' ? <span className="ui-status" data-state="working" /> : <Icon name={at.undone ? 'undo' : icon} size={16} />}
      </span>
      <span className="ag-tool-text">{at.undone ? 'Taken back.' : phase === 'doing' ? act.doing : act.done}</span>
      {phase === 'done' && !at.undone && (
        <span className="ag-tool-acts">
          <button type="button" className="pill small ghosted" onClick={() => undoTurn(at.id)}>
            Undo
          </button>
          <a className="pill small ghosted" href={`#${act.href}`} onClick={() => window.setTimeout(() => point(act.needle ? findOnSurface(act.needle) : null), ARRIVE_MS)}>
            Show me
          </a>
        </span>
      )}
    </div>
  )
}

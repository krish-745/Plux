import { Button } from '@ui-sdk/react/button'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { TurnBody } from '@/mvp/DockReply'
import { SUBJECT_WORD } from '@/mvp/dock'
import { agent, launchedFrom, perform, point, popToSidebar, undoTurn, type AgentTurn } from './agent'
import { useReducedMotion } from './fx'
import { findOnSurface } from './spot'

export const DOING_MS = 380
export const ARRIVE_MS = 400

export default function TurnItem({ at, newest, onAsk }: { at: AgentTurn; newest: boolean; onAsk: (x: string) => void }) {
  const reduced = useReducedMotion()
  const q = useRef<HTMLParagraphElement>(null)
  const [phase, setPhase] = useState<'doing' | 'done'>(() => (at.seen || !at.act ? 'done' : 'doing'))
  const [still] = useState(at.seen)

  useLayoutEffect(() => {
    const from = agent.from
    const el = q.current
    if (!newest || at.seen || !from || !el || reduced || typeof el.animate !== 'function') return
    launchedFrom(null)
    const to = el.getBoundingClientRect()
    const dx = from.left - to.left
    const dy = from.top + from.height / 2 - (to.top + to.height / 2)
    el.animate([{ transform: `translate3d(${dx}px, ${dy}px, 0) scale(0.96)`, opacity: 0.45 }, { transform: 'none', opacity: 1 }], { duration: 240, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (at.seen) return
    const timers: number[] = []
    if (!at.act) {
      timers.push(window.setTimeout(() => ((agent.working = false), (at.seen = true)), 650))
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
      <article className="ag-turn-card">
        <p className="ag-q" ref={q}>
          {at.q}
          {at.about && (
            <small className="ag-about">
              {SUBJECT_WORD[at.about.kind]}: {at.about.label}
            </small>
          )}
        </p>
        <div className="ag-a">
          <MascotIcon size={24} className="ag-a-face" />
          <div className="ag-a-body">
            {at.act && <ToolCard at={at} phase={phase} />}
            {at.t.kind !== 'captured' && <TurnBody t={at.t} still={still} onAsk={onAsk} onSurface={!!at.act} />}
          </div>
        </div>
      </article>
    </li>
  )
}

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
          <Button type="button" className="pill small ghosted" onClick={() => undoTurn(at.id)}>
            Undo
          </Button>
          <a
            className="pill small ghosted"
            href={`#${act.href}`}
            onClick={() => {
              if (agent.fullscreen) popToSidebar()
            }}
          >
            Show me
          </a>
        </span>
      )}
    </div>
  )
}

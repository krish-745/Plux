/**
 * The changes tray (NAV-03, NAV-04, R-189): everything Plux changed or proposed today, from any place, each with
 * Accept or Undo. It carries the app's one badge, and only while something waits for a yes.
 * Open items are the same paper change cards as Today (paper means "Plux changed something"); decided ones drop to
 * a quiet line that can still be undone or put back.
 */
import { useEffect, useRef, useState } from 'react'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { journey } from '@/base/journey'
import { ChangeCard } from './ChangeCards'
import { STATE_WORD, log, redo, undo, type Change } from './log'
import './tray.css'

/** Today's changes for this student, newest first. Pure, so the badge rule is tested without a screen. */
export function todays(changes: Change[], persona: string, today: number) {
  return changes.filter((c) => c.persona === persona && c.day === today).reverse()
}
/** NAV-04: one badge at most, and only for things that wait for a yes. */
export const waiting = (list: Change[]) => list.filter((c) => c.state === 'proposed').length

export default function ChangesTray() {
  useTrack(log, journey)
  const [open, setOpen] = useState(false)
  const btn = useRef<HTMLButtonElement>(null)
  const panel = useRef<HTMLDivElement>(null)
  const list = todays(log.changes, journey.personaId, log.today)
  const wait = waiting(list)
  const fresh = list.filter((c) => !c.seen && (c.state === 'proposed' || c.state === 'applied'))
  const done = list.filter((c) => !fresh.includes(c))

  useEffect(() => {
    if (!open) return
    panel.current?.focus()
    const away = (e: PointerEvent) => {
      const t = e.target as Node
      if (!panel.current?.contains(t) && !btn.current?.contains(t)) setOpen(false)
    }
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false)
        btn.current?.focus()
      }
    }
    window.addEventListener('pointerdown', away)
    window.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('pointerdown', away)
      window.removeEventListener('keydown', key)
    }
  }, [open])

  return (
    <div className="tray">
      <button
        ref={btn}
        type="button"
        className={cx('tray-btn', { on: open })}
        aria-expanded={open}
        aria-controls="tray-panel"
        aria-label={wait ? `Today’s changes, ${wait} waiting for you` : 'Today’s changes'}
        onClick={() => setOpen((o) => !o)}
      >
        <TrayGlyph />
        {wait > 0 && (
          <span key={wait} className="tray-badge" aria-hidden="true">
            {wait}
          </span>
        )}
      </button>
      <div ref={panel} id="tray-panel" className={cx('tray-panel', { open })} role="dialog" aria-label="Today’s changes" tabIndex={-1} inert={!open}>
        <header>
          <b>Today’s changes</b>
          <small>{list.length === 0 ? 'None yet' : wait ? `${wait} waiting for you` : `${list.length} today, all seen`}</small>
        </header>
        {list.length === 0 && <p className="tray-empty">Nothing changed today. When Plux moves something, it lands here first.</p>}
        {fresh.length > 0 && (
          <div className="tray-cards">
            {fresh.map((c) => (
              <ChangeCard key={c.id} c={c} compact />
            ))}
          </div>
        )}
        {done.length > 0 && (
          <ul className="tray-done" aria-label="Decided today">
            {done.map((c) => (
              <li key={c.id}>
                <span className={cx('tray-state', c.state)} aria-hidden="true" />
                <div>
                  <b>{c.title}</b>
                  <small>{STATE_WORD[c.state]}</small>
                </div>
                {(c.state === 'applied' || c.state === 'approved') && (
                  <button type="button" className="tray-act" onClick={() => undo(c.id)}>
                    Undo
                  </button>
                )}
                {c.state === 'undone' && (
                  <button type="button" className="tray-act" onClick={() => redo(c.id)}>
                    Put back
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        <a className="tray-all" href="#map" onClick={() => setOpen(false)}>
          Every change, on Plan
        </a>
      </div>
    </div>
  )
}

/** Two cards, the front one turned: a change is a card that moved. Two-tone, like the rest of the set. */
function TrayGlyph() {
  return (
    <svg className="tray-glyph" viewBox="0 0 24 24" aria-hidden="true">
      <rect className="tray-back" x="4.5" y="5" width="11" height="14" rx="2.5" />
      <g className="tray-front">
        <rect x="9" y="6.5" width="11" height="14" rx="2.5" />
        <path d="M12.5 12.5h4M12.5 15.5h2.5" />
      </g>
    </svg>
  )
}

/**
 * The changes tray (NAV-03): opens from the dock, lists what Plux changed or proposed today, each with Accept or Undo.
 * Built from the system's own parts (ui-raised, RowGroup, ActRow, .pill, EmptyState). It scrolls itself and holds the wheel
 * (overscroll-behavior), and the page-level wheel handlers leave it alone (`inOverlay`, base/overlay.ts).
 * Two directions are kept behind the dev picker (`?dev&proto=tray&v=1|2`): Sheet rises out of the dock like a reply;
 * Ledger slides in from the right edge as a day's timeline. Sheet is the default.
 */
import { useEffect, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { ActRow, RowGroup } from '@/base/Sheet'
import { useTrack } from '@/base/store'
import { journey } from '@/base/journey'
import { bar, loadBar } from './barLive'
import { log } from './log'
import { edits, notebook } from './notebook'
import { KIND_WORD, trayAccept, trayDecline, trayItems, trayRedo, trayUndo, type TrayItem } from './tray'
import { devData, WORST_TRAY } from './worst'
import './screens-a.css'
import { EmptyState } from '@/base/motion/EmptyState'

export type TrayLook = 'sheet' | 'ledger'

/** The items, or a dev fixture when `?dev&data=worst|empty|one` is set (break-ui). */
function useItems(): TrayItem[] {
  useTrack(log, notebook, journey, edits, bar)
  useEffect(() => void loadBar(), [])  // the student's own proposals and plan history (the top bar loads its own counts)
  const d = devData()
  if (d === 'empty') return []
  if (d === 'one') return trayItems().slice(0, 1)
  if (d === 'worst') return WORST_TRAY
  return trayItems()
}

const ICON: Record<TrayItem['kind'], string> = { plan: 'map', notebook: 'notes', memory: 'spark' }

/** What a settled change says it is, quietly, ahead of its why. */
const stateWord = (it: TrayItem) => (it.state === 'done' ? (it.you ? 'Done by you' : 'Done by Plux') : it.state === 'undone' ? 'You undid it' : it.state === 'settled' ? (it.said ?? 'Settled') : '')

/** One change, an object with its one action: Accept or Undo sits right under its words. */
function Row({ it }: { it: TrayItem }) {
  const word = stateWord(it)
  return (
    <ActRow icon={ICON[it.kind]} tint={it.state === 'waiting' ? 'var(--brand-amber)' : undefined} dim={it.state === 'undone' || it.state === 'settled'} title={<><span className="sr-only">{KIND_WORD[it.kind]}: </span>{it.title}</>} meta={[word, it.why].filter(Boolean).join(' · ') || undefined}>
      {it.state === 'waiting' && (
        <>
          <button type="button" className="pill small accent" onClick={() => trayAccept(it)}>
            Accept
          </button>
          <button type="button" className="pill small ghosted" onClick={() => trayDecline(it)}>
            Not this
          </button>
        </>
      )}
      {it.state === 'done' && (
        <button type="button" className="pill small ghosted" onClick={() => trayUndo(it)}>
          <Icon name="undo" size={14} /> Undo
        </button>
      )}
      {it.state === 'undone' && it.kind === 'plan' && (
        <button type="button" className="pill small ghosted" onClick={() => trayRedo(it)}>
          Put back
        </button>
      )}
    </ActRow>
  )
}

export default function ChangesTray({ look = 'sheet', onClose }: { look?: TrayLook; onClose: () => void }) {
  const items = useItems()
  const waiting = items.filter((x) => x.state === 'waiting')
  const rest = items.filter((x) => x.state !== 'waiting')
  const head = useRef<HTMLHeadingElement>(null)
  /* Focus lands on the heading so a screen reader hears what opened; Esc closes it (NAV-06). */
  useEffect(() => {
    head.current?.focus()
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  const wait = waiting.length
  return (
    <section className={cx('fa-tray ui-raised', `fa-tray--${look}`)} role="dialog" aria-labelledby="fa-tray-h" data-dock-keep>
      <header className="fa-tray-head">
        <div>
          <h2 id="fa-tray-h" ref={head} tabIndex={-1}>
            Today’s changes
          </h2>
          <small>{items.length === 0 ? 'Nothing yet' : wait ? `${wait} waiting for you · ${items.length} in all` : `${items.length} today, all settled`}</small>
        </div>
        <button className="mv-x" aria-label="Close the changes" onClick={onClose}>
          <Icon name="close" size={16} />
        </button>
      </header>
      {items.length === 0 ? (
        <EmptyState scene="clear" size="inline">Nothing changed today. Anything Plux moves shows up here, with Undo.</EmptyState>
      ) : (
        <div className="fa-tray-list">
          {waiting.length > 0 && (
            <RowGroup label="Waiting for you" note={waiting.length}>
              {waiting.map((it) => (
                <Row key={it.id} it={it} />
              ))}
            </RowGroup>
          )}
          {rest.length > 0 && (
            <RowGroup label="Done today" note={rest.length}>
              {rest.map((it) => (
                <Row key={it.id} it={it} />
              ))}
            </RowGroup>
          )}
        </div>
      )}
    </section>
  )
}

/** The dev-only picker for the tray's directions (prototype skill's PICKER.md, verbatim chrome). Number keys belong to
 *  the places (NAV-06), so the picker takes ← and → instead. */
export function TrayPicker({ v, setV, onReplay }: { v: number; setV: (n: number) => void; onReplay: () => void }) {
  const names = ['Sheet', 'Ledger']
  const nav = useRef<HTMLElement>(null)
  const hl = useRef<HTMLSpanElement>(null)
  const [ready, setReady] = useState(false)
  useEffect(() => {
    const el = nav.current?.querySelectorAll<HTMLButtonElement>('.proto-picker-item:not(.proto-picker-replay)')[v]
    if (el && hl.current) {
      hl.current.style.width = `${el.offsetWidth}px`
      hl.current.style.transform = `translateX(${el.offsetLeft}px)`
    }
    if (!ready) requestAnimationFrame(() => requestAnimationFrame(() => setReady(true)))
  }, [v, ready])
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable || e.metaKey || e.ctrlKey || e.altKey) return
      if (e.key === 'ArrowRight') setV((v + 1) % names.length)
      else if (e.key === 'ArrowLeft') setV((v - 1 + names.length) % names.length)
      else if (e.key === 'r' || e.key === 'R') onReplay()
    }
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  })
  return (
    <nav ref={nav} className="proto-picker" data-position="top" data-ready={ready ? '' : undefined} aria-label="Prototype variants">
      <span ref={hl} className="proto-picker-highlight" aria-hidden="true" />
      {names.map((n, i) => (
        <button key={n} className="proto-picker-item" data-active={i === v ? '' : undefined} aria-current={i === v ? 'true' : undefined} onClick={() => setV(i)}>
          {n}
        </button>
      ))}
      <span className="proto-picker-divider" aria-hidden="true" />
      <button className="proto-picker-item proto-picker-replay" aria-label="Replay animation (R)" onClick={onReplay}>
        ↻
      </button>
    </nav>
  )
}

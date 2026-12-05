/**
 * The lesson from above: every chapter as one row with its title, a line about it, its time and a small picture of its board.
 * Nothing here changes size while it scrolls. A click steps into a chapter; a click on the empty board goes back.
 */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import Icon from './Icon'
import { cx } from './cx'
import { CHAPTERS, EDGES, LADDER, NEW_EDGE, NEW_NODE, NODES, PATH_TO_NEW, SLOTS, edgePath, wobble } from './lesson'

/* What each chapter's board holds when it ends. */
const SCENES = [
  { tree: false, h: 0 },
  { tree: true, h: 272 },
  { tree: true, h: 272, rule: true },
  { tree: true, h: 372, ask: true },
  { tree: false, h: 0 },
  { tree: true, h: 372, placed: true },
  { tree: false, h: 0 }
] as { tree: boolean; h: number; rule?: boolean; ask?: boolean; placed?: boolean }[]
const ink = (n: { x: number; y: number }, i: number) => wobble(n.x, n.y, 30, i + 2)

export default function Chapters({
  at,
  reached,
  limit,
  done,
  swallow,
  onPick,
  onClose,
  list = CHAPTERS,
  thumb,
  openable
}: {
  /* the chapter the lesson is on, the furthest one taught, and the furthest one that may be opened */
  at: number
  reached: number
  limit: number
  /* the whole lesson is finished */
  done?: boolean
  /* opened by a scroll: the rest of that same scroll should not carry the list away */
  swallow?: boolean
  onPick: (i: number) => void
  onClose: () => void
  /** A lesson of its own (the Board's generated ones): its chapters, a picture of each one's board, and which may be
      opened. Left out, it is the hand-made search-tree lesson. */
  list?: readonly { t: string; d: string; mins: number }[]
  thumb?: (i: number) => ReactNode
  openable?: (i: number) => boolean
}) {
  const box = useRef<HTMLOListElement>(null)
  const rows = useRef<(HTMLLIElement | null)[]>([])
  const [going, setGoing] = useState(-1)
  const [still] = useState(() => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)

  const total = list.reduce((s, c) => s + c.mins, 0)
  const left = done ? 0 : list.slice(at).reduce((s, c) => s + c.mins, 0)
  const canOpen = (i: number) => (openable ? openable(i) : done || i <= limit)
  const state = (i: number) => (!canOpen(i) ? 'locked' : done || i < at ? 'done' : i === at ? 'now' : 'open')
  const word = (i: number) => ({ locked: 'Answer the question first', done: 'Done', now: 'You’re here', open: 'Up next' })[state(i)]
  const go = (i: number) => (state(i) === 'now' ? 'Carry on' : state(i) === 'done' ? 'Go over it' : 'Start here')

  /* A scroll that opened this view keeps coasting for a second. That tail is dropped, so the list lands still on the chapter you were in. */
  const eat = useRef({ eating: !!swallow, ateAt: 0 })
  useEffect(() => {
    const el = box.current
    if (!el) return
    const onWheel = (e: WheelEvent) => {
      const m = eat.current
      if (!m.eating) return
      if (e.timeStamp - m.ateAt > 180) {
        m.eating = false
        return
      }
      m.ateAt = e.timeStamp
      e.preventDefault()
    }
    // Not passive, so the coasting tail can be cancelled.
    el.addEventListener('wheel', onWheel, { passive: false })
    return () => el.removeEventListener('wheel', onWheel)
  }, [])

  function pick(i: number) {
    if (!canOpen(i) || going >= 0) return
    setGoing(i)
    window.setTimeout(() => onPick(i), still ? 0 : 180)
  }
  function onBack(e: React.MouseEvent) {
    if (going < 0 && !(e.target as Element).closest('.ch-card')) onClose()
  }

  const live = useRef({ at, canOpen, n: list.length })
  live.current = { at, canOpen, n: list.length }
  useEffect(() => {
    eat.current.ateAt = performance.now()
    const el = box.current
    const row = rows.current[at]
    if (el && row) el.scrollTop += row.getBoundingClientRect().top - el.getBoundingClientRect().top - (el.clientHeight - row.offsetHeight) / 2
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
      e.preventDefault()
      const list = rows.current
      const on = list.findIndex((r) => r?.contains(document.activeElement))
      const from = on < 0 ? live.current.at : on
      const step = e.key === 'ArrowDown' ? 1 : -1
      let to = from + (on < 0 ? 0 : step)
      while (to >= 0 && to < live.current.n && !live.current.canOpen(to)) to += step
      const btn = list[to]?.querySelector('button')
      btn?.focus({ preventScroll: true })
      btn?.scrollIntoView({ block: 'nearest', behavior: still ? 'auto' : 'smooth' })
    }
    window.addEventListener('keydown', onKey)
    if (!swallow) requestAnimationFrame(() => rows.current[at]?.querySelector('button')?.focus({ preventScroll: true }))
    return () => window.removeEventListener('keydown', onKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <section className={cx('chapters', { leaving: going >= 0 })} aria-label="Chapters" onClick={onBack}>
      <p className="ch-cap">
        <b>{list.length} chapters</b>
        <i />
        {total} min
        <i />
        {left ? <>{left} min left</> : <>all done</>}
        <small>Planned from your goal</small>
      </p>

      <ol ref={box} className="ch-scroll">
        {list.map((c, i) => {
          const sc = SCENES[i] ?? SCENES[0]!
          return (
            <li
              key={c.t}
              ref={(el) => {
                rows.current[i] = el
              }}
              className={cx('ch', state(i), { going: i === going })}
              style={{ '--i': Math.abs(i - at) } as CSSProperties}
            >
              <button
                className="ch-card"
                disabled={!canOpen(i)}
                aria-current={i === at ? 'step' : undefined}
                aria-label={`Chapter ${i + 1}: ${c.t}. ${c.mins} minutes. ${word(i)}.`}
                onClick={(e) => {
                  e.stopPropagation()
                  pick(i)
                }}
              >
                <span className="ch-n">{state(i) === 'done' ? <Icon name="check" bold size={18} /> : state(i) === 'locked' ? <Icon name="lock" size={18} /> : i + 1}</span>

                <span className="ch-copy">
                  <b>{c.t}</b>
                  <small>{c.d}</small>
                  <span className="ch-meta">
                    <em>{word(i)}</em>
                    <i />
                    {c.mins} min
                  </span>
                </span>

                <span className="ch-thumb" aria-hidden="true">
                  <span className="ch-board">
                    {thumb ? thumb(i) : <>
                    {i === 0 && (
                      <span className="snap-words">
                        <small>Today’s focus</small>
                        <strong>
                          <mark>Where does a new key go?</mark>
                        </strong>
                      </span>
                    )}

                    {sc.tree && (
                      <svg className="tree snap" viewBox={`0 0 640 ${sc.h}`}>
                        {EDGES.map((e) => (
                          <path key={e.key} className={cx('ink', { lit: sc.placed && PATH_TO_NEW.includes(e.key) })} d={edgePath(e.from, e.to)} />
                        ))}
                        {NODES.map((n, k) => (
                          <g key={n.id}>
                            <path className={cx('ink node', { lit: sc.placed && PATH_TO_NEW.includes(n.id) })} d={ink(n, k)} />
                            <text x={n.x} y={n.y + 9}>
                              {n.label}
                            </text>
                          </g>
                        ))}
                        {sc.ask && (
                          <>
                            <g className="key">
                              <path className="ghostline" d={wobble(566, 56, 30, 11)} />
                              <text x="566" y="65">
                                7
                              </text>
                              <text className="note" x="566" y="112">
                                new key
                              </text>
                            </g>
                            {SLOTS.map((s) => (
                              <g key={s.id} className="snap-slot">
                                <path className="ghostline" d={edgePath(s.parent, s.id, s)} />
                                <circle cx={s.x} cy={s.y} r="26" />
                                <text x={s.x} y={s.y + 7}>
                                  ?
                                </text>
                              </g>
                            ))}
                          </>
                        )}
                        {sc.placed && (
                          <g className="proven">
                            <path className="ink lit" d={edgePath(NEW_EDGE.from, NEW_EDGE.to)} />
                            <path className="ink node lit" d={ink(NEW_NODE, 8)} />
                            <text x={NEW_NODE.x} y={NEW_NODE.y + 9}>
                              7
                            </text>
                          </g>
                        )}
                      </svg>
                    )}
                    {sc.rule && (
                      <span className="snap-rule">
                        Smaller goes <mark>left</mark>. Bigger goes <mark>right</mark>.
                      </span>
                    )}

                    {i === 4 && (
                      <span className="snap-rungs">
                        {LADDER.map((r) => (
                          <span key={r.against} className={cx('rung', { done: reached > 4 })}>
                            <span>7 vs {r.against}</span>
                            <i>→</i>
                            {reached > 4 ? <b>{r.answer}</b> : <b className="blank">______</b>}
                          </span>
                        ))}
                      </span>
                    )}

                    {i === 6 && (
                      <span className="snap-words">
                        <small>In your own words</small>
                        <strong>Say the rule back in one line.</strong>
                        <i className="snap-line" />
                      </span>
                    )}
                    </>}
                  </span>
                  {canOpen(i) && (
                    <span className="ch-go">
                      {go(i)} <Icon name="arrow" size={14} />
                    </span>
                  )}
                </span>
              </button>
            </li>
          )
        })}
      </ol>

      <p className="ch-hint glass" aria-hidden="true">
        Pick a chapter to step in <kbd>Esc</kbd> to go back
      </p>
    </section>
  )
}

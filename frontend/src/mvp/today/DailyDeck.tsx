/**
 * The Daily Deck on /mvp (#today/deck; DLY-01 to DLY-07, R-031, R-032): 3 to 5 cards, about 5 minutes, one at a time.
 * Drag the top card right to take it on, left to leave it for later (or the two buttons, or the arrow keys). A recall
 * card turns over to its question only on that gesture; after the answer the student taps how sure they were, then
 * sees what it did. Only a right answer holds a review (R-032). The empty deck is a finished state, not a blank page.
 * Drag after the saved stretch-tab ref's rule: the card follows the finger 1:1, and lets go with its own velocity.
 */
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent as RPointerEvent } from 'react'
import Dim from '@/base/Dim'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { activeSkills } from '@/base/journey'
import { useTrack } from '@/base/store'
import { feel } from '@/base/theme'
import { phaseOn } from '../calendar'
import { log } from '../log'
import { KIND_WORD, YES_WORD, afterAnswer, type DeckCard } from './rules'
import { deckToday, record, today } from './store'

const SURE = ['Sure', 'Think so', 'Guessing'] as const
const ART: Record<DeckCard['kind'], string> = { recall: 'loop', teach: 'pencil', insider: 'book', outside: 'bus', quest: 'flame', puzzle: 'query' }
const THROW = 110 // px past which a release throws the card
const FLICK = 0.55 // px/ms: a quick flick throws it from anywhere
const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches

export default function DailyDeck() {
  useTrack(today, log)
  const deck = deckToday()
  const settled = (c: DeckCard) => !!today.said[c.id] || !!today.wrote[c.id] || today.later.includes(c.id) || done.includes(c.id)
  const [done, setDone] = useState<string[]>([])
  const left = deck.filter((c) => !settled(c))
  const top = left[0]
  const total = deck.length
  const quiet = phaseOn(log.today) === 'exam'

  /* What the top card is doing: face up, turned to its question, or thrown */
  const [turned, setTurned] = useState(false)
  const [throwing, setThrowing] = useState<'' | 'yes' | 'later'>('')
  const el = useRef<HTMLDivElement>(null)

  const turns = (c: DeckCard) => c.kind === 'recall' || c.kind === 'teach' || (c.kind === 'outside' && !!c.q)
  function finish(c: DeckCard, how: 'yes' | 'later') {
    setThrowing(how)
    /* the throw carries on from wherever the finger let go: same direction, a little more turn */
    const n = el.current
    if (n && !reduce()) {
      n.style.transition = 'transform 240ms var(--ease-out-strong), opacity 240ms ease'
      n.style.transform = `translateX(${how === 'yes' ? 125 : -125}%) rotate(${how === 'yes' ? 14 : -14}deg)`
      n.style.opacity = '0'
    }
    const go = () => {
      if (how === 'later') today.later.push(c.id)
      else setDone((d) => [...d, c.id])
      setThrowing('')
      setTurned(false)
    }
    if (reduce()) go()
    else window.setTimeout(go, 240)
  }
  function yes(c: DeckCard) {
    if (turns(c)) {
      setTurned(true)
      feel('asking')
    } else {
      if (c.kind === 'quest') feel('deadline')
      else feel('right')
      finish(c, 'yes')
    }
  }
  function later(c: DeckCard) {
    feel('listening')
    finish(c, 'later')
  }

  /* Arrow keys: → takes it on, ← leaves it for later. Only while the card is face up. */
  const keyRef = useRef<(e: KeyboardEvent) => void>(() => {})
  keyRef.current = (e) => {
    if (!top || turned || throwing || (e.target as HTMLElement).closest('input, textarea')) return
    if (e.key === 'ArrowRight') (e.preventDefault(), yes(top))
    if (e.key === 'ArrowLeft') (e.preventDefault(), later(top))
  }
  useEffect(() => {
    const k = (e: KeyboardEvent) => keyRef.current(e)
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [])

  /* Drag: transform only, written straight to the element; React only hears about the release. */
  const drag = useRef<{ x0: number; t0: number; x: number; v: number; id: number } | null>(null)
  function down(e: RPointerEvent<HTMLDivElement>) {
    if (turned || throwing || e.button !== 0 || (e.target as HTMLElement).closest('button, a, textarea, input')) return
    e.currentTarget.setPointerCapture(e.pointerId)
    drag.current = { x0: e.clientX, t0: performance.now(), x: 0, v: 0, id: e.pointerId }
    el.current?.classList.add('dragging')
  }
  function move(e: RPointerEvent<HTMLDivElement>) {
    const d = drag.current
    if (!d || d.id !== e.pointerId) return
    const now = performance.now()
    const x = e.clientX - d.x0
    d.v = (x - d.x) / Math.max(1, now - d.t0)
    d.x = x
    d.t0 = now
    const n = el.current
    if (!n) return
    n.style.transform = reduce() ? '' : `translateX(${x}px) rotate(${x / 22}deg)`
    n.dataset.lean = x > 40 ? 'yes' : x < -40 ? 'later' : ''
  }
  function up(e: RPointerEvent<HTMLDivElement>) {
    const d = drag.current
    if (!d || d.id !== e.pointerId || !top) return
    drag.current = null
    const n = el.current
    n?.classList.remove('dragging')
    if (n) n.dataset.lean = ''
    const fling = Math.abs(d.v) > FLICK && Math.abs(d.x) > 24
    const go = d.x > THROW || (fling && d.v > 0) ? 'yes' : d.x < -THROW || (fling && d.v < 0) ? 'later' : ''
    /* a card that turns over springs back to the middle first; a kept or later card flies on */
    if (n && (!go || (go === 'yes' && turns(top)))) n.style.transform = ''
    if (go === 'yes') yes(top)
    else if (go === 'later') later(top)
  }

  const held = deck.filter((c) => today.said[c.id]?.right).length
  const later_ = deck.filter((c) => today.later.includes(c.id)).length

  return (
    <section className={cx('dd', { quiet })} aria-label="Daily deck" data-req="DLY-01">
      <header className="dd-head">
        <p className="dd-count" aria-live="polite">
          {top ? `${total - left.length + 1} of ${total}` : `${total} of ${total}`}
          {quiet && <span> · Exam week: recall only</span>}
        </p>
        <span className="dd-pips" aria-hidden="true">
          {deck.map((c) => (
            <i key={c.id} data-on={settled(c) || undefined} data-now={c === top || undefined} />
          ))}
        </span>
      </header>

      {top ? (
        <div className="dd-stage">
          {/* the next two cards, edges only: the deck has thickness, not a list */}
          {left.slice(1, 3).map((c, i) => (
            <div key={c.id} className="dd-under" style={{ '--d': i + 1 } as CSSProperties} aria-hidden="true" />
          ))}
          <div
            key={top.id}
            ref={el}
            className={cx('dd-card', `k-${top.kind}`, { turned, [`thrown-${throwing}`]: !!throwing })}
            onPointerDown={down}
            onPointerMove={move}
            onPointerUp={up}
            onPointerCancel={up}
            role="group"
            aria-roledescription="card"
            aria-label={`${KIND_WORD[top.kind]}: ${top.title}`}
          >
            {turned ? <Back card={top} onDone={() => finish(top, 'yes')} /> : <Front card={top} />}
            {!turned && (
              <footer className="dd-acts">
                <button type="button" className="dd-later" onClick={() => later(top)} aria-keyshortcuts="ArrowLeft">
                  <Icon name="arrow" size={15} style={{ transform: 'rotate(180deg)' }} /> Later
                </button>
                <button type="button" className="dd-yes" onClick={() => yes(top)} aria-keyshortcuts="ArrowRight">
                  {YES_WORD[top.kind]} <Icon name="arrow" size={15} />
                </button>
              </footer>
            )}
            <span className="dd-lean yes" aria-hidden="true">
              {YES_WORD[top.kind]}
            </span>
            <span className="dd-lean later" aria-hidden="true">
              Later
            </span>
          </div>
        </div>
      ) : (
        <Finished total={total} held={held} later={later_} />
      )}
      {top && !turned && <p className="dd-hint">Drag right to take it on, left for later. Or use the arrow keys.</p>}
    </section>
  )
}

function Front({ card }: { card: DeckCard }) {
  return (
    <div className="dd-front">
      <p className="dd-kind">
        <span className="dd-art">
          <Dim name={ART[card.kind]} size={26} />
        </span>
        {KIND_WORD[card.kind]}
        {card.kind !== 'recall' && <i> · {card.cardT}</i>}
      </p>
      <h2 className="dd-title">{card.kind === 'recall' ? card.cardT : card.title}</h2>
      {card.kind === 'recall' && <p className="dd-body">One quick question. A right answer keeps the card.</p>}
      {card.body && <p className="dd-body">{card.body}</p>}
      {card.due && <p className="dd-due">Due {card.due}</p>}
      {card.source && <p className="dd-src">From: {card.source}</p>}
    </div>
  )
}

/** The turned side: a question (recall, return check) or two lines to write (teach-back). */
function Back({ card, onDone }: { card: DeckCard; onDone: () => void }) {
  const [pick, setPick] = useState('')
  const [sure, setSure] = useState('')
  const [text, setText] = useState('')
  if (card.kind === 'teach')
    return (
      <form
        className="dd-back"
        onSubmit={(e) => {
          e.preventDefault()
          today.wrote[card.id] = text.trim()
          feel('saved')
          onDone()
        }}
      >
        <p className="dd-kind">Teach it back · {card.cardT}</p>
        <label className="dd-ask" htmlFor={`tb-${card.id}`}>
          Explain {card.cardT.toLowerCase()} to a junior, in two lines.
        </label>
        <textarea id={`tb-${card.id}`} className="dd-text" rows={3} value={text} onChange={(e) => setText(e.target.value)} autoFocus placeholder="It’s like…" />
        <footer className="dd-back-foot">
          <small>{text.trim().length < 20 ? 'A sentence or two is enough.' : 'Saved to your notes. No mark on this one.'}</small>
          <button type="submit" className="dd-yes" disabled={text.trim().length < 20}>
            Save
          </button>
        </footer>
      </form>
    )
  const q = card.q!
  const right = pick === q.right
  const proof = activeSkills().find((s) => s.id === card.card)?.proof ?? 'practising'
  const shown = !!pick && !!sure
  function choose(s: string) {
    setSure(s)
    record(card, { pick, right, sure: s })
    feel(right ? (s === 'Guessing' ? 'sheepish' : 'right') : 'notYet')
  }
  return (
    <div className="dd-back">
      <p className="dd-kind">
        {card.kind === 'outside' ? 'One question on it' : KIND_WORD[card.kind]} · {card.cardT}
      </p>
      <h2 className="dd-ask">{q.ask}</h2>
      <div className="dd-opts" role="group" aria-label="Answers">
        {q.options.map((o) => (
          <button key={o} type="button" className={cx('dd-opt', { on: pick === o, right: shown && o === q.right, off: shown && o !== pick && o !== q.right })} disabled={shown} onClick={() => !sure && setPick(o)}>
            {o}
          </button>
        ))}
      </div>
      <div className="dd-sure" aria-live="polite">
        {pick && !sure && (
          <div className="dd-sure-row" role="group" aria-label="How sure are you?">
            <span>How sure?</span>
            {SURE.map((s) => (
              <button key={s} type="button" className="dd-chip" onClick={() => choose(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
        {shown && (
          <div className="dd-said">
            <p>{right ? (proof === 'fading' && afterAnswer(proof, true).proof === 'proven' ? `Held. ${card.cardT} stays proven.` : 'Right. That counts for this week.') : `Not quite: ${q.right}. ${card.cardT} stays as it was.`}</p>
            <button type="button" className="dd-yes" onClick={onDone} autoFocus>
              Next card
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

/** DLY: the finished deck. The day's facts, a way back, and nothing to scroll. */
function Finished({ total, held, later }: { total: number; held: number; later: number }) {
  useEffect(() => {
    feel('proven')
  }, [])
  return (
    <div className="dd-done" role="status">
      <span className="dd-box" aria-hidden="true">
        <i />
        <i />
        <i />
      </span>
      <h2>Deck done.</h2>
      <p>
        {total} cards{held ? `, ${held} held` : ''}
        {later ? `, ${later} for later` : ''}. A new deck tomorrow.
      </p>
      <a className="pill accent dd-home" href="#today">
        Back to Today
      </a>
    </div>
  )
}

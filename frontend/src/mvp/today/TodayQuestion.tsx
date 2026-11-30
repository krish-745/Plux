/**
 * The first screen is a question (LOOP-28, R-197): the deck's first recall card, already loaded. Answer it or tap Not
 * now. No score shows; one plain line says what the answer did, then the next step takes the stage (HomeScreen).
 * On a comeback it is the warm-up (CMB-03). Keys 1 to 3 answer, N is Not now.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import { activeSkills } from '@/base/journey'
import { feel } from '@/base/theme'
import { useTrack } from '@/base/store'
import { KIND_WORD, afterAnswer, type DeckCard } from './rules'
import { record, today } from './store'

export default function TodayQuestion({ card, lead, onSettle }: { card: DeckCard; lead?: string; onSettle: () => void }) {
  useTrack(today)
  const q = card.q!
  const said = today.said[card.id]
  const [picked, setPicked] = useState(said?.pick ?? '')
  const proof = activeSkills().find((s) => s.id === card.card)?.proof ?? 'practising'
  const pickRef = useRef<(o: string, el?: Element | null) => void>(() => {})
  pickRef.current = (o, el) => {
    if (picked) return
    const right = o === q.right
    setPicked(o)
    record(card, { pick: o, right })
    feel(right ? 'right' : 'notYet', el ?? undefined)
  }
  const later = () => {
    if (!today.later.includes(card.id)) today.later.push(card.id)
    onSettle()
  }
  const laterRef = useRef(later)
  laterRef.current = later
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || (e.target as HTMLElement).closest('input, textarea, [contenteditable]')) return
      const n = Number(e.key)
      if (n && n <= q.options.length) {
        e.preventDefault()
        pickRef.current(q.options[n - 1]!, document.querySelector(`.tq [data-opt="${n}"]`))
      } else if (e.key === 'n' || e.key === 'N') laterRef.current()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [q])

  const right = picked === q.right
  /* R-032: only a right answer holds a review; a wrong one leaves the card as it was */
  const held = right && proof === 'fading' && afterAnswer(proof, true).proof === 'proven'
  const outcome = !picked ? '' : held ? `Held. ${card.cardT} stays proven.` : right ? 'Right. That counts for this week.' : `Not quite: ${q.right}. ${card.cardT} stays in your deck.`

  return (
    <article className={cx('tq', { answered: !!picked })} aria-labelledby="tq-ask">
      <header className="tq-head">
        <span className="tq-kind">
          {lead ?? KIND_WORD[card.kind]} <i aria-hidden="true">·</i> {card.cardT}
        </span>
        {!picked && (
          <button type="button" className="tq-later" onClick={later} aria-keyshortcuts="N">
            Not now
          </button>
        )}
      </header>
      <h2 id="tq-ask" className="tq-ask">
        {q.ask}
      </h2>
      <div className="tq-opts" role="group" aria-label="Answers">
        {q.options.map((o, i) => (
          <button
            key={o}
            type="button"
            data-opt={i + 1}
            className={cx('tq-opt', { on: picked === o, right: !!picked && o === q.right, off: !!picked && picked !== o && o !== q.right })}
            style={{ '--i': i } as CSSProperties}
            disabled={!!picked}
            aria-keyshortcuts={String(i + 1)}
            onClick={(e) => pickRef.current(o, e.currentTarget)}
          >
            <kbd aria-hidden="true">{i + 1}</kbd>
            {o}
          </button>
        ))}
      </div>
      <div className="tq-foot" aria-live="polite">
        {picked && (
          <>
            <p className={cx('tq-said', { right })}>{outcome}</p>
            <button type="button" className="tq-next" onClick={onSettle} autoFocus>
              Next
            </button>
          </>
        )}
      </div>
    </article>
  )
}

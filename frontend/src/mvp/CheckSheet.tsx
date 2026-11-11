/**
 * A short check in a sheet: the test-out on "I know this" (CARD-12, YOU-04) and the two-minute check when an outside
 * step comes back (OUT-04). One question at a time, the student answers before anything is revealed, code marks it.
 */
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import type { Question } from './checks'

export default function CheckSheet({ title, lead, questions, onDone, onClose }: { title: string; lead: string; questions: Question[]; onDone: (right: number) => void; onClose: () => void }) {
  const [at, setAt] = useState(0)
  const [picked, setPicked] = useState<number | null>(null)
  const [right, setRight] = useState(0)
  const done = at >= questions.length
  const q = questions[at]

  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [onClose])

  function pick(i: number) {
    if (picked !== null || !q) return
    setPicked(i)
    if (i === q.right) setRight((r) => r + 1)
  }
  function next() {
    setPicked(null)
    setAt((a) => a + 1)
    if (at + 1 >= questions.length) onDone(right)
  }
  const all = right === questions.length

  return (
    <div className="mv-scrim" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="flag mv-sheet" role="dialog" aria-modal="true" aria-label={title}>
        <header>
          <small>{done ? 'Result' : `Question ${at + 1} of ${questions.length} · ${q!.level}`}</small>
          <button className="mv-x" aria-label="Close" onClick={onClose}>
            <Icon name="close" size={18} />
          </button>
        </header>
        {done ? (
          <>
            <h3>{all ? `${right} of ${questions.length}. That’s proof.` : `${right} of ${questions.length}. Not yet.`}</h3>
            <p className="muted">{all ? 'Strong evidence, so the card is yours and I’ve taken its lessons out of your plan.' : 'Nothing is lost. The card stays in your plan and starts where you slipped.'}</p>
            <button className="pill accent block" onClick={onClose}>
              {all ? 'Done' : 'Back to my plan'}
            </button>
          </>
        ) : (
          <>
            <h3>{at === 0 ? title : q!.q}</h3>
            {at === 0 && <p className="muted">{lead}</p>}
            {at === 0 && <p className="mv-q">{q!.q}</p>}
            <div className="mv-opts" role="group" aria-label="Answers">
              {q!.options.map((o, i) => (
                <button key={o} className={cx('mv-opt', { right: picked !== null && i === q!.right, wrong: picked === i && i !== q!.right })} disabled={picked !== null} onClick={() => pick(i)}>
                  <span>{o}</span>
                  {picked !== null && i === q!.right && <Icon name="check" size={18} />}
                </button>
              ))}
            </div>
            {picked !== null && (
              <button className="pill accent block fade-up" onClick={next}>
                {at + 1 < questions.length ? 'Next question' : 'See the result'}
              </button>
            )}
          </>
        )}
      </section>
    </div>
  )
}

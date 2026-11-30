/**
 * The first screen after hello on /mvp (LOOP-23, R-021, R-197): "What could you teach a junior right now?", then three
 * questions on that topic, then the card it earned, face down until the student turns it over (taste: a reveal waits
 * for the gesture). "Nothing yet" is a real answer: one idea in under a minute and one question on it.
 * No score shows mid-way and nothing is marked right or wrong until the card turns (mistakes cost nothing mid-session).
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Dim from '@/base/Dim'
import { cx } from '@/base/cx'
import type { MoodId } from '@/base/moods'
import { MICRO, TOPICS, outcomeOf, took, type Answer, type Outcome, type Q, type Topic } from './bank'
import Options from './Options'
import './onboarding.css'

export interface Taught { topic: Topic | null; t: string; card?: string; outcome: Outcome; ms: number }
type Phase = 'pick' | 'test' | 'lesson' | 'card'

export default function TeachJunior({ onDone, feel, look }: { onDone: (r: Taught) => void; feel: (m: MoodId) => void; look: (el: Element) => void }) {
  const [phase, setPhase] = useState<Phase>('pick')
  const [topic, setTopic] = useState<Topic | null>(null)
  const [answers, setAnswers] = useState<Answer[]>([])
  const [turned, setTurned] = useState(false)
  const t0 = useRef(0)
  const [ms, setMs] = useState(0)
  useEffect(() => {
    t0.current = performance.now()
  }, [])

  const qs: Q[] = topic ? topic.qs : [MICRO.q]
  const q = qs[answers.length]
  const outcome = outcomeOf(answers)
  const name = topic?.t ?? MICRO.t

  function pick(tp: Topic, el: Element) {
    setTopic(tp)
    setPhase('test')
    look(el)
    feel('asking')
  }
  function nothing() {
    setTopic(null)
    setPhase('lesson')
    feel('listening')
  }
  function answer(pick: string) {
    if (!q) return
    const next = [...answers, { q, pick }]
    setAnswers(next)
    if (next.length >= qs.length) {
      setMs(performance.now() - t0.current)
      setPhase('card')
      feel('almost')
    }
  }
  function turn() {
    if (turned) return
    setTurned(true)
    const o = outcomeOf(answers)
    feel(o.word === 'Proven' ? 'proven' : o.word === 'In progress' ? 'right' : 'sheepish')
    onDone({ topic, t: name, card: topic ? topic.card : MICRO.topic, outcome: o, ms })
  }

  if (phase === 'pick')
    return (
      <div className="tj">
        <header className="tj-head">
          <h1>What could you teach a junior right now?</h1>
          <p className="sub">Pick one. Three quick questions, and it can count as proven.</p>
        </header>
        <div className="tj-topics" role="group" aria-label="Topics">
          {TOPICS.map((tp, i) => (
            <button key={tp.id} type="button" className="pick tj-topic" style={{ '--i': i } as CSSProperties} onClick={(e) => pick(tp, e.currentTarget)}>
              <Dim name={tp.art} size={40} />
              <b>{tp.t}</b>
            </button>
          ))}
        </div>
        <button type="button" className="tj-nothing" onClick={nothing}>
          Nothing yet <small>Learn one thing in a minute</small>
        </button>
      </div>
    )

  if (phase === 'card')
    return (
      <div className="tj tj-done">
        <TurnCard turned={turned} onTurn={turn} name={name} art={topic?.art ?? 'stack'} outcome={outcome} time={took(ms)} />
        <p className={cx('tj-after', { on: turned })} aria-live="polite">
          {turned ? afterLine(outcome, name, took(ms)) : ''}
        </p>
      </div>
    )

  return (
    <div className="tj">
      <header className="tj-head">
        {phase === 'lesson' ? (
          <>
            <h1>{MICRO.t}, in one minute</h1>
            <div className="tj-lesson">
              <ol className="tj-cells" aria-label={`a = [${MICRO.cells.join(', ')}]`}>
                {MICRO.cells.map((c, i) => (
                  <li key={i} style={{ '--i': i } as CSSProperties}>
                    <b>{c}</b>
                    <small>a[{i}]</small>
                  </li>
                ))}
              </ol>
              <p>
                {MICRO.idea} {MICRO.rule}
              </p>
            </div>
          </>
        ) : (
          <Pips n={qs.length} at={answers.length} label={name} />
        )}
      </header>
      {q && <Options key={q.ask} q={q} onPick={answer} look={look} lead={phase === 'lesson' ? 'Now you try.' : undefined} />}
    </div>
  )
}

function afterLine(o: Outcome, name: string, time: string) {
  if (o.word === 'Proven') return `Your first proof, in ${time}. ${name} is yours.`
  if (o.word === 'In progress') return `First evidence, in ${time}. Pass it again, alone, to prove it.`
  return `Nothing lost. We’ll start ${name} from the top.`
}

/** "1 of 3": filled pips and a word, no score. Pips fill as answers land, never coloured by right or wrong. */
export function Pips({ n, at, label }: { n: number; at: number; label: string }) {
  return (
    <p className="tj-pips" aria-label={`${label}, question ${Math.min(at + 1, n)} of ${n}`}>
      <span className="tj-pip-row" aria-hidden="true">
        {Array.from({ length: n }, (_, i) => (
          <i key={i} data-on={i < at || undefined} data-now={i === at || undefined} />
        ))}
      </span>
      <span aria-hidden="true">
        {label} · {Math.min(at + 1, n)} of {n}
      </span>
    </p>
  )
}

/** The card it earned. Face down, it says what it is; the student turns it. Reduced motion cross-fades the faces. */
function TurnCard({ turned, onTurn, name, art, outcome, time }: { turned: boolean; onTurn: () => void; name: string; art: string; outcome: Outcome; time: string }) {
  const tone = outcome.word === 'Proven' ? 'proven' : outcome.word === 'In progress' ? 'going' : 'new'
  return (
    <button type="button" className={cx('tj-card', tone, { turned })} aria-pressed={turned} aria-label={turned ? `${name}: ${outcome.word}${outcome.level ? `, ${outcome.level}` : ''}. ${outcome.ev}` : `Your ${name} card. Turn it over`} onClick={onTurn}>
      <span className="tj-card-in">
        <span className="tj-face tj-back" aria-hidden="true">
          <span className="tj-weave" />
          <b>{name}</b>
          <small>Turn it over</small>
        </span>
        <span className="tj-face tj-front" aria-hidden="true">
          <span className="tj-art">
            <Dim name={art} size={64} />
          </span>
          <b className="tj-name">{name}</b>
          <span className="tj-word">
            {outcome.word}
            {outcome.level && <i>{outcome.level}</i>}
          </span>
          <small className="tj-ev">{outcome.ev}</small>
          <small className="tj-time">{time}</small>
        </span>
      </span>
    </button>
  )
}

/**
 * Rapid fire on /mvp (LOOP-20, R-020): the goal's highest-weight skills, highest first, 3 to 8 questions. It stops at
 * the first gap once three are answered, since nothing after it can change where week one starts (bank.ts). No score
 * shows: the strip on top fills one cell per answer in one colour. The moment it stops, the gap cell lights and the
 * card week one starts on is dealt. After the saved storage-scanner ref (kshvbgde): a row of glyph cells that scans
 * in place, then one cell picked out.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import SkillCard from '@/base/SkillCard'
import { PERSONAS, type PersonaId } from '@/base/journey'
import { cx } from '@/base/cx'
import type { MoodId } from '@/base/moods'
import { RAPID_MAX, gapOf, rapidDone, rapidFor, took, type Answer } from './bank'
import Options from './Options'
import './onboarding.css'

const skillOf = (id: string) => Object.values(PERSONAS).flatMap((p) => p.branches).flatMap((b) => b.skills).find((x) => x.id === id)

export default function RapidFire({ goal, tested, onDone, feel, look }: { goal: PersonaId; tested?: string; onDone: (a: Answer[]) => void; feel: (m: MoodId) => void; look: (el: Element) => void }) {
  const qs = rapidFor(goal, tested)
  const [answers, setAnswers] = useState<Answer[]>([])
  const done = rapidDone(answers, qs.length)
  const t0 = useRef(0)
  const [ms, setMs] = useState(0)
  useEffect(() => {
    t0.current = performance.now()
  }, [])

  function answer(pick: string) {
    const q = qs[answers.length]
    if (!q || done) return
    const next = [...answers, { q, pick }]
    setAnswers(next)
    if (rapidDone(next, qs.length)) {
      setMs(performance.now() - t0.current)
      feel(gapOf(next) ? 'almost' : 'proven')
      onDone(next)
    }
  }

  const gap = gapOf(answers)
  const gapSkill = gap ? skillOf(gap) : undefined
  const cells = Math.min(qs.length, RAPID_MAX)
  const early = done && answers.length < cells

  return (
    <div className={cx('tj rf', { 'rf-done': done })}>
      <ol className="rf-strip" aria-label={done ? `${answers.length} answered` : `Question ${answers.length + 1}, up to ${cells}`}>
        {Array.from({ length: cells }, (_, i) => {
          const a = answers[i]
          const state = a ? (done && a.q.skill === gap ? 'gap' : 'in') : done ? 'skip' : i === answers.length ? 'now' : 'wait'
          return (
            <li key={i} data-state={state} style={{ '--i': i } as CSSProperties} aria-hidden="true">
              <span>{state === 'gap' ? '!' : state === 'in' ? '#' : state === 'now' ? '_' : '·'}</span>
            </li>
          )
        })}
      </ol>

      {!done ? (
        <>
          <p className="rf-rule">Up to {cells} quick ones. I stop once I know where week one starts.</p>
          {qs[answers.length] && <Options key={answers.length} q={qs[answers.length]!} onPick={answer} look={look} />}
        </>
      ) : (
        <div className="rf-found" aria-live="polite">
          {gapSkill ? (
            <>
              <span className="rf-card">
                <SkillCard skill={gapSkill} proof="new" note="Week one starts here" />
              </span>
              <div className="rf-copy">
                <h1>Found one gap: {gapSkill.t}.</h1>
                <p className="sub">Week one starts there. {answers.length} questions, {took(ms)}.</p>
                {early && <small className="rf-why">I stopped at {answers.length}. More answers wouldn’t move week one.</small>}
              </div>
            </>
          ) : (
            <div className="rf-copy centre">
              <h1>No gaps in {answers.length}.</h1>
              <p className="sub">Week one starts on your next card up. {took(ms)}.</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

/**
 * An outside step (OUT-01…05): something to do away from Funda, named exactly, with a due date. Ticking it records
 * weak evidence ("you said so"). On return a two-minute check turns the tick into proof. A step with nothing to check
 * gets one question instead, and the answer is kept as a memory.
 */
import { GlassCheckbox } from '@/base/glass'
import { useRef, useState } from 'react'
import { cx } from '@/base/cx'
import { journey } from '@/base/journey'
import { useTrack } from '@/base/store'
import { feel } from '@/base/theme'
import CheckSheet from './CheckSheet'
import { TEST_OUT } from './checks'
import { dayLabel, log, provenBy, record } from './log'

export const STEPS = {
  sde: { t: 'Watch MIT 6.006, lecture 5', where: 'Binary search trees, 50 min on MIT OpenCourseWare', due: 1, skill: 'bst', card: 'Search trees' },
  pm: { t: 'Sit in on one user interview', where: 'At the incubator, any slot this week', due: 2, skill: '', card: '' }
}
type Stage = 'todo' | 'ticked' | 'proven' | 'kept'

export default function OutsideStep() {
  useTrack(journey, log)
  const step = STEPS[journey.personaId]
  const [stage, setStage] = useState<Stage>('todo')
  const [checking, setChecking] = useState(false)
  const [note, setNote] = useState('')

  const sub =
    stage === 'todo' ? `${step.where} · due ${dayLabel(log.today + step.due)}`
    : stage === 'ticked' ? (step.skill ? 'Ticked. Not tested yet: a 2-minute check makes it count.' : 'Ticked. What did you learn?')
    : stage === 'proven' ? `Checked. ${step.card} counts as proven now.`
    : 'Kept as a memory. Thanks.'

  const tick = useRef<HTMLSpanElement>(null)
  return (
    <div className={cx('row-card mv-out', stage)} data-req="OUT-01 OUT-02 OUT-03 OUT-04 OUT-05">
      {/* The glass checkbox, as everywhere a box is ticked. A tick stays ticked: the next step is the check below. */}
      <span className="mv-tick" ref={tick}>
        <GlassCheckbox
          size="sm"
          aria-label={`Done: ${step.t}`}
          checked={stage !== 'todo'}
          onChange={(on) => {
            if (!on || stage !== 'todo') return
            setStage('ticked')
            if (tick.current) feel('saved', tick.current)
          }}
        />
      </span>
      <span className="row-copy">
        <b>{step.t}</b>
        <small>{sub}</small>
        {stage === 'ticked' && !step.skill && (
          <form
            className="know-edit mv-learnt"
            onSubmit={(e) => {
              e.preventDefault()
              if (!note.trim()) return
              record('memories', note.trim(), 'What you learned at the interview')
              setStage('kept')
            }}
          >
            <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="One line is enough" aria-label="What did you learn?" />
            <button className="pill small">Keep</button>
          </form>
        )}
      </span>
      {stage === 'ticked' && step.skill && (
        <button className="pill small" onClick={() => setChecking(true)}>
          2-min check
        </button>
      )}
      {checking && (
        <CheckSheet
          title="Two minutes on what you watched"
          lead="Get these right and the lecture counts as proof, not just a tick."
          questions={TEST_OUT[step.skill]!.slice(0, 2)}
          onDone={(right) => {
            if (right === 2) {
              provenBy(step.skill, step.card, 'Checked after the lecture: 2 of 2', 'Outside step, then a check')
              setStage('proven')
            }
          }}
          onClose={() => setChecking(false)}
        />
      )}
    </div>
  )
}

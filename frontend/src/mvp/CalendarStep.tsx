/**
 * Home's top slot when the institute calendar takes it (HOME-08, CAL-01..05): registration week, exam days, marks
 * after an exam, results. Anything the student enters is recorded with "you said" as its source (ONB-11) and turns
 * into a change card, so the plan visibly adapts.
 */
import { useState } from 'react'
import { record as recordEvidence } from './evidence'
import { MIDSEM, type Phase } from './calendar'
import { add, dayLabel, log, record } from './log'

const GRADES = ['A', 'B', 'C', 'D', 'E', 'F'] as const

export default function CalendarStep({ phase }: { phase: Phase }) {
  const [marks, setMarks] = useState('')
  const [grade, setGrade] = useState('')
  const [error, setError] = useState('')
  const [saved, setSaved] = useState('')

  function saveMarks(e: React.FormEvent) {
    e.preventDefault()
    const n = Number(marks)
    if (marks.trim() === '' || !Number.isFinite(n) || n < 0 || n > 30) return setError('Enter a number from 0 to 30.')
    setError('')
    record('memories', `${MIDSEM.t} mid-sem: ${n} of 30`, 'You said, after the exam')
    // A mark is strong evidence about the course, but alone it never proves a card (CARD-08, D018).
    recordEvidence({ card: MIDSEM.card, what: `${n} of 30 in the ${MIDSEM.t} mid-sem`, strength: n >= 21 ? 'strong' : 'medium', item: 'midsem', right: n >= 15, grade: true }, log.today)
    if (n >= 21) {
      add({ tier: 1, title: 'Scheduling: three questions could prove it', why: `${n} of 30 is a good mark, so Scheduling is In progress. A mark alone doesn’t prove a card; a three-question test-out can, if you want it.`, source: 'Your mid-sem marks', state: 'applied', href: '#you' })
      setSaved('Saved. Scheduling is In progress. A three-question test-out on You can prove it.')
    } else {
      add({ tier: 2, title: 'Two Scheduling sessions this week', why: `${n} of 30 in the mid-sem. I’ll start from the questions that cost the most marks, not from the beginning.`, source: 'Your mid-sem marks', state: 'proposed', alt: { title: 'One longer session on Saturday', why: 'The same ground in one sitting, if weekdays are full.' } })
      setSaved('Saved. I’ve suggested two short sessions; they’re on the left, waiting for your yes.')
    }
  }
  function saveGrade(e: React.FormEvent) {
    e.preventDefault()
    if (!grade) return setError('Choose your grade for CS310.')
    setError('')
    record('memories', `CS310 grade: ${grade}`, 'You said, after results')
    const backlog = grade === 'F'
    add({
      tier: backlog ? 3 : 1,
      title: backlog ? 'CS310 needs a re-exam slot in Sem 6' : `CS310 done with a ${grade}`,
      why: backlog ? 'An F means a backlog. I found a summer re-exam and kept your Sem 6 load under the credit cap.' : 'The trunk is updated. Nothing else in your plan had to move.',
      source: 'Your grades',
      state: backlog ? 'proposed' : 'applied'
    })
    setSaved(backlog ? 'Saved. Your backlog plan is waiting for your yes, on the left.' : 'Saved. Your degree view is up to date.')
  }

  if (phase === 'exam')
    return (
      <div className="mv-cal" data-req="CAL-03">
        <small>{dayLabel(log.today)} · exam days</small>
        <h1>{MIDSEM.t} mid-sem today</h1>
        <p className="h-words">No step from me. Your streak is paused for exam days, so nothing is lost. Good luck.</p>
      </div>
    )
  if (phase === 'end')
    return (
      <div className="mv-cal" data-req="CAL-06">
        <small>{dayLabel(log.today)} · semester end</small>
        <h1>Time to look at both journeys</h1>
        <p className="h-words">Sem 5 is done. I’ve laid your journeys side by side with what the evidence says. You choose how they share next semester.</p>
        <a className="pill accent go" href="#fork">
          Open the checkpoint
        </a>
      </div>
    )
  if (phase === 'registration')
    return (
      <div className="mv-cal" data-req="CAL-01">
        <small>{dayLabel(log.today)} · registration week</small>
        <h1>Choose your Sem 6 courses</h1>
        <p className="h-words">I’ve drafted a set that fits the credit cap and feeds your journey. Every one is checked against the prerequisites.</p>
        <a className="pill accent go" href="#map">
          See the draft
        </a>
      </div>
    )
  return (
    <div className="mv-cal" data-req={phase === 'marks' ? 'CAL-04' : 'CAL-05'}>
      <small>{dayLabel(log.today)} · {phase === 'marks' ? 'after the exam' : 'results are out'}</small>
      <h1>{phase === 'marks' ? `Enter your ${MIDSEM.t} marks` : 'Enter your grades'}</h1>
      <p className="h-words">{phase === 'marks' ? 'Your marks are evidence too. Two seconds, and your plan adjusts.' : 'Your degree view and any backlog plan depend on these.'}</p>
      {saved ? (
        <p className="mv-saved" role="status">
          {saved}
        </p>
      ) : phase === 'marks' ? (
        <form className="mv-cal-form" onSubmit={saveMarks} noValidate>
          <label htmlFor="mv-marks">Mid-sem marks, out of 30</label>
          <div className="mv-cal-row">
            <input id="mv-marks" inputMode="numeric" autoComplete="off" value={marks} onChange={(e) => setMarks(e.target.value)} placeholder="e.g. 22" aria-invalid={!!error} aria-describedby={error ? 'mv-cal-err' : undefined} />
            <button className="pill accent">Save marks</button>
          </div>
          {error && <p id="mv-cal-err" className="mv-err">{error}</p>}
        </form>
      ) : (
        <form className="mv-cal-form" onSubmit={saveGrade} noValidate>
          <fieldset>
            <legend>CS310 Operating Systems</legend>
            <div className="mv-grades">
              {GRADES.map((g) => (
                <label key={g} className="mv-grade">
                  <input type="radio" name="grade" value={g} checked={grade === g} onChange={() => setGrade(g)} />
                  <span>{g}</span>
                </label>
              ))}
            </div>
          </fieldset>
          {error && <p className="mv-err">{error}</p>}
          <button className="pill accent">Save grade</button>
        </form>
      )}
    </div>
  )
}

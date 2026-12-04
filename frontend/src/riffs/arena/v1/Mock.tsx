/**
 * The timed mock (M4), on Arena kit v2. The pre-match was the brief and the slide was the commitment, so the room opens
 * on the first question with the clock already running. One question at a time, answered on the app's own pick rows
 * (number keys too); flag quietly; nothing saves until it's over (NB-04). The clock and the cells share one bar.
 *
 * The end is the peak: the cells turn over one by one, then the tape comes back with the student's own row moving, then
 * what went wrong, each with Save (and Undo), then one next step and where to learn it (T222).
 */
import { useEffect, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { AskRow, numberKey, rove } from '@/base/chat'
import { StepLoader } from '@/base/ds/States'
import { Cells, Clock, FlagKey, TapeMove, Verdict, type CellState, type Opponent } from '@/base/arena'
import { mark, saveable, mockSet, type Answers } from '@/mvp/arena'
import { isSaved, notebook, saveMistake } from '@/mvp/notebook'

const MARKING = [{ label: 'Marking your answers', secs: 1 }, { label: 'Checking them against the key', secs: 1 }]

function useClock(total: number, on: boolean) {
  const [left, setLeft] = useState(total)
  useEffect(() => {
    if (!on) return
    const t0 = performance.now()
    const id = setInterval(() => setLeft(Math.max(0, total - (performance.now() - t0) / 1000)), 250)
    return () => clearInterval(id)
  }, [on, total])
  return left
}

export default function MockRoom({ o, paper, axis, onLeave }: { o: Opponent; paper?: string; axis: { k: string; you: number }; onLeave: () => void }) {
  useTrack(notebook)
  const set = mockSet(paper)
  const qs = set.qs
  const total = set.mins * 60
  const [phase, setPhase] = useState<'live' | 'marking' | 'done'>('live')
  const [at, setAt] = useState(0)
  const [answers, setAnswers] = useState<Answers>({})
  const [flags, setFlags] = useState<string[]>([])
  const [step, setStep] = useState(0)
  const left = useClock(total, phase === 'live')
  const list = useRef<HTMLDivElement>(null)

  const q = qs[at]!
  const cells: CellState[] = qs.map((x) => (flags.includes(x.id) ? 'flag' : answers[x.id] != null ? 'done' : 'blank'))
  const last = at === qs.length - 1

  const submit = () => {
    setPhase('marking')
    setStep(0)
    setTimeout(() => setStep(1), 650)
    setTimeout(() => setPhase('done'), 1400)
  }
  useEffect(() => { if (left === 0 && phase === 'live') submit() }, [left, phase])
  useEffect(() => { list.current?.querySelector<HTMLElement>('[data-row]')?.focus({ preventScroll: true }) }, [at])
  /* Enter moves on once this one is answered; on the last, it only reaches Submit (a second Enter hands it in) */
  const submitKey = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (phase !== 'live') return
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Enter' || e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || e.repeat) return
      const t = e.target as HTMLElement
      if (t.closest('input, textarea, [contenteditable], .ag-dock, [role=dialog]') || t.closest('button:not([data-row])')) return
      if (answers[qs[at]!.id] == null) return
      e.preventDefault()
      if (at < qs.length - 1) setAt(at + 1)
      else submitKey.current?.focus()
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  if (phase !== 'live') {
    if (phase === 'marking')
      return (
        <main className="ar1-room is-end">
          <div className="ar1-marking"><StepLoader steps={MARKING} at={step} /></div>
        </main>
      )
    return <Result o={o} set={set} answers={answers} flags={flags} axis={axis} onLeave={onLeave} />
  }

  const pick = (i: number) => setAnswers((a) => ({ ...a, [q.id]: i }))
  return (
    <main className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast('Left the mock. It didn’t count.') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid">
          <Clock left={left} total={total} />
          <Cells cells={cells} at={at} onGo={setAt} />
        </div>
        <div className="ar1-bar-end">
          <span className="ar1-closed"><Icon name="lock" size={14} /> Notebook closed</span>
        </div>
      </header>

      <section className="ar1-q" key={q.id} aria-labelledby="ar1-qtext">
        <p className="ar1-q-meta">Question {at + 1} of {qs.length} · {q.skill}</p>
        <h2 id="ar1-qtext">{q.q}</h2>
        <div
          ref={list}
          className="cht-rows ar1-opts"
          role="radiogroup"
          aria-labelledby="ar1-qtext"
          onKeyDown={(e) => { rove(e, list.current); numberKey(e, q.options.length, pick) }}
        >
          {q.options.map((opt, i) => (
            <AskRow key={opt} opt={{ id: String(i), label: opt }} i={i} on={answers[q.id] === i} onPress={() => pick(i)} />
          ))}
        </div>
        <footer className="ar1-q-foot">
          <FlagKey on={flags.includes(q.id)} onToggle={() => setFlags((f) => (f.includes(q.id) ? f.filter((x) => x !== q.id) : [...f, q.id]))} />
          <span className="ar1-grow" />
          {at > 0 && <button type="button" className="pill small ghosted" onClick={() => setAt(at - 1)}>Back</button>}
          {last
            ? <button ref={submitKey} type="button" className="pill matte accent" onClick={submit}>Submit {Object.keys(answers).length} of {qs.length}</button>
            : <button type="button" className="pill matte" onClick={() => setAt(at + 1)}>Next <kbd className="ui-kbd">↵</kbd></button>}
        </footer>
      </section>
    </main>
  )
}

function Result({ set, answers, flags, axis, onLeave }: { o: Opponent; set: ReturnType<typeof mockSet>; answers: Answers; flags: string[]; axis: { k: string; you: number }; onLeave: () => void }) {
  const qs = set.qs
  const m = mark(qs, answers)
  const keep = saveable(qs, answers, flags)
  const worst = qs.find((q) => m.wrong.includes(q.id))
  const head = m.right === m.of ? `${m.of} of ${m.of}. Clean.` : `${m.right} of ${m.of}. ${worst?.skill ?? 'One'} went wrong.`
  const moved = m.right >= m.of - 1
  const to = moved ? Math.min(4, axis.you + 1) : axis.you
  const unsave = (id: string) => { notebook.blocks = notebook.blocks.filter((b) => b.src !== id) }
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end">
        <h1>{head}</h1>
        <Verdict marks={qs.map((q) => !m.wrong.includes(q.id))} labels={qs.map((q) => q.skill)} />

        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            <TapeMove k={axis.k} from={axis.you} to={to} />
            <p>{moved ? `${m.right} checks toward proof on ${set.short}. One run never proves a skill on its own.` : 'Counted as checks. Your level holds until the next run.'}</p>
          </div>
          {worst && (
            <div className="ar1-end-block">
              <h2>Next</h2>
              <p className="ar1-next">Two minutes on {worst.skill.toLowerCase()}, before tomorrow’s step.</p>
              <div className="ar1-end-acts">
                <button type="button" className="pill small" onClick={() => toast(`Added to tomorrow: ${worst.skill}`)}>Add to my plan</button>
                <button type="button" className="pill small ghosted" onClick={() => toast(`${worst.source}, opened`)}><Icon name="book" size={14} /> Learn this</button>
              </div>
            </div>
          )}
        </div>

        {keep.length > 0 && (
          <div className="ar1-keep">
            <h2>Keep what went wrong</h2>
            <ul>
              {keep.map((q) => {
                const saved = isSaved(q.id)
                const yours = answers[q.id]
                return (
                  <li key={q.id} className={cx('ar1-keep-row', saved && 'is-saved')}>
                    <span className="ar1-keep-q">
                      <b>{q.q}</b>
                      <small>{yours == null ? 'No answer' : `You: ${q.options[yours]}`} · Right: {q.options[q.right]}{flags.includes(q.id) ? ' · Flagged' : ''}</small>
                    </span>
                    {saved
                      ? <button type="button" className="pill small ghosted" onClick={() => unsave(q.id)}><Icon name="check" size={14} /> Saved · Undo</button>
                      : <button type="button" className="pill small" onClick={() => saveMistake(q, yours)}>Save</button>}
                  </li>
                )
              })}
            </ul>
          </div>
        )}

        <div className="ar1-end-out">
          <button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button>
        </div>
      </section>
    </main>
  )
}

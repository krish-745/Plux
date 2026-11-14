/**
 * Make a plan: a test student (programme, goal, courses finished) run through the whole backend. The real graph in
 * Postgres feeds stream 5's engine, which picks the steps; each step's notes and questions are fetched; the model
 * can then tell the plan in plain words. A plan can be saved as a reference and compared after the graph changes.
 */
import { useEffect, useMemo, useState } from 'react'
import { api, type PlanCourse, type PlanOptions, type PlanResult, type PlanStep, type Reference, type StepKind } from './api'
import { planChanges, type PlanSnapshot } from './compare'
import s from './admin-test.module.css'

const KIND_LABEL: Record<StepKind, string> = {
  learn: 'Learn',
  test_out: 'Prove it',
  practise: 'Practise',
  unblock: 'Unblock',
  review: 'Review',
  outside: 'Outside',
  none: 'Nothing left'
}

const REASON: Record<string, string> = {
  next_core_card: 'Next topic the goal needs, or one it needs first',
  claim_or_grade_untested: 'Course finished, so a quick check instead of a lesson',
  below_bar: 'Started, not at the bar yet',
  struggling_prerequisite: 'Stuck on something this needs',
  review_due: 'Due for review',
  journey_done: 'Everything the goal needs is proven',
  too_short: 'Too little time for a step',
  outside_card: 'Done outside the app'
}

const PROGRAMME_LABEL: Record<string, string> = { cse: 'CSE', aids: 'AI and data science' }

function snapshot(inputs: string, r: PlanResult): PlanSnapshot {
  return { inputs, steps: r.steps.map((st) => `${st.kind}:${st.topic?.id ?? '-'}`) }
}

function Step({ st }: { st: PlanStep }) {
  const m = st.materials
  return (
    <tr>
      <td className={s.numCell}>{st.n}</td>
      <td className={s.nowrap}>
        <span className={st.kind === 'learn' ? s.chip : st.kind === 'none' ? s.chipOk : s.chipWarn}>
          {KIND_LABEL[st.kind]}
        </span>
      </td>
      <td>
        <strong>{st.topic?.name ?? '—'}</strong>
        {st.course && (
          <div className={s.nodeMeta}>
            {st.course}
            {st.semester != null ? ` · semester ${st.semester}` : ''}
            {st.weight ? ` · ${st.weight}` : ''}
          </div>
        )}
        {st.skills && st.skills.length > 0 && (
          <details>
            <summary>
              {st.skill_count} skill{st.skill_count === 1 ? '' : 's'}
              {m ? ` · ${m.notes.length} notes · ${m.questions.length} questions` : ''}
            </summary>
            <p className={s.muted}>{st.skills.map((k) => k.name).join(' · ')}</p>
            {st.needs_first && st.needs_first.length > 0 && (
              <p className={s.muted}>Needs first: {st.needs_first.join(' · ')}</p>
            )}
            {m && m.notes.length > 0 && (
              <>
                <h4>Notes</h4>
                <ul className={s.notes}>
                  {m.notes.map((n) => (
                    <li key={n.id}>{n.name}</li>
                  ))}
                </ul>
              </>
            )}
            {m && m.questions.length > 0 && (
              <>
                <h4>Questions</h4>
                <ul className={s.notes}>
                  {m.questions.map((q) => (
                    <li key={q.id}>
                      {q.text}
                      {q.difficulty != null && <span className={s.nodeMeta}> · difficulty {q.difficulty}/10</span>}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </details>
        )}
      </td>
      <td>
        {REASON[st.reason] ?? st.reason}
        {st.facts.blocks && <div className={s.nodeMeta}>Blocks {st.facts.blocks}</div>}
      </td>
      <td className={s.numCell}>
        {st.minutes} min · {st.support}
      </td>
    </tr>
  )
}

export default function PlanPanel({ onCalled }: { onCalled?: () => void }) {
  const [opts, setOpts] = useState<PlanOptions | null>(null)
  const [programme, setProgramme] = useState('cse')
  const [goal, setGoal] = useState('goal_software_engineer')
  const [done, setDone] = useState<Set<string>>(new Set())
  const [minutes, setMinutes] = useState(30)
  const [steps, setSteps] = useState(10)
  const [explain, setExplain] = useState(false)
  const [fake, setFake] = useState(false)
  const [result, setResult] = useState<PlanResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [refs, setRefs] = useState<Record<string, Reference>>({})
  const [saved, setSaved] = useState<string | null>(null)

  useEffect(() => {
    api
      .planOptions()
      .then((o) => {
        setOpts(o)
        if (!o.ok) setError(o.error ?? 'Planning is not available.')
      })
      .catch((e: Error) => setError(e.message))
    api.references().then(setRefs).catch(() => {})
  }, [])

  const courses = useMemo(
    () => (opts?.courses ?? []).filter((c) => c.programmes.includes(programme)),
    [opts, programme]
  )
  const bySemester = useMemo(() => {
    const out = new Map<string, PlanCourse[]>()
    for (const c of courses) {
      const k = c.semester != null ? `Semester ${c.semester}` : 'No semester'
      out.set(k, [...(out.get(k) ?? []), c])
    }
    return [...out.entries()]
  }, [courses])

  const doneHere = courses.filter((c) => done.has(c.id)).map((c) => c.id)
  const key = `plan:${programme}:${goal}`
  const inputs = `${programme} · ${goal} · ${doneHere.length} courses done · ${minutes} min`
  const reference = refs[key] as Reference<PlanSnapshot> | undefined
  const changes = reference && result?.ok ? planChanges(reference.payload, snapshot(inputs, result)) : null
  const changed = changes?.some((c) => !c.same) ?? false

  function toggle(id: string) {
    setDone((d) => {
      const next = new Set(d)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  function doneUpTo(sem: number) {
    setDone(new Set(courses.filter((c) => c.semester != null && c.semester <= sem).map((c) => c.id)))
  }

  async function run(e?: React.FormEvent) {
    e?.preventDefault()
    setBusy(true)
    setError(null)
    setSaved(null)
    try {
      const r = await api.plan({
        programme, goal, done_courses: doneHere, minutes, steps, with_materials: Math.min(steps, 10), explain, fake
      })
      if (!r.ok) setError(r.error ?? 'The plan failed.')
      setResult(r.ok ? r : null)
      if (explain) onCalled?.()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function setAsReference() {
    if (!result) return
    try {
      await api.setReference(key, 'plan', snapshot(inputs, result))
      setRefs(await api.references())
      setSaved('Saved as the reference for this programme and goal.')
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const ex = result?.explanation

  return (
    <section className={s.panel} aria-labelledby="plan-h">
      <div className={s.panelHead}>
        <h2 id="plan-h">Make a plan</h2>
        <p className={s.muted}>
          A test student through the whole backend: the real graph, the engine&apos;s steps, the notes and questions
          for each, and the model telling it in plain words.
        </p>
      </div>

      <form className={s.formGrid} onSubmit={run}>
        <label className={s.field}>
          <span>Programme</span>
          <select value={programme} onChange={(e) => setProgramme(e.target.value)}>
            {(opts?.programmes ?? ['cse', 'aids']).map((p) => (
              <option key={p} value={p}>
                {PROGRAMME_LABEL[p] ?? p}
              </option>
            ))}
          </select>
        </label>
        <label className={s.field}>
          <span>Goal</span>
          <select value={goal} onChange={(e) => setGoal(e.target.value)}>
            {(opts?.goals ?? []).map((g) => (
              <option key={g.id} value={g.id}>
                {g.name} ({g.skills} skills)
              </option>
            ))}
          </select>
        </label>
        <label className={s.field}>
          <span>Minutes per session</span>
          <input type="number" min={5} max={240} value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
        </label>
        <label className={s.field}>
          <span>Steps to show</span>
          <input type="number" min={1} max={40} value={steps} onChange={(e) => setSteps(Number(e.target.value))} />
        </label>

        <details className={s.wide}>
          <summary>
            Courses finished ({doneHere.length} of {courses.length})
          </summary>
          <div className={s.actions}>
            <button type="button" className={s.secondary} onClick={() => doneUpTo(2)}>
              Semesters 1–2
            </button>
            <button type="button" className={s.secondary} onClick={() => doneUpTo(4)}>
              Semesters 1–4
            </button>
            <button type="button" className={s.secondary} onClick={() => setDone(new Set())}>
              None
            </button>
          </div>
          {bySemester.map(([sem, list]) => (
            <div key={sem}>
              <h4>{sem}</h4>
              <div className={s.chips}>
                {list.map((c) => (
                  <label key={c.id} className={s.check}>
                    <input type="checkbox" checked={done.has(c.id)} onChange={() => toggle(c.id)} />
                    {c.name}
                  </label>
                ))}
              </div>
            </div>
          ))}
        </details>

        <div className={`${s.toggles} ${s.wide}`}>
          <label className={s.check}>
            <input type="checkbox" checked={explain} onChange={(e) => setExplain(e.target.checked)} />
            Explain with the model (one real call, counts toward the daily cap)
          </label>
          {explain && (
            <label className={s.check}>
              <input type="checkbox" checked={fake} onChange={(e) => setFake(e.target.checked)} />
              Fake model (no cost)
            </label>
          )}
        </div>
        <div className={`${s.actions} ${s.wide}`}>
          <button className={s.primary} disabled={busy || !opts?.ok}>
            {busy ? 'Planning…' : 'Make the plan'}
          </button>
        </div>
      </form>

      {error && <p className={s.error}>{error}</p>}

      {result?.ok && (
        <div className={s.result}>
          <dl className={s.stats}>
            <div>
              <dt>Goal</dt>
              <dd>{result.goal.name}</dd>
            </div>
            <div>
              <dt>Topics it needs here</dt>
              <dd>
                {result.journey.topics} ({Object.entries(result.journey.by_weight).map(([k, v]) => `${v} ${k}`).join(', ')})
              </dd>
            </div>
            <div>
              <dt>Ready now</dt>
              <dd>{Math.round(result.journey.readiness_now * 100)}%</dd>
            </div>
            <div>
              <dt>Topics from finished courses</dt>
              <dd>{result.claimed_topics}</dd>
            </div>
            <div>
              <dt>Time</dt>
              <dd>
                engine {result.timing.plan_ms} ms · notes and questions {result.timing.materials_ms ?? 0} ms
              </dd>
            </div>
          </dl>
          <p className={s.muted}>
            Each step assumes the student clears the one before it, then asks the engine again.
          </p>

          <div className={s.tableWrap}>
            <table className={s.table}>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Do</th>
                  <th>Topic</th>
                  <th>Why</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {result.steps.map((st) => (
                  <Step key={st.n} st={st} />
                ))}
              </tbody>
            </table>
          </div>

          {ex && (
            <>
              <h3>What the Professor says</h3>
              {ex.ok ? <pre className={s.reply}>{ex.text}</pre> : <p className={s.error}>{ex.error}</p>}
              <p className={s.muted}>
                {ex.model} · {ex.latency_ms} ms · {ex.input_tokens ?? '?'} in / {ex.output_tokens ?? '?'} out
                {ex.cost_usd != null ? ` · $${ex.cost_usd.toFixed(6)}` : ''}
                {ex.cached ? ' · from cache' : ''}
                {ex.fake ? ' · fake' : ''}
              </p>
            </>
          )}

          <div className={s.refBox}>
            <h3>Reference</h3>
            <p className={s.muted}>Save this plan, then compare after the graph or the engine changes.</p>
            <div className={s.actions}>
              <button className={s.secondary} onClick={setAsReference}>
                Set as reference
              </button>
            </div>
            {saved && <p className={s.okText}>{saved}</p>}
            {!reference && <p className={s.muted}>No reference saved for this programme and goal yet.</p>}
            {reference && changes && (
              <>
                <p className={changed ? s.error : s.okText}>
                  {changed ? 'Changed since the reference' : 'Same as the reference'} (saved{' '}
                  {new Date(reference.set_at).toLocaleString()}, {reference.payload.inputs}).
                </p>
                {changed && (
                  <table className={s.table}>
                    <thead>
                      <tr>
                        <th>#</th>
                        <th>Reference</th>
                        <th>Now</th>
                      </tr>
                    </thead>
                    <tbody>
                      {changes
                        .filter((c) => !c.same)
                        .map((c) => (
                          <tr key={c.n}>
                            <td className={s.numCell}>{c.n}</td>
                            <td className={`${s.mono} ${s.worse}`}>{c.before ?? 'none'}</td>
                            <td className={`${s.mono} ${s.better}`}>{c.after ?? 'none'}</td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

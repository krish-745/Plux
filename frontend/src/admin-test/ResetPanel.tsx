import { useState } from 'react'
import { api, type ResetResult } from './api'
import s from './admin-test.module.css'

type Scope = 'students' | 'everything'

const WHAT: Record<Scope, string> = {
  students: 'Wipes every test student: profiles, checks, evidence, plans and conversations. Keeps the graph.',
  everything: 'Students, plus the model call log and cache, and reloads the graph from the seed.'
}

export default function ResetPanel({ onReset }: { onReset: () => void }) {
  const [asking, setAsking] = useState<Scope | null>(null)
  const [clearRefs, setClearRefs] = useState(false)
  const [busy, setBusy] = useState(false)
  const [out, setOut] = useState<ResetResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function go(scope: Scope) {
    setBusy(true)
    setError(null)
    try {
      setOut(await api.reset(scope, clearRefs))
      setAsking(null)
      setClearRefs(false)
      onReset()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className={s.panel} aria-labelledby="reset-h">
      <header className={s.panelHead}>
        <h2 id="reset-h">Reset</h2>
        <p className={s.muted}>Back to the fresh starting state. The graph is built offline, so it is only reloaded, never rebuilt.</p>
      </header>
      <div className={s.resetRow}>
        {(['students', 'everything'] as Scope[]).map((scope) => (
          <div key={scope} className={s.resetCard}>
            <h3>{scope === 'students' ? 'Reset students' : 'Reset everything'}</h3>
            <p className={s.muted}>{WHAT[scope]}</p>
            {asking === scope ? (
              <div className={s.confirm}>
                <label className={s.check}>
                  <input id={`clear-refs-${scope}`} type="checkbox" checked={clearRefs} onChange={(e) => setClearRefs(e.target.checked)} />
                  Also clear saved references
                </label>
                <div className={s.actions}>
                  <button className={s.danger} onClick={() => go(scope)} disabled={busy}>
                    {busy ? 'Resetting…' : 'Yes, reset'}
                  </button>
                  <button className={s.secondary} onClick={() => setAsking(null)} disabled={busy}>
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <button className={s.secondary} onClick={() => setAsking(scope)}>
                {scope === 'students' ? 'Reset students…' : 'Reset everything…'}
              </button>
            )}
          </div>
        ))}
      </div>
      {error && <p className={s.error} role="alert">{error}</p>}
      {out && (
        <div className={s.result} role="status">
          <p>
            Reset {out.scope} done. References {out.references_kept ? 'kept' : 'cleared'}.
          </p>
          {out.note && <p className={s.muted}>{out.note}</p>}
          {out.done.length > 0 && (
            <ul className={s.notes}>
              {out.done.map((d) => (
                <li key={d.step}>
                  {d.step}: {d.count} removed
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  )
}

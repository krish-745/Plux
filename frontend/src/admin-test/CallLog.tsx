import { useEffect, useState } from 'react'
import { api, type CallLog as Log } from './api'
import s from './admin-test.module.css'

export default function CallLog({ version }: { version: number }) {
  const [log, setLog] = useState<Log | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .calls(30)
      .then((l) => {
        setLog(l)
        setError(null)
      })
      .catch((e: Error) => setError(e.message))
  }, [version])

  return (
    <section className={s.panel} aria-labelledby="log-h">
      <header className={s.panelHead}>
        <h2 id="log-h">Call log</h2>
        {log && (
          <p className={s.muted}>
            Today: {log.today.calls} calls, ${Number(log.today.cost_usd).toFixed(4)}, average {Math.round(log.today.avg_latency_ms)} ms,{' '}
            {log.today.failures} failed
          </p>
        )}
      </header>
      {error && <p className={s.error}>{error}</p>}
      {log && log.calls.length === 0 && <p className={s.muted}>No calls yet. Send a prompt from the model door.</p>}
      {log && log.calls.length > 0 && (
        <div className={s.tableWrap}>
          <table className={s.table}>
            <thead>
              <tr>
                <th>When</th><th>Model</th><th>Prompt</th><th>Result</th><th>Time</th><th>Tokens</th><th>Cost</th>
              </tr>
            </thead>
            <tbody>
              {log.calls.map((c) => (
                <tr key={c.id}>
                  <td className={s.nowrap}>{new Date(c.created_at).toLocaleTimeString()}</td>
                  <td className={s.mono}>{c.model}</td>
                  <td className={s.clip} title={c.user}>{c.user}</td>
                  <td>{c.ok ? (c.cached ? 'cached' : c.fake ? 'fake' : 'ok') : <span className={s.worse} title={c.error ?? ''}>failed</span>}</td>
                  <td className={s.numCell}>{c.latency_ms} ms</td>
                  <td className={s.numCell}>{c.input_tokens ?? '—'} / {c.output_tokens ?? '—'}</td>
                  <td className={s.numCell}>{c.cost_usd == null ? '—' : `$${c.cost_usd.toFixed(5)}`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

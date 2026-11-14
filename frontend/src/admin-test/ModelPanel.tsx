import { useEffect, useMemo, useState } from 'react'
import { api, type CallResult, type ModelsInfo, type Reference } from './api'
import { deltas, settingChanges, wordDiff, type RunSnapshot } from './compare'
import s from './admin-test.module.css'

const DEFAULT_SYSTEM = 'You are Funda, a patient professor for engineering students. Answer in plain words.'

function snapshot(r: CallResult, system: string, user: string): RunSnapshot {
  return {
    model: r.model,
    system,
    user,
    text: r.text,
    latency_ms: r.latency_ms,
    input_tokens: r.input_tokens,
    output_tokens: r.output_tokens,
    cost_usd: r.cost_usd
  }
}

const money = (v: number | null) => (v == null ? '—' : `$${v.toFixed(v < 0.01 ? 5 : 3)}`)
const num = (v: number | null) => (v == null ? '—' : v.toLocaleString())

export default function ModelPanel({ onCalled }: { onCalled: () => void }) {
  const [info, setInfo] = useState<ModelsInfo | null>(null)
  const [model, setModel] = useState<string>('')
  const [system, setSystem] = useState(DEFAULT_SYSTEM)
  const [user, setUser] = useState('Explain recursion to a second-year student in three sentences.')
  const [useCache, setUseCache] = useState(true)
  const [fake, setFake] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<CallResult | null>(null)
  const [sent, setSent] = useState<{ system: string; user: string } | null>(null)
  const [testName, setTestName] = useState('recursion-explainer')
  const [refs, setRefs] = useState<Record<string, Reference>>({})
  const [saved, setSaved] = useState<string | null>(null)

  useEffect(() => {
    api
      .models()
      .then((m) => {
        setInfo(m)
        setModel(m.default ?? m.models[0] ?? '')
        setFake(m.fake_mode || m.models.length === 0)
      })
      .catch((e: Error) => setError(e.message))
    api.references().then(setRefs).catch(() => {})
  }, [])

  const reference = refs[testName] as Reference<RunSnapshot> | undefined
  const run = result?.ok && sent ? snapshot(result, sent.system, sent.user) : null
  const compare = useMemo(() => {
    if (!run || !reference || reference.kind !== 'llm') return null
    return { d: deltas(reference.payload, run), notes: settingChanges(reference.payload, run), diff: wordDiff(reference.payload.text, run.text) }
  }, [run, reference])

  async function send() {
    setBusy(true)
    setError(null)
    setSaved(null)
    try {
      const r = await api.send({ user, system, model: fake ? null : model || null, use_cache: useCache, fake })
      setResult(r)
      setSent({ system, user })
      onCalled()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function setAsReference() {
    if (!run) return
    try {
      await api.setReference(testName.trim(), 'llm', run)
      setRefs(await api.references())
      setSaved(`Saved as the reference for "${testName.trim()}".`)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <section className={s.panel} aria-labelledby="model-h">
      <header className={s.panelHead}>
        <h2 id="model-h">Model door</h2>
        <p className={s.muted}>Every call goes through LiteLLM. Same question to the same model is cached.</p>
      </header>

      {info && (
        <div className={s.chips}>
          <span className={info.key_present ? s.chipOk : s.chipWarn}>{info.key_present ? 'Provider key set' : 'No provider key'}</span>
          <span className={s.chip}>Effort {info.reasoning_effort ?? 'model default'}</span>
          <span className={info.tracing.on ? s.chipOk : s.chip} title={info.tracing.why}>
            {info.tracing.on ? 'Langfuse tracing on' : `Tracing off (${info.tracing.why})`}
          </span>
          <span className={s.chip}>
            Real calls today {info.real_calls_today} / {info.daily_cap}
          </span>
          {info.models.length === 0 && <span className={s.chipWarn}>No models set (LLM_MODEL / LLM_MODELS)</span>}
        </div>
      )}

      <div className={s.formGrid}>
        <label className={s.field}>
          <span>Model</span>
          <select id="lab-model" value={model} onChange={(e) => setModel(e.target.value)} disabled={fake || !info?.models.length}>
            {(info?.models ?? []).map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </label>
        <div className={s.toggles}>
          <label className={s.check}>
            <input id="lab-fake" type="checkbox" checked={fake} onChange={(e) => setFake(e.target.checked)} />
            Fake model (free, offline)
          </label>
          <label className={s.check}>
            <input id="lab-cache" type="checkbox" checked={useCache} onChange={(e) => setUseCache(e.target.checked)} />
            Use cache
          </label>
        </div>
        <label className={`${s.field} ${s.wide}`}>
          <span>System prompt</span>
          <textarea id="lab-system" rows={2} value={system} onChange={(e) => setSystem(e.target.value)} />
        </label>
        <label className={`${s.field} ${s.wide}`}>
          <span>Prompt</span>
          <textarea id="lab-user" rows={4} value={user} onChange={(e) => setUser(e.target.value)} />
        </label>
      </div>

      <div className={s.actions}>
        <button className={s.primary} onClick={send} disabled={busy || !user.trim()}>
          {busy ? 'Sending…' : 'Send'}
        </button>
      </div>

      {error && <p className={s.error} role="alert">{error}</p>}

      {result && (
        <div className={s.result}>
          <div className={s.chips}>
            <span className={result.ok ? s.chipOk : s.chipBad}>{result.ok ? 'OK' : 'Failed'}</span>
            {result.cached && <span className={s.chip}>From cache</span>}
            {result.fake && <span className={s.chip}>Fake model</span>}
            <span className={s.chip}>{result.model}</span>
          </div>
          <dl className={s.stats}>
            <div><dt>Time</dt><dd>{num(result.latency_ms)} ms</dd></div>
            <div><dt>Tokens in</dt><dd>{num(result.input_tokens)}</dd></div>
            <div><dt>Tokens out</dt><dd>{num(result.output_tokens)}</dd></div>
            <div><dt>Cost</dt><dd>{money(result.cost_usd)}</dd></div>
            <div><dt>Attempts</dt><dd>{result.attempts}</dd></div>
          </dl>
          {result.ok ? <pre className={s.reply}>{result.text}</pre> : <p className={s.error}>{result.error}</p>}
        </div>
      )}

      <div className={s.refBox}>
        <h3>Reference</h3>
        <p className={s.muted}>One saved result per test. Run again later and compare.</p>
        <div className={s.refRow}>
          <label className={s.field}>
            <span>Test name</span>
            <input id="lab-test-name" value={testName} onChange={(e) => setTestName(e.target.value)} />
          </label>
          <button className={s.secondary} onClick={setAsReference} disabled={!run || !testName.trim()}>
            Set as reference
          </button>
        </div>
        {saved && <p className={s.okText}>{saved}</p>}
        {!reference && <p className={s.muted}>No reference saved for this test yet.</p>}
        {reference && !run && <p className={s.muted}>Reference saved {new Date(reference.set_at).toLocaleString()}. Send to compare.</p>}
        {compare && (
          <div className={s.compare}>
            {compare.notes.length > 0 && (
              <ul className={s.notes}>
                {compare.notes.map((n) => (
                  <li key={n}>{n}</li>
                ))}
              </ul>
            )}
            <table className={s.table}>
              <thead>
                <tr><th>Measure</th><th>Reference</th><th>Now</th><th>Change</th></tr>
              </thead>
              <tbody>
                {compare.d.map((d) => (
                  <tr key={d.label}>
                    <td>{d.label}</td>
                    <td className={s.numCell}>{d.before ?? '—'}</td>
                    <td className={s.numCell}>{d.after ?? '—'}</td>
                    <td className={`${s.numCell} ${d.worse === true ? s.worse : d.worse === false ? s.better : ''}`}>{d.change}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h4>Reply: reference vs now</h4>
            <p className={s.diff}>
              {compare.diff.map((p, i) => (
                <span key={i} className={p.kind === 'added' ? s.added : p.kind === 'removed' ? s.removed : undefined}>
                  {p.text}
                </span>
              ))}
            </p>
          </div>
        )}
      </div>
    </section>
  )
}

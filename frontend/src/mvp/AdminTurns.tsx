/** Admin: what the agent did for one student, turn by turn (tools, notes, memory, checks, model calls). */
import { useCallback, useEffect, useState } from 'react'
import { ApiError } from '@/api/client'
import { callPrompt, turns, type CallPrompt, type Turn, type TurnModelCall } from './turnsApi'
import './admin-turns.css'

const json = (v: unknown) => { try { return JSON.stringify(v, null, 2) ?? '' } catch { return String(v) } }
const pages = (p: unknown) => (Array.isArray(p) ? p.join(', ') : p == null ? '' : String(p))

function Prompt({ sid, turnId, call }: { sid: string; turnId: string; call: TurnModelCall }) {
  const [state, setState] = useState<'idle' | 'loading' | 'error' | CallPrompt>('idle')
  const open = () => {
    setState('loading')
    callPrompt(sid, turnId, call.id).then(setState, () => setState('error'))
  }
  if (state === 'idle') return <button className="pill small" onClick={open}>Show full prompt</button>
  if (state === 'loading') return <span className="muted">Loading…</span>
  if (state === 'error') return <span className="muted">Couldn’t load this prompt.</span>
  return (
    <div className="at-prompt">
      {state.system && <><h5>System</h5><pre>{state.system}</pre></>}
      {state.user && <><h5>User</h5><pre>{state.user}</pre></>}
      {state.thinking && <><h5>Thinking</h5><pre>{state.thinking}</pre></>}
      {state.text && <><h5>Reply</h5><pre>{state.text}</pre></>}
    </div>
  )
}

function TurnCard({ sid, t }: { sid: string; t: Turn }) {
  const checks = Object.entries(t.checks ?? {})
  const tools = t.tool_calls ?? []
  const calls = t.model_calls ?? []
  const mem = t.memory_used ?? []
  const notes = t.sources ?? []
  return (
    <article className="at-turn">
      <header>
        <b>{t.asked}</b>
        <small>{[t.at, t.intent, t.source, t.latency_ms != null ? `${t.latency_ms} ms` : null].filter(Boolean).join(' · ')}</small>
      </header>
      <p className="at-answer">{t.answer.length > 280 ? `${t.answer.slice(0, 280)}…` : t.answer}</p>

      <h4>Tools</h4>
      {tools.length === 0 ? <p className="muted">No tools used.</p> : (
        <ul>{tools.map((c, i) => (
          <li key={i}>
            <b>{c.name}</b> <span data-ok={c.ok === false ? 'no' : 'yes'}>{c.ok === false ? `failed${c.error ? `: ${c.error}` : ''}` : 'ok'}</span>{' '}
            <small>{c.ms != null ? `${c.ms} ms` : ''}</small>
            <details><summary>Args and result</summary><pre>{json({ args: c.args, result: c.result })}</pre></details>
          </li>
        ))}</ul>
      )}

      <h4>Notes used</h4>
      {(t.cites ?? []).length === 0 && notes.length === 0 ? <p className="muted">No notes cited.</p> : (
        <ul>
          {(t.cites ?? []).map((c) => <li key={`c-${c}`}>{c}</li>)}
          {notes.map((s, i) => <li key={`s-${i}`}>{s.label}{pages(s.pages) && <small> p. {pages(s.pages)}</small>}</li>)}
        </ul>
      )}

      <h4>Memory</h4>
      {mem.length === 0 ? <p className="muted">No memory used.</p> : <ul>{mem.map((m, i) => <li key={i}>{typeof m === 'string' ? m : json(m)}</li>)}</ul>}

      <h4>Checks</h4>
      {checks.length === 0 ? <p className="muted">Every check passed.</p> : (
        <ul>{checks.map(([k, v]) => <li key={k}><b>{k}</b> <small>{typeof v === 'string' ? v : json(v)}</small></li>)}</ul>
      )}

      <h4>Model calls</h4>
      {calls.length === 0 ? <p className="muted">No model calls.</p> : (
        <ul>{calls.map((c) => (
          <li key={c.id}>
            <b>{c.call_type}</b> <small>{c.model}{c.cached ? ' · cached' : ''}{c.ok ? '' : ` · failed${c.error ? `: ${c.error}` : ''}`} · {c.latency_ms ?? '—'} ms · {c.input_tokens ?? 0} in / {c.output_tokens ?? 0} out · ${c.cost_usd?.toFixed(4) ?? '—'}</small>{' '}
            <Prompt sid={sid} turnId={t.turn_id} call={c} />
          </li>
        ))}</ul>
      )}
      {t.totals && <p className="at-totals"><small>Total: {t.totals.calls} calls, {t.totals.ms} ms, {t.totals.input_tokens} in / {t.totals.output_tokens} out, ${t.totals.usd.toFixed(4)}</small></p>}
    </article>
  )
}

export default function AdminTurns({ sid }: { sid: string }) {
  const [list, setList] = useState<Turn[]>([])
  const [next, setNext] = useState<number | null>(null)
  const [status, setStatus] = useState<'loading' | 'ready' | 'off' | 'error'>('loading')
  const [more, setMore] = useState(false)

  const load = useCallback((before?: number | null) => {
    return turns(sid, before).then((p) => {
      setList((l) => (before == null ? p.turns : [...l, ...p.turns]))
      setNext(p.next_before)
      setStatus('ready')
    }, (e) => setStatus(e instanceof ApiError ? 'error' : 'off'))
  }, [sid])

  useEffect(() => { setList([]); setNext(null); setStatus('loading'); void load() }, [load])

  if (status === 'loading') return <p className="muted">Loading…</p>
  if (status === 'off') return <p className="muted">Backend is off, so there are no turns to show. Start it with uvicorn prototype.api.main:app --port 8000.</p>
  if (status === 'error') return <p className="muted">Couldn’t load turns for {sid}.</p>
  if (list.length === 0) return <p className="muted">{sid} hasn’t asked the agent anything yet.</p>
  return (
    <section className="at-list">
      {list.map((t) => <TurnCard key={t.id} sid={sid} t={t} />)}
      {next != null && (
        <button className="pill small" disabled={more} onClick={() => { setMore(true); void load(next).finally(() => setMore(false)) }}>Load older</button>
      )}
    </section>
  )
}

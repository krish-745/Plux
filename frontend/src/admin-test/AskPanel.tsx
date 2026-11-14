/**
 * Ask the Professor: a question answered from our own notes. Shows the answer with its citations, the notes it
 * was given, every step the server took (search words, skills, scores, the exact prompt, the model call, the
 * citation check) and a saved reference to compare against.
 */
import { useEffect, useMemo, useState } from 'react'
import { api, type AskResult, type AskSource, type AskTraceStep, type Reference } from './api'
import { wordDiff } from './compare'
import s from './admin-test.module.css'

const EXAMPLES = [
  'Explain recursion to a second-year student in three sentences.',
  'How does Dijkstra find shortest paths?',
  'What is a binary search tree?',
  'What is a deadlock?'
]

interface AskSnapshot {
  answer: string
  sources: string[]
}

const CITE = /(\[N\d+\])/g

function Answer({ text, given }: { text: string; given: Set<string> }) {
  return (
    <p className={s.reply}>
      {text.split(CITE).map((part, i) => {
        const m = /^\[(N\d+)\]$/.exec(part)
        if (!m) return <span key={i}>{part}</span>
        const ok = given.has(m[1]!)
        return (
          <a key={i} href={ok ? `#ask-${m[1]}` : undefined} className={ok ? s.cite : s.citeBad} title={ok ? 'Jump to the note' : 'Not a note it was given'}>
            {m[1]}
          </a>
        )
      })}
    </p>
  )
}

function list(v: unknown): string[] {
  return Array.isArray(v) ? (v as unknown[]).map(String) : []
}

function TraceStep({ t }: { t: AskTraceStep }) {
  const d = t.detail
  let body: React.ReactNode = null
  if (t.step === 'search') {
    const rarity = (d.rarity ?? {}) as Record<string, number | null>
    const skills = (d.skills ?? []) as { id: string; name: string; boosted: boolean }[]
    const index = (d.index ?? {}) as { notes?: number; words?: number; build_ms?: number }
    body = (
      <>
        <p>
          Searched for:{' '}
          {list(d.words).length
            ? list(d.words).map((w) => (
                <span key={w} className={s.chip}>
                  {w}
                  {rarity[w] == null ? ' · in no note' : ` · rarity ${rarity[w]}`}
                </span>
              ))
            : 'nothing left after dropping prompt words'}
        </p>
        {list(d.dropped).length > 0 && <p className={s.muted}>Left out (how to answer, not what about): {list(d.dropped).join(', ')}</p>}
        <p className={s.muted}>
          Skills named in the question:{' '}
          {skills.length ? skills.map((k) => `${k.name}${k.boosted ? ' (boosted its notes)' : ''}`).join(', ') : 'none'}
        </p>
        <p className={s.muted}>
          {String(d.candidates)} notes matched a word; {String(d.below_cutoff)} scored under the cutoff ({String(d.cutoff)}).
          Index: {index.notes} notes, {index.words?.toLocaleString()} words, built in {index.build_ms} ms.
        </p>
      </>
    )
  } else if (t.step === 'prompt') {
    body = (
      <p className={s.muted}>
        Sent {list(d.notes_sent).join(', ') || 'no notes'} ({Number(d.chars).toLocaleString()} characters). Notes only:
        no exam questions or answers leave the server.
      </p>
    )
  } else if (t.step === 'model') {
    body = (
      <p className={s.muted}>
        {String(d.model)} · {String(d.input_tokens ?? '?')} in / {String(d.output_tokens ?? '?')} out
        {d.cost_usd != null ? ` · $${Number(d.cost_usd).toFixed(6)}` : ''}
        {d.cached ? ' · from cache' : ''}
        {d.fake ? ' · fake' : ''}
        {d.error ? ` · ${String(d.error)}` : ''}
      </p>
    )
  } else if (t.step === 'check') {
    body = (
      <p className={s.muted}>
        Cited: {list(d.cited).join(', ') || 'none'} · not cited: {list(d.not_cited).join(', ') || 'none'}
        {list(d.unknown).length > 0 && <span className={s.worse}> · cites notes it was not given: {list(d.unknown).join(', ')}</span>}
      </p>
    )
  }
  return (
    <li className={s.traceStep}>
      <div className={s.traceHead}>
        <strong>{t.label}</strong>
        <span className={s.nodeMeta}>{t.ms} ms</span>
      </div>
      {body}
    </li>
  )
}

function Source({ n }: { n: AskSource }) {
  return (
    <details id={`ask-${n.ref}`} className={s.source}>
      <summary>
        <span className={n.cited ? s.chipOk : s.chip}>{n.ref}</span> {n.name}
        <span className={s.nodeMeta}>
          {n.course ? ` · ${n.course}` : ''}
          {n.pages.length ? ` · pages ${n.pages.join(', ')}` : ''} · score {n.score}
          {n.cited ? ' · cited' : ' · not cited'}
        </span>
      </summary>
      <p className={s.muted}>Matched: {n.matched.join(', ')}</p>
      <pre className={s.reply}>{n.text}</pre>
    </details>
  )
}

export default function AskPanel({ onCalled }: { onCalled?: () => void }) {
  const [question, setQuestion] = useState(EXAMPLES[0]!)
  const [k, setK] = useState(4)
  const [fake, setFake] = useState(false)
  const [useCache, setUseCache] = useState(true)
  const [result, setResult] = useState<AskResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [refs, setRefs] = useState<Record<string, Reference>>({})
  const [saved, setSaved] = useState<string | null>(null)

  useEffect(() => {
    api.references().then(setRefs).catch(() => {})
  }, [])

  const key = `ask:${question.trim().toLowerCase().slice(0, 100)}`
  const reference = refs[key] as Reference<AskSnapshot> | undefined
  const compare = useMemo(() => {
    if (!reference || !result) return null
    const now = result.sources.map((n) => n.id)
    const before = reference.payload.sources
    return {
      added: now.filter((id) => !before.includes(id)),
      removed: before.filter((id) => !now.includes(id)),
      diff: wordDiff(reference.payload.answer, result.answer)
    }
  }, [reference, result])

  async function run(e?: React.FormEvent) {
    e?.preventDefault()
    if (!question.trim()) return
    setBusy(true)
    setError(null)
    setSaved(null)
    try {
      const r = await api.ask({ question, k, fake, model: null, use_cache: useCache })
      setResult(r)
      if (!r.ok) setError(r.error ?? 'The model call failed.')
      onCalled?.()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  async function setAsReference() {
    if (!result) return
    try {
      await api.setReference(key, 'ask', { answer: result.answer, sources: result.sources.map((n) => n.id) })
      setRefs(await api.references())
      setSaved('Saved as the reference for this question.')
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const given = new Set(result?.sources.map((n) => n.ref) ?? [])

  return (
    <section className={s.panel} aria-labelledby="ask-h">
      <div className={s.panelHead}>
        <h2 id="ask-h">Ask the Professor</h2>
        <p className={s.muted}>
          Answers from our notes only, with sources. Shows how the notes were found, what was sent to the model, and
          whether it cited them.
        </p>
      </div>

      <form className={s.formGrid} onSubmit={run}>
        <label className={`${s.field} ${s.wide}`}>
          <span>Question</span>
          <textarea rows={2} value={question} onChange={(e) => setQuestion(e.target.value)} />
        </label>
        <div className={`${s.chips} ${s.wide}`}>
          {EXAMPLES.map((q) => (
            <button key={q} type="button" className={s.secondary} onClick={() => setQuestion(q)}>
              {q}
            </button>
          ))}
        </div>
        <label className={s.field}>
          <span>Notes to send</span>
          <select value={k} onChange={(e) => setK(Number(e.target.value))}>
            {[2, 3, 4, 5, 6, 8].map((n) => (
              <option key={n} value={n}>
                up to {n}
              </option>
            ))}
          </select>
        </label>
        <div className={s.toggles}>
          <label className={s.check}>
            <input type="checkbox" checked={fake} onChange={(e) => setFake(e.target.checked)} />
            Fake model (free)
          </label>
          <label className={s.check}>
            <input type="checkbox" checked={useCache} onChange={(e) => setUseCache(e.target.checked)} />
            Use cache
          </label>
        </div>
        <div className={`${s.actions} ${s.wide}`}>
          <button className={s.primary} disabled={busy || !question.trim()}>
            {busy ? 'Asking…' : 'Ask'}
          </button>
        </div>
      </form>

      {error && <p className={s.error}>{error}</p>}

      {result && (
        <div className={s.result}>
          <div className={s.chips}>
            <span className={result.grounded ? s.chipOk : s.chipWarn}>
              {result.grounded ? `${result.sources.length} notes found` : 'No notes on this'}
            </span>
            {result.grounded && (
              <span className={result.citations.cited.length ? s.chipOk : s.chipWarn}>
                Cited {result.citations.cited.length} of {result.sources.length}
              </span>
            )}
            {result.citations.unknown.length > 0 && (
              <span className={s.chipBad}>Cites notes it wasn&apos;t given: {result.citations.unknown.join(', ')}</span>
            )}
            <span className={s.chip}>{result.total_ms} ms in all</span>
          </div>

          <h3>Answer</h3>
          <Answer text={result.answer} given={given} />

          <h3>Sources</h3>
          {result.sources.length ? (
            result.sources.map((n) => <Source key={n.id} n={n} />)
          ) : (
            <p className={s.muted}>No note matched well enough, so the model was told to say the notes don&apos;t cover it.</p>
          )}

          <h3>Trace</h3>
          <ol className={s.trace}>
            {result.trace.map((t) => (
              <TraceStep key={t.step} t={t} />
            ))}
          </ol>

          <details>
            <summary>Exact prompt sent to the model</summary>
            <h4>System</h4>
            <pre className={s.reply}>{result.prompt.system}</pre>
            <h4>User</h4>
            <pre className={s.reply}>{result.prompt.user}</pre>
          </details>

          <div className={s.refBox}>
            <h3>Reference</h3>
            <p className={s.muted}>Save this answer and its sources, then compare after the notes, search or prompt change.</p>
            <div className={s.actions}>
              <button className={s.secondary} onClick={setAsReference}>
                Set as reference
              </button>
            </div>
            {saved && <p className={s.okText}>{saved}</p>}
            {!reference && <p className={s.muted}>No reference saved for this question yet.</p>}
            {reference && compare && (
              <>
                <p className={s.muted}>Reference saved {new Date(reference.set_at).toLocaleString()}.</p>
                <p className={compare.added.length || compare.removed.length ? s.error : s.okText}>
                  {compare.added.length || compare.removed.length
                    ? `Sources changed: ${compare.added.length} new, ${compare.removed.length} gone`
                    : 'Same sources as the reference'}
                </p>
                {compare.added.length > 0 && <p className={`${s.mono} ${s.better}`}>+ {compare.added.join(', ')}</p>}
                {compare.removed.length > 0 && <p className={`${s.mono} ${s.worse}`}>− {compare.removed.join(', ')}</p>}
                <h4>Answer, word by word</h4>
                <p className={s.diff}>
                  {compare.diff.map((p, i) => (
                    <span key={i} className={p.kind === 'added' ? s.added : p.kind === 'removed' ? s.removed : undefined}>
                      {p.text}
                    </span>
                  ))}
                </p>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

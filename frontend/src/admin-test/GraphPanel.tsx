/**
 * Graph lookups: search the built skill graph (stream 4's files, read by the Professor server) and see one item's
 * place in it. Read-only. Click any item to open it. A lookup can be saved as a reference and compared after the
 * graph is rebuilt offline and reloaded.
 */
import { useEffect, useMemo, useState } from 'react'
import { api, type GraphDetail, type GraphInfo, type GraphLookup, type GraphNode, type NodeKind, type Reference } from './api'
import { graphChanges, type GraphSnapshot } from './compare'
import s from './admin-test.module.css'

const KIND_LABEL: Record<NodeKind, string> = {
  course: 'Course',
  topic: 'Topic',
  skill: 'Skill',
  goal: 'Goal',
  question: 'Question',
  note: 'Note'
}

const SEARCH_KINDS: (NodeKind | '')[] = ['', 'goal', 'course', 'topic', 'skill']

function snapshot(programme: string, r: GraphLookup): GraphSnapshot {
  const lists: Record<string, string[]> = {}
  for (const [name, l] of Object.entries(r.lists)) lists[name] = l.ids
  return { programme, id: r.node.id, label: r.node.label, lists }
}

function Item({ n, onOpen }: { n: GraphNode; onOpen: (id: string) => void }) {
  return (
    <li className={s.nodeItem}>
      <button className={s.linkBtn} onClick={() => onOpen(n.id)}>
        {n.label}
      </button>
      <span className={s.nodeMeta}>
        {KIND_LABEL[n.kind]}
        {n.course_id && n.kind !== 'course' ? ` · ${n.course_id}` : ''}
        {n.source_kind ? ` · ${n.source_kind}` : ''}
        {n.format ? ` · ${n.format}` : ''}
        {n.depth != null ? ` · step ${n.depth}` : ''}
        {n.difficulty != null ? ` · difficulty ${n.difficulty}/10` : ''}
        {n.w != null ? ` · w ${n.w}` : ''}
      </span>
    </li>
  )
}

/** The text and facts only the database holds: a question with its answer, a note's text, a skill's aliases. */
function Detail({ d }: { d: GraphDetail }) {
  const facts: [string, string][] = []
  if (d.source) facts.push(['Source', d.source])
  if (d.format) facts.push(['Format', d.format])
  if (d.difficulty != null) facts.push(['Difficulty', `${d.difficulty} / 10`])
  if (d.exam || d.year) facts.push(['Paper', [d.exam, d.year, d.number && `Q${d.number}`].filter(Boolean).join(' ')])
  if (d.marks != null) facts.push(['Marks', d.paper_marks != null ? `${d.marks} of ${d.paper_marks}` : String(d.marks)])
  if (d.pages?.length) facts.push(['Pages', d.pages.join(', ')])
  if (d.course_code) facts.push(['Code', d.course_code])
  if (d.programmes?.length) facts.push(['Programmes', d.programmes.join(', ').toUpperCase()])
  if (d.semester != null) facts.push(['Semester', String(d.semester)])
  if (d.course_type) facts.push(['Type', d.course_type])
  if (d.credits != null) facts.push(['Credits', String(d.credits)])
  if (d.has_lab != null) facts.push(['Lab', d.has_lab ? 'yes' : 'no'])
  if (d.aliases?.length) facts.push(['Also called', d.aliases.join(', ')])
  if (!facts.length && !d.text) return null
  return (
    <div className={s.detail}>
      {facts.length > 0 && (
        <dl className={s.stats}>
          {facts.map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      )}
      {d.stem && (
        <>
          <h4>Shared setup</h4>
          <pre className={s.reply}>{d.stem}</pre>
        </>
      )}
      {d.text && (
        <>
          <h4>{d.source || d.format ? 'Question' : 'Text'}</h4>
          <pre className={s.reply}>{d.text}</pre>
        </>
      )}
      {d.options && d.options.length > 0 && (
        <>
          <h4>Options</h4>
          <ol className={s.notes}>
            {d.options.map((o, i) => (
              <li key={i}>{o}</li>
            ))}
          </ol>
        </>
      )}
      {d.answer && (
        <>
          <h4>Answer</h4>
          <pre className={s.reply}>{d.answer}</pre>
        </>
      )}
      {d.solution && (
        <details>
          <summary>Worked solution</summary>
          <pre className={s.reply}>{d.solution}</pre>
        </details>
      )}
      {d.unsolvable && <p className={s.error}>No answer: {d.unsolvable}</p>}
    </div>
  )
}

export default function GraphPanel() {
  const [info, setInfo] = useState<GraphInfo | null>(null)
  const [programme, setProgramme] = useState('')
  const [q, setQ] = useState('')
  const [kind, setKind] = useState<NodeKind | ''>('')
  const [results, setResults] = useState<GraphNode[] | null>(null)
  const [lookup, setLookup] = useState<GraphLookup | null>(null)
  const [history, setHistory] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [refs, setRefs] = useState<Record<string, Reference>>({})
  const [saved, setSaved] = useState<string | null>(null)

  function applyInfo(i: GraphInfo) {
    setInfo(i)
    const first = i.programmes.find((x) => x.id === 'cse') ?? i.programmes[0]
    setProgramme((p) => (p && i.programmes.some((x) => x.id === p) ? p : first?.id ?? ''))
  }

  useEffect(() => {
    api.graph().then(applyInfo).catch((e: Error) => setError(e.message))
    api.references().then(setRefs).catch(() => {})
  }, [])

  async function search(e?: React.FormEvent) {
    e?.preventDefault()
    if (!programme || !q.trim()) return
    setError(null)
    try {
      setResults((await api.graphSearch(programme, q.trim(), kind || undefined)).results)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function open(id: string, push = true) {
    setBusy(true)
    setError(null)
    setSaved(null)
    try {
      const r = await api.graphNode(programme, id)
      if (push && lookup) setHistory((h) => [...h, lookup.node.id].slice(-20))
      setLookup(r)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  function back() {
    const prev = history[history.length - 1]
    if (!prev) return
    setHistory((h) => h.slice(0, -1))
    void open(prev, false)
  }

  async function reload() {
    setError(null)
    try {
      applyInfo(await api.graphReload())
      if (lookup) await open(lookup.node.id, false)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const testKey = lookup ? `graph:${programme}:${lookup.node.id}` : ''
  const reference = refs[testKey] as Reference<GraphSnapshot> | undefined
  const changes = useMemo(() => {
    if (!lookup || !reference || reference.kind !== 'graph') return null
    return graphChanges(reference.payload, snapshot(programme, lookup))
  }, [lookup, reference, programme])
  const changed = changes?.some((c) => c.added.length || c.removed.length || c.before !== c.after) ?? false

  async function setAsReference() {
    if (!lookup) return
    try {
      await api.setReference(testKey, 'graph', snapshot(programme, lookup))
      setRefs(await api.references())
      setSaved('Saved this lookup as the reference.')
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const prog = info?.programmes.find((p) => p.id === programme)

  return (
    <section className={s.panel} aria-labelledby="graph-h">
      <header className={s.panelHead}>
        <h2 id="graph-h">Graph lookups</h2>
        <p className={s.muted}>The skill graph the backend uses. Search, then click anything to open it.</p>
      </header>

      {info && (
        <div className={s.chips}>
          <span className={info.loaded ? s.chipOk : s.chipBad}>
            {info.loaded ? (info.source === 'postgres' ? 'Reading Postgres' : 'Reading graph files') : 'No graph loaded'}
          </span>
          {prog && (
            <span className={s.chip}>
              {prog.counts.skill.toLocaleString()} skills · {prog.counts.topic.toLocaleString()} topics ·{' '}
              {prog.counts.goal} goals · {prog.counts.question.toLocaleString()} questions · {prog.counts.note.toLocaleString()} notes
            </span>
          )}
          {info.load_ms != null && <span className={s.chip}>Read in {info.load_ms} ms</span>}
          <button className={s.secondary} onClick={reload}>
            {info.source === 'postgres' ? 'Recount' : 'Reload files'}
          </button>
        </div>
      )}
      {info?.error && <p className={s.error}>{info.error}</p>}

      <form className={s.searchRow} onSubmit={search}>
        <label className={s.field}>
          <span>Programme</span>
          <select id="kg-programme" value={programme} onChange={(e) => setProgramme(e.target.value)}>
            {(info?.programmes ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.id === 'all' ? 'CSE + AIDS' : p.id.toUpperCase()}
              </option>
            ))}
          </select>
        </label>
        <label className={s.field}>
          <span>Search</span>
          <input id="kg-q" value={q} placeholder="merge sort, software engineer…" onChange={(e) => setQ(e.target.value)} />
        </label>
        <label className={s.field}>
          <span>Kind</span>
          <select id="kg-kind" value={kind} onChange={(e) => setKind(e.target.value as NodeKind | '')}>
            {SEARCH_KINDS.map((k) => (
              <option key={k} value={k}>
                {k ? KIND_LABEL[k] : 'Any'}
              </option>
            ))}
          </select>
        </label>
        <button className={s.primary} type="submit" disabled={!programme || !q.trim()}>
          Search
        </button>
      </form>

      {error && <p className={s.error} role="alert">{error}</p>}

      {results && (
        <div>
          <h4>{results.length ? `${results.length} found` : 'Nothing found'}</h4>
          <ul className={s.nodeList}>
            {results.map((n) => (
              <Item key={n.id} n={n} onOpen={(id) => void open(id)} />
            ))}
          </ul>
        </div>
      )}

      {lookup && (
        <div className={s.result} aria-busy={busy}>
          <div className={s.chips}>
            <span className={s.chipOk}>{KIND_LABEL[lookup.node.kind]}</span>
            {lookup.node.status && <span className={s.chipWarn}>{lookup.node.status}</span>}
            {lookup.node.source && <span className={s.chip}>from {lookup.node.source}</span>}
            <span className={s.chip}>Lookup {lookup.lookup_ms} ms</span>
            {history.length > 0 && (
              <button className={s.secondary} onClick={back}>
                Back
              </button>
            )}
          </div>
          <h3>{lookup.node.label}</h3>
          <p className={`${s.muted} ${s.mono}`}>{lookup.node.id}</p>
          {lookup.path.length > 0 && (
            <p className={s.crumbs}>
              {lookup.path.map((n, i) => (
                <span key={n.id}>
                  {i > 0 && ' › '}
                  <button className={s.linkBtn} onClick={() => void open(n.id)}>
                    {n.label}
                  </button>
                </span>
              ))}
            </p>
          )}

          {lookup.detail && <Detail d={lookup.detail} />}

          {lookup.by_weight && lookup.by_weight.length > 0 && (
            <p className={s.muted}>
              By how much each skill matters:{' '}
              {lookup.by_weight.map((b) => `${b.skills} at ${b.w}`).join(' · ')}
            </p>
          )}

          {lookup.by_course && lookup.by_course.length > 0 && (
            <details open>
              <summary>Skills by course ({lookup.by_course.length} courses)</summary>
              <ul className={s.inlineList}>
                {lookup.by_course.map((c) => (
                  <li key={c.course_id}>
                    <button className={s.linkBtn} onClick={() => void open(c.course_id)}>
                      {c.course_id}
                    </button>{' '}
                    {c.skills}
                  </li>
                ))}
              </ul>
            </details>
          )}

          {Object.entries(lookup.lists).map(([name, l]) => (
            <details key={name} open={l.count > 0 && l.count <= 12}>
              <summary>
                {name} ({l.count.toLocaleString()})
              </summary>
              {l.count === 0 ? (
                <p className={s.muted}>None.</p>
              ) : (
                <>
                  <ul className={s.nodeList}>
                    {l.items.map((n) => (
                      <Item key={n.id} n={n} onOpen={(id) => void open(id)} />
                    ))}
                  </ul>
                  {l.count > l.items.length && (
                    <p className={s.muted}>Showing the first {l.items.length} of {l.count.toLocaleString()}.</p>
                  )}
                </>
              )}
            </details>
          ))}

          <div className={s.refBox}>
            <h3>Reference</h3>
            <p className={s.muted}>Save this lookup, then compare after the graph is rebuilt and reloaded.</p>
            <div className={s.actions}>
              <button className={s.secondary} onClick={setAsReference}>
                Set as reference
              </button>
            </div>
            {saved && <p className={s.okText}>{saved}</p>}
            {!reference && <p className={s.muted}>No reference saved for this item yet.</p>}
            {reference && changes && (
              <>
                <p className={changed ? s.error : s.okText}>
                  {changed ? 'Changed since the reference' : 'Same as the reference'} (saved{' '}
                  {new Date(reference.set_at).toLocaleString()}).
                </p>
                <table className={s.table}>
                  <thead>
                    <tr><th>List</th><th>Reference</th><th>Now</th><th>Added</th><th>Removed</th></tr>
                  </thead>
                  <tbody>
                    {changes.map((c) => (
                      <tr key={c.list}>
                        <td>{c.list}</td>
                        <td className={s.numCell}>{c.before ?? 'none'}</td>
                        <td className={s.numCell}>{c.after ?? 'gone'}</td>
                        <td className={`${s.mono} ${c.added.length ? s.better : ''}`}>
                          {c.added.length ? c.added.slice(0, 8).join(', ') + (c.added.length > 8 ? ` +${c.added.length - 8}` : '') : '—'}
                        </td>
                        <td className={`${s.mono} ${c.removed.length ? s.worse : ''}`}>
                          {c.removed.length
                            ? c.removed.slice(0, 8).join(', ') + (c.removed.length > 8 ? ` +${c.removed.length - 8}` : '')
                            : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

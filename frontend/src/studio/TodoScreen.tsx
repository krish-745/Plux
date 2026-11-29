'use client'
/** #todo/<id>: the brief for one view PRD v2 needs, not a design. What's there, what's lacking, which rows it serves. */
import { PLACES, viewById } from './plan'

export default function TodoScreen() {
  const id = location.hash.split('/')[1] ?? ''
  const hit = viewById(id)
  if (!hit)
    return (
      <main className="studio">
        <p className="st-empty">
          No view called “{id}”. <a href="#studio/plan">See the whole plan</a>
        </p>
      </main>
    )
  const { place, view } = hit
  const i = place.views.indexOf(view)
  const prev = place.views[i - 1]
  const next = place.views[i + 1]
  const open = place.screen && !view.status.startsWith('Missing') ? `#${place.screen}` : null

  return (
    <main className="studio todo">
      <p className="st-kicker">
        {place.label}
        {place.isNew && <span className="st-chip new">New place</span>} · {i + 1} of {place.views.length}
      </p>
      <h1>{view.name}</h1>
      <div className="st-chips">
        <span className={`st-chip s-${view.status.split(' ')[0]!.toLowerCase()}`}>{view.status}</span>
        <span className="st-chip">Priority {view.pri}</span>
      </div>
      <section className="st-brief">
        <h2>What it needs</h2>
        <p>{view.lacking}</p>
        <h2>Requirements</h2>
        <p className="st-rows">{view.rows}</p>
      </section>
      <nav className="st-step" aria-label="Other views in this place">
        {prev ? <a href={`#todo/${prev.id}`}>← {prev.name}</a> : <span />}
        {open && <a className="pill small" href={open}>Open what exists</a>}
        {next ? <a href={`#todo/${next.id}`}>{next.name} →</a> : <span />}
      </nav>
      <p className="st-foot">
        Brief only, nothing drawn yet. Source: <code>ops/design-gaps-prd-v2.md</code>. {PLACES.reduce((n, p) => n + p.views.length, 0)} views in the
        plan. <a href="#studio/plan">See them all</a>
      </p>
    </main>
  )
}

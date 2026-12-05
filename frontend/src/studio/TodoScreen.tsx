'use client'
/** #todo/<id>: the brief for one view PRD v2 needs, not a design. What's there, what's lacking, which rows it serves. */
import { PLACES, viewById } from './plan'

/* Views built since plan.ts was generated (plan.ts is regenerated from the gap note, so this lives here). */
const BUILT: Record<string, { href: string; note: string }> = {
  'arena-arena-home': { href: '#arena', note: 'Built on /mvp: the next mock, rooms for the goal, past results' },
  'arena-timed-mock': { href: '#arena/mock', note: 'Built on /mvp: flag during, Save after, a sprint on a weak score' },
  'arena-practice-hints': { href: '#arena/practice/trees', note: 'Built on /mvp: nudge, worked step, just show me; source on every question' },
  'arena-voice-mock-interview': { href: '#arena/room/tech', note: 'Built on /mvp: step-out line, hold to talk, cut in, text mode, report with quotes' },
  'arena-role-play-viva-answer-writing-teach-back': { href: '#arena/room/pitch', note: 'Role play and viva built on /mvp (12-turn cap, rubric report). Answer writing and teach-back not yet' },
  'notebook-course-notebook-slice-a': { href: '#notebook/ds', note: 'Built on /mvp: blocks filed by skill, mastery dots, empty state, mock saves' },
  'notebook-plux-s-edits-as-a-diff': { href: '#notebook/ds', note: 'Built on /mvp: margin diff, Accept, Edit, Decline, Undo, history' },
  'notebook-make-me-notes-cheat-sheet': { href: '#notebook/ds/sheet', note: 'Cheat sheet built on /mvp. “Make me notes” drafts not yet' }
}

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
  const built = BUILT[view.id]
  const open = view.open ?? (built ? built.href : place.screen && !view.status.startsWith('Missing') ? `#${place.screen}` : null)

  return (
    <main className="studio todo">
      <p className="st-kicker">
        {place.label}
        {place.isNew && <span className="st-chip new">New place</span>} · {i + 1} of {place.views.length}
      </p>
      <h1>{view.name}</h1>
      <div className="st-chips">
        <span className={`st-chip s-${view.status.split(' ')[0]!.toLowerCase()}`}>{view.status}</span>
        <span className="st-chip">Wiring: {view.wiring}</span>
        {built && <span className="st-chip s-exists">Built</span>}
      </div>
      {built && <p className="st-built">{built.note}</p>}
      <section className="st-brief">
        <h2>What it needs</h2>
        <p>{view.lacking}</p>
        <h2>Requirements</h2>
        <p className="st-rows">{view.rows}</p>
        {view.backend && (
          <>
            <h2>Backend</h2>
            <p>{view.backend}</p>
          </>
        )}
      </section>
      <nav className="st-step" aria-label="Other views in this place">
        {prev ? <a href={`#todo/${prev.id}`}>← {prev.name}</a> : <span />}
        {open && <a className="pill small" href={open}>{built ? 'Open the page' : 'Open what exists'}</a>}
        {next ? <a href={`#todo/${next.id}`}>{next.name} →</a> : <span />}
      </nav>
      <p className="st-foot">
        Source: <code>src/studio/status.json</code>, checked {place.checked}. {PLACES.reduce((n, p) => n + p.views.length, 0)} features in the
        checklist. <a href="#studio/plan">See them all</a>
      </p>
    </main>
  )
}

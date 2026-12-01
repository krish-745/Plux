/**
 * Two Notebook parts (PRD v2 §3.15):
 *   LiveScene   NB-02, R-179: a saved scene draws again from the checked stock scene, and its question still checks.
 *               Practice only: answering here never logs evidence (NB-06, R-185).
 *   NotesDraft  NB-09, R-186: "Make me notes" as one proposal. Weak skills first, every line cited to a class note, a
 *               skill with no notes says so, and Decline leaves nothing behind.
 */
import { useState } from 'react'
import { Claim, MasteryDot } from '@/base/ds/Notebook'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { componentOf } from '@/scenes/components'
import SceneView from '@/scenes/SceneView'
import { stockFor } from '@/scenes/stock'
import { SOURCES, acceptNotes, declineNotes, notes } from './notebook'
import './notebook-more.css'

export function LiveScene({ card }: { card: string }) {
  const scene = stockFor(card)
  const [pick, setPick] = useState<string | null>(null)
  if (!scene) return <p className="nb-live-miss">This scene’s lesson isn’t on this device any more. The line above is what you saved.</p>
  const ask = scene.beats.find((b) => b.ask)?.ask
  const c = componentOf<never>(scene.kind)
  const data = scene.data as never
  const parts = c.parts(data)
  if (!ask) return null
  const options = c.options(data, ask)
  const right = c.answer(data, ask)
  const points = c.points?.(data, ask) ?? null
  const taps = !pick && points ? options.map((o) => ({ ...o, parts: points[o.id] ?? [] })) : []
  const shown = new Set(parts.filter((p) => p.t !== 'slot' || !pick).map((p) => p.id))
  return (
    <div className="nb-live" data-req="R-179">
      <SceneView parts={parts} shown={shown} marked={new Set()} lit={new Set(pick ? c.shows(data, ask) : [])} taps={taps} onTap={setPick} title={`${c.name}: ${scene.title}`} />
      <div className="nb-live-ask">
        <p>{ask.prompt}</p>
        {!points && !pick && (
          <div className="chips-row">
            {options.map((o) => (
              <button key={o.id} type="button" className="chip" onClick={() => setPick(o.id)}>
                {o.label}
              </button>
            ))}
          </div>
        )}
        {pick && (
          <p className={cx('nb-live-say', { right: pick === right })} role="status">
            {pick === right ? 'Right. Practice from your notebook, so it doesn’t count as proof.' : c.why(data, ask, pick)}{' '}
            <button type="button" className="b-quiet" onClick={() => setPick(null)}>
              Try again
            </button>
          </p>
        )}
      </div>
    </div>
  )
}

export function NotesDraft() {
  useTrack(notes)
  const d = notes.draft
  if (!d) return null
  const lines = d.parts.reduce((n, p) => n + p.lines.length, 0)
  return (
    <section className="nb-draft an-raised" aria-label="Plux’s draft notes" data-req="R-186">
      <header>
        <h2>{d.title}</h2>
        <p>
          A draft from your class notes, weak skills first. {lines} {lines === 1 ? 'line' : 'lines'}, each from a lecture. Nothing is filed until you accept.
        </p>
      </header>
      <ol className="nb-draft-parts">
        {d.parts.map((p) => (
          <li key={p.skill}>
            <h3>
              {p.skill} <MasteryDot m={p.mastery} />
            </h3>
            {p.lines.length ? (
              p.lines.map((l) => (
                <p key={l.cite}>
                  <Claim src={SOURCES[l.cite]!}>{l.text}</Claim>
                </p>
              ))
            ) : (
              <p className="nb-draft-none">No class notes on {p.skill} yet, so nothing to draft. Add a lecture’s notes and ask again.</p>
            )}
          </li>
        ))}
      </ol>
      <div className="row">
        <button type="button" className="pill accent" disabled={!lines} onClick={() => acceptNotes()}>
          <Icon name="check" size={14} /> Accept and file
        </button>
        <button type="button" className="pill ghosted" onClick={declineNotes}>
          Decline
        </button>
      </div>
    </section>
  )
}

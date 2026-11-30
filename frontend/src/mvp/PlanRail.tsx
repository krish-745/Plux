/**
 * Plan's left rail on /mvp: who this journey is for, how far along it is, what to do next, and each branch as a level
 * being cleared. It stays put while the views on the right change, so every view answers "where am I" the same way.
 * Readiness is a dot meter in the look's ASCII grain: filled dots are proven, amber rings are the forecast range.
 * Its classes are `mv-goal-*`, not `mv-ready`: Arena's ready room owns that name, and sharing it once pushed the
 * number 10vh down and folded the meter to nothing.
 */
import './goal-card.css'
import type { CSSProperties } from 'react'
import Icon from '@/base/Icon'
import Tabs from '@/base/Tabs'
import { cx } from '@/base/cx'
import { activeBranches, goalName, journey, persona, readiness, skillsOf } from '@/base/journey'
import { useTrack } from '@/base/store'
import { stockFor } from '@/scenes/stock'
import { forecast, log } from './log'
import { NEXT_GAP, candidates, exploring, rank, wordsFor } from './next'
import { JOURNEY_NAME } from './readiness'

const DOTS = 40

export default function PlanRail({ onBranch, onJourney }: { onBranch: (id: string) => void; onJourney: (id: string) => void }) {
  useTrack(journey, log)
  const p = persona()
  const ready = readiness()
  const f = forecast(ready)
  const next = rank(candidates(), NEXT_GAP.minutes, exploring())[0]
  const words = next && wordsFor(next)
  const filled = Math.round((ready / 100) * DOTS)
  const lo = Math.round((f.lo / 100) * DOTS)
  const hi = Math.round((f.hi / 100) * DOTS)
  const journeys = exploring() ? (['sde', 'pm'] as const) : null

  return (
    <aside className="mv-rail" aria-label="Your journey">
      {journeys && (
        <div className="mv-rail-journeys" data-req="PLAN-01">
          <Tabs label="Journey" options={journeys.map((id) => ({ id, label: JOURNEY_NAME[id] }))} value={journey.personaId} quiet onChange={onJourney} />
        </div>
      )}

      <div className="mv-rail-goal">
        <h2>{goalName()}</h2>
        <p>
          {p.aim}, by {p.by}
        </p>
      </div>

      <div className="mv-goal-ready" data-req="PLAN-05">
        <p className="mv-goal-now">
          <b>
            {ready}
            <span>%</span>
          </b>
          <span>ready now</span>
        </p>
        <span className="mv-goal-dots" role="img" aria-label={`${ready}% ready now. Likely ${f.lo} to ${f.hi}% by ${f.by}.`}>
          {Array.from({ length: DOTS }, (_, i) => (
            <i key={i} data-s={i < filled ? 'on' : i >= lo && i < hi ? 'likely' : undefined} style={{ '--i': i } as CSSProperties} />
          ))}
        </span>
        <p className="mv-goal-likely">
          <i aria-hidden="true" />
          <span>
            Likely <em>{f.lo}–{f.hi}%</em> by {f.by}
            <small>at 6 hours a week</small>
          </span>
        </p>
      </div>

      {next && words && (
        <a className="pill accent block mv-rail-go" href={stockFor(next.id) ? `#board/${next.id}` : '#board'}>
          <span>
            <small>Next</small>
            {words.title}
          </span>
          <Icon name="arrow" size={18} />
        </a>
      )}

      <nav className="mv-rail-branches" aria-label="Branches">
        {activeBranches().map((b) => {
          const cards = skillsOf(b).filter((s) => s.weight !== 'stretch')
          const done = cards.filter((s) => s.proof === 'proven').length
          return (
            <button key={b.id} type="button" className={cx('mv-rail-branch', { done: done === cards.length })} onClick={() => onBranch(b.id)}>
              <b>{b.t}</b>
              <span className="mv-rail-pips" aria-hidden="true">
                {cards.map((s) => (
                  <i key={s.id} data-p={s.proof} />
                ))}
              </span>
              <small aria-label={`${done} of ${cards.length} proven`}>
                {done}/{cards.length}
              </small>
            </button>
          )
        })}
      </nav>
    </aside>
  )
}

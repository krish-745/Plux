'use client'
/**
 * Arena kit v2: a run as a strip of ticks, the sprint's whole set in one line (M21: 80 in 8). Each tick is one item:
 * blank until reached, paper when right, the amber edge when wrong, a sunk dot when skipped. The current one is
 * outlined. The strip fills like the tape's cells, so a sprint reads as the same match.
 *
 * `ghost` is the student's own best run, laid under theirs once the run is over (never during, so it can't rush them).
 * It scans in left to right, one tick after another, the way the tape scans the opponent's side.
 */
import type { CSSProperties } from 'react'
import './arena-kit.css'

export type Tick = 'blank' | 'right' | 'wrong' | 'skip'

function Row({ ticks, at, ghost }: { ticks: Tick[]; at?: number; ghost?: boolean }) {
  return (
    <ol className="ak-run-row" data-ghost={ghost ? '' : undefined} style={{ '--n': ticks.length } as CSSProperties} aria-hidden="true">
      {ticks.map((t, i) => <li key={i} className="ak-tick" data-t={t} data-at={i === at ? '' : undefined} style={ghost ? ({ '--i': i } as CSSProperties) : undefined} />)}
    </ol>
  )
}

const tally = (ticks: Tick[]) => {
  const c = { right: 0, wrong: 0, skip: 0 }
  ticks.forEach((t) => { if (t !== 'blank') c[t]++ })
  return c
}

export function RunStrip({ ticks, at, ghost, mine = 'This run', best = 'Your best' }: { ticks: Tick[]; at?: number; ghost?: Tick[]; mine?: string; best?: string }) {
  const c = tally(ticks)
  const g = ghost && tally(ghost)
  return (
    <figure className="ak-run" aria-label={`${mine}: ${c.right} right, ${c.wrong} wrong, ${c.skip} skipped${g ? `. ${best}: ${g.right} right, ${g.wrong} wrong` : ''}`}>
      {ghost && <figcaption className="ak-run-cap">{mine}</figcaption>}
      <Row ticks={ticks} at={at} />
      {ghost && (
        <>
          <figcaption className="ak-run-cap is-ghost">{best}</figcaption>
          <Row ticks={ghost} ghost />
        </>
      )}
    </figure>
  )
}

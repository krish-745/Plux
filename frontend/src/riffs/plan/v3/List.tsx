/**
 * Today's plan as a list (6 Dec): the same week the Week view stacks, read top to bottom. Today first, each session with
 * its minutes and a Start. Only today: the other days are on This week. The trail stays; a toggle on Today switches between the two.
 */
import { goPlace } from '@/base/placeNav'
import { boardPlace } from '@/live/href'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import type { Sess } from './data'
import { days, plan } from './state'

const WORD: Record<Sess['kind'], string> = { review: 'Review', practice: 'Practice', new: 'New', revision: 'Revision' }
/* only a topic the Board draws a lesson for opens the Board; any other practises in the Arena (live/href boardPlace) */
const board = (card?: string) => void goPlace(boardPlace(card))
const mins = (ss: Sess[]) => ss.reduce((a, s) => a + s.m, 0)

function Row({ s, start }: { s: Sess; start?: boolean }) {
  return (
    <li className="pl-li">
      <span className="pl-li-kind">{WORD[s.kind] ?? 'Session'}</span>
      <span className="pl-li-t" title={s.t}>{s.t}</span>
      <span className="pl-li-m">{s.at ? `${s.at} · ` : ''}{s.m} min</span>
      {start && <button type="button" className="pill small ghosted pl-li-go" onClick={() => board(s.card)} aria-label={`Start ${s.t}`}>Start</button>}
    </li>
  )
}

export default function PlanList() {
  useTrack(plan)
  const ds = days()
  const first = ds[0] // today only: the week has its own page (This week)
  return (
    <div className="pl-plan" aria-label="Your plan as a list">
      {first && (
        <section className="pl-plan-day now">
          <header className="pl-plan-h"><b>{first.d}<span> {first.date}</span></b>{first.label && <em className={cx('pl-plan-tag', first.label.kind)}>{first.label.word}</em>}
            <span className="pl-plan-sum">{first.sessions.length ? `${first.sessions.length} ${first.sessions.length === 1 ? 'session' : 'sessions'} · ${mins(first.sessions)} min` : ''}</span></header>
          {first.busy && <p className="pl-faint pl-plan-busy">{first.busy}</p>}
          {first.sessions.length ? <ul className="pl-plan-ul">{first.sessions.map((s) => <Row key={s.id} s={s} start />)}</ul>
            : <p className="pl-faint pl-plan-empty">Nothing planned for today.</p>}
        </section>
      )}
    </div>
  )
}

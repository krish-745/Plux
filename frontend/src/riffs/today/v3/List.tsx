/**
 * Today as a plain list (6 Dec): the same plan the wheel deals, read top to bottom. Today's step and sessions first, each
 * with its minutes and a Start. Only today: the other days are on Plan's This week. The wheel stays; a toggle above the
 * hero switches between the two (Today.tsx), so nothing on the wheel is lost.
 */
import type { ReactNode } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { goPlace } from '@/base/placeNav'
import { KIND } from './data'
import type { RawDay } from './live'
import { boardHref, dealt, liveOn, onBoard, stepNone, stepOf, today } from './state'

type Item = { id: string; t: string; m?: number; word: string; topic?: string; done?: boolean }

const WORD: Record<RawDay['sessions'][number]['kind'], string> = { review: 'Review', practice: 'Practice', new: 'New', revision: 'Revision' }
const sum = (xs: Item[]) => xs.reduce((a, x) => a + (x.m ?? 0), 0)

/** today's rows: the step the planner picked first, then the day's other planned sessions (the step's topic once) */
function todayItems(day: RawDay | undefined): Item[] {
  const s = today
  const out: Item[] = []
  if (!stepNone(s)) {
    const st = stepOf(s)
    out.push({ id: 'step', t: st.title, m: st.min, word: 'Next step', topic: st.topic, done: s.stepDone })
  }
  if (day) {
    for (const x of day.sessions) if (x.card !== out[0]?.topic) out.push({ id: x.id, t: x.t, m: x.m, word: WORD[x.kind] ?? 'Session', topic: x.card })
  } else {
    for (const c of dealt(s)) out.push({ id: c.id, t: c.title, word: KIND[c.kind].word, topic: c.topic })
  }
  return out
}

function Row({ x, start }: { x: Item; start?: boolean }) {
  return (
    <li className={cx('td-li', x.done && 'done')}>
      <span className="td-li-kind">{x.word}</span>
      <span className="td-li-t">{x.t}</span>
      {x.m != null && <span className="td-li-m">{x.m} min</span>}
      {start && (x.done ? <span className="td-li-done"><Icon name="check" size={14} />Done</span>
        : <button type="button" className="pill small ghosted td-li-go" onClick={() => void goPlace(boardHref(x.topic))} aria-label={`${onBoard(x.topic) ? 'Start' : 'Practise'} ${x.t}`}>{onBoard(x.topic) ? 'Start' : 'Practise'}</button>)}
    </li>
  )
}

/** `children` (the step's Start panel) sits right under today, before the days ahead */
export default function DayList({ children }: { children?: ReactNode }) {
  useTrack(today)
  const lv = liveOn(today) && today.live.week.on ? today.live.week : null
  const mine = todayItems(lv?.days.find((d) => d.on === lv.today))
  return (
    <div className="td-plan" aria-label="Your plan as a list">
      <section className="td-plan-day now">
        <header className="td-plan-h"><b>Today</b>{mine.length > 0 && <span>{mine.length} {mine.length === 1 ? 'step' : 'steps'}{sum(mine) ? ` · ${sum(mine)} min` : ''}</span>}</header>
        {mine.length ? <ul className="td-plan-ul">{mine.map((x) => <Row key={x.id} x={x} start />)}</ul>
          : <p className="td-faint td-plan-empty">Nothing planned for today.</p>}
      </section>
      {children}
    </div>
  )
}

/**
 * The rest of Today on /mvp, drawn from rhythm.ts (every rule lives there, with tests):
 *
 *   StopDay      ECO-06: the day's minutes are spent. The day, said once, and only a small "Keep going".
 *   BookNext     REM-02: "Next: {moment}, {mins} minutes?" downloads a calendar file. Made in the browser.
 *   Continuity   KNW-20, 21, 28: one line after the door question, picked by code, answered with chips, once.
 *   ExamTile     EXM-02: the countdown in the header, only to a real date; asks for the date it doesn't have.
 *   PackShelf    PACK-01 to 09: bronze, silver and gold, charging on proof-days; hold one to see what's inside.
 *   Reckoning    OUT-13, KNW-25: last week as seven days, what changed, one pattern, "anything outside?".
 *   Weather      OUT-12: "Slammed this week" drops the day to 5 minutes and names what slips. Undo puts it back.
 */
import { GlassTicker, toast } from '@/base/glass'
import { RollingNumber } from '@/base/motion/RollingNumber'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { placeHref } from '@/base/places'
import { activeSkills, journey } from '@/base/journey'
import { useTrack } from '@/base/store'
import { feel } from '@/base/theme'
import { week } from './deck'
import { dayLabel, log } from './log'
import { ProtoPicker, useVariant } from './ProtoPicker'
import { openPack } from './holo/Pack'
import { WeekRing } from './Today'
import {
  DOSE,
  DOW_PLURAL,
  TIERS,
  allProofDays,
  answerLine,
  calmAgain,
  chargeOf,
  continuityLine,
  countdown,
  type Exam,
  downloadIcs,
  icsFor,
  nextExam,
  packs,
  packsQuiet,
  reckoning,
  rhythm,
  setExamDay,
  slammed,
  slips,
  smallDecks,
  stopLine,
  undated,
  unopened,
  weather,
  weekStart,
  exams,
  followUps,
  type Line,
  type Pack
} from './rhythm'
import './today-more.css'

/* ── ECO-06 the stop line, and REM-02 booking the next one ── */
export function BookNext({ minutes }: { minutes: number }) {
  useTrack(rhythm)
  const [booked, setBooked] = useState(false)
  const book = () => {
    downloadIcs(icsFor(log.today + 1, rhythm.moment, minutes, `${location.origin}${placeHref('today')}`))
    setBooked(true)
  }
  return (
    <p className="r-book" data-req="REM-01 REM-02">
      {booked ? (
        <>
          <Icon name="check" size={16} /> Booked for {dayLabel(log.today + 1)}, {rhythm.moment}.
        </>
      ) : (
        <button className="r-book-btn" onClick={book}>
          <Icon name="calendar" size={18} />
          Next: {rhythm.moment}, {minutes} minutes?
        </button>
      )}
    </p>
  )
}

const STOP_VARIANTS = ['Close', 'Banner'] as const
/** The day is done. One object (the week's ring), the day in one line, the booking, and only a small "Keep going". */
export function StopDay({ minutes }: { minutes: number }) {
  useTrack(rhythm, week)
  const [v, setV] = useVariant(STOP_VARIANTS, 'stop')
  const keep = () => (rhythm.keepGoing = true)
  return (
    <section className={cx('r-stop', `v-${v.toLowerCase()}`)} aria-label="That’s the day" data-req="ECO-06">
      {v === 'Close' && <WeekRing size={88} />}
      <h1>{stopLine()}</h1>
      <p className="r-stop-sub">
        {allProofDays().filter((d) => d >= weekStart(log.today)).length} of {week.target} days this week.
      </p>
      <BookNext minutes={minutes} />
      <button className="b-quiet r-keep" onClick={keep}>
        Keep going
      </button>
      <ProtoPicker label="Stop line" names={STOP_VARIANTS} value={v} onChange={setV} />
    </section>
  )
}

/* ── KNW-20, 21, 28: the one continuity line ── */
export function Continuity({ comeback }: { comeback: boolean }) {
  useTrack(rhythm, followUps, exams)
  const [line] = useState<Line | null>(() => continuityLine(log.today, comeback))
  const [reply, setReply] = useState<string | null>(null)
  if (!line) return null
  return (
    <div className={cx('r-line', { done: !!reply })} role="group" aria-label="Plux follows up" data-req="KNW-20 KNW-21 KNW-28">
      <p className="r-line-say">{reply ?? line.text}</p>
      {!reply && (
        <div className="r-chips">
          {line.chips.map((c) => (
            <button key={c} className="pill small" onClick={(e) => (setReply(answerLine(line, c)), feel(c === 'Shaky' || c === '0' ? 'replan' : 'saved', e.currentTarget))}>
              {c}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

/* ── EXM-02: the countdown in the header ── */
/** Day 0 is a Thursday (log.ts); weeks start on Monday. */
const weekday = (day: number) => (((day + 3) % 7) + 7) % 7
const WEEK = ['M', 'T', 'W', 'T', 'F', 'S', 'S']

/**
 * The countdown's popover is one object: the weeks until the exam as day cells, the way Arena and You draw time.
 * Today is outlined, each dated exam sits on its own day with its short name, days gone are sunk. A course still
 * missing its date asks right on the calendar: tap its day (no date field), and the toast can undo it.
 */
function ExamWeeks({ ask, onPicked }: { ask: Exam | null; onPicked?: () => void }) {
  const today = log.today
  const start = today - weekday(today)
  const last = Math.max(today + 20, ...exams.list.filter((e) => e.day !== null).map((e) => e.day!))
  const weeks = Math.min(6, Math.ceil((last - start + 1) / 7))
  const on = (d: number) => exams.list.find((e) => e.day === d)
  const pick = (d: number) => {
    if (!ask) return
    setExamDay(ask.course, d)
    onPicked?.()
    toast(`${ask.short} ${ask.kind}, ${dayLabel(d)}`, { action: { label: 'Undo', onAction: () => { ask.day = null } } })
  }
  return (
    <div className="r-weeks" data-ask={ask ? '' : undefined} role="grid" aria-label={ask ? `Pick the day of your ${ask.short} ${ask.kind}` : 'The weeks until your exams'}>
      {WEEK.map((w, i) => <span key={i} className="r-weeks-wd" aria-hidden="true">{w}</span>)}
      {Array.from({ length: weeks * 7 }, (_, i) => {
        const d = start + i
        const e = on(d)
        const past = d < today
        const label = `${dayLabel(d)}${e ? `, ${e.short} ${e.kind}` : ''}`
        return ask && !past && !e ? (
          <button key={d} type="button" className="r-day" data-today={d === today ? '' : undefined} aria-label={label} data-tip={dayLabel(d)} onClick={() => pick(d)} />
        ) : (
          <span key={d} className="r-day" data-past={past ? '' : undefined} data-today={d === today ? '' : undefined} data-exam={e ? '' : undefined} aria-label={label} data-tip={e ? `${e.short} ${e.kind}, ${dayLabel(d)}` : undefined}>
            {e?.short}
          </span>
        )
      })}
    </div>
  )
}

export function ExamTile() {
  useTrack(exams, log)
  /* progressive: the pop is the countdown and one way on; the weeks open only to date a paper that has no day yet */
  const [picking, setPicking] = useState(false)
  const next = nextExam()
  const ask = undated()
  if (!next && !ask) return null
  const days = next ? next.day! - log.today : null
  return (
    <span className="m-exam" tabIndex={0} data-req="EXM-02" onMouseLeave={() => setPicking(false)}>
      <Icon name="flag" bold size={18} />
      <b>{days === null || days === 0 ? <GlassTicker value={days === null ? '?' : 'Today'} /> : <RollingNumber value={`${days}d`} label={`${days} days`} />}</b>
      <span className="m-pop r-exam-pop">
        {next ? (
          <span className="r-exam-head">
            <b><GlassTicker value={countdown(next)} /></b>
            <small>{dayLabel(next.day!)} · {next.t}</small>
          </span>
        ) : (
          <span className="r-exam-head"><b>No exam dated yet</b></span>
        )}
        {ask && (
          <span className="r-exam-more" data-open={picking ? '' : undefined}>
            <span>
              <ExamWeeks ask={ask} onPicked={() => setPicking(false)} />
            </span>
          </span>
        )}
        <span className="r-exam-ways">
          {next && (
            /* EXM-03: the paper behind the countdown */
            <a className="pill small ghosted r-exam-link" href="#map/exam">
              What this paper asks <Icon name="arrow" size={14} />
            </a>
          )}
          {ask && !picking && (
            <button type="button" className="pill small ghosted r-exam-link" onClick={() => setPicking(true)}>
              <Icon name="plus" size={14} /> {ask.short} {ask.kind} date
            </button>
          )}
        </span>
      </span>
    </span>
  )
}

/* ── PACK-01 to PACK-09: the shelf ── */
const PACK_VARIANTS = ['Shelf', 'Fan'] as const
export function PackShelf() {
  useTrack(packs, week, log, weather)
  const [v, setV] = useVariant(PACK_VARIANTS, 'packs')
  const ready = unopened()
  const quiet = packsQuiet()
  return (
    <section className={cx('r-packs', `v-${v.toLowerCase()}`)} aria-label="Packs" data-req="PACK-01 PACK-02 PACK-03 PACK-04 PACK-05 PACK-07 PACK-09">
      <p className="r-packs-head">{quiet ? 'Exam days: packs keep charging, quietly.' : ready.length ? `${ready.length} ready to open. Hold one to see inside.` : 'Nothing to open yet. Proof-days fill them.'}</p>
      <div className="r-shelf">
        {ready.map((p, i) => (
          <ReadyPack key={p.id} p={p} i={i} />
        ))}
        {TIERS.map((t) => (
          <Charging key={t.tier} tier={t.tier} word={t.word} every={t.every} />
        ))}
      </div>
      <p className="r-packs-rule">Packs fill on proof-days, never on logins. Nothing inside is something your goal needs, and nothing is for sale.</p>
      <ProtoPicker label="Packs" names={PACK_VARIANTS} value={v} onChange={setV} />
    </section>
  )
}

function ReadyPack({ p, i }: { p: Pack; i: number }) {
  const [inside, setInside] = useState(false)
  const timer = useRef<number>(0)
  const el = useRef<HTMLButtonElement>(null)
  const held = useRef(false)
  const word = TIERS.find((t) => t.tier === p.tier)!.word
  const open = () => {
    if (held.current) return void (held.current = false)
    const skill = activeSkills().find((s) => s.id === p.skill) ?? activeSkills()[0]
    if (!skill) return
    p.opened = true
    openPack(skill, { home: el.current })
  }
  /* long-press lists the contents (PACK-05); a short press opens */
  const down = () => {
    timer.current = window.setTimeout(() => {
      held.current = true
      setInside(true)
    }, 450)
  }
  const up = () => clearTimeout(timer.current)
  useEffect(() => () => clearTimeout(timer.current), [])
  return (
    <div className={cx('r-pack-wrap', { inside })} style={{ '--i': i } as CSSProperties}>
      <button ref={el} className={cx('r-pack', `t-${p.tier}`)} onClick={open} onPointerDown={down} onPointerUp={up} onPointerLeave={up} onContextMenu={(e) => (e.preventDefault(), setInside(true))} aria-label={`Open the ${word.toLowerCase()} pack`}>
        <span className="r-pack-tear" aria-hidden="true" />
        <Icon name="pack" size={26} />
        <b>{word}</b>
        <small>{dayLabel(p.day)}</small>
      </button>
      <button className="r-inside-btn" aria-expanded={inside} onClick={() => setInside(!inside)}>
        {inside ? 'Hide' : 'What’s inside'}
      </button>
      {inside && (
        <ul className="r-inside" aria-label={`Inside the ${word.toLowerCase()} pack`}>
          {p.contents.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

function Charging({ tier, word, every }: { tier: Pack['tier']; word: string; every: number }) {
  const c = chargeOf(tier)
  return (
    <div className={cx('r-charge', `t-${tier}`)} style={{ '--fill': c.fill } as CSSProperties} role="img" aria-label={`${word} pack: ${c.have} of ${c.need} proof-days, ${c.daysLeft} days of its ${every}-day rhythm left`}>
      <span className="r-charge-fill" aria-hidden="true" />
      <b>{word}</b>
      <small>
        {c.have} of {c.need} proof-days
      </small>
      <small>{c.daysLeft > 0 ? `${c.daysLeft} ${c.daysLeft === 1 ? 'day' : 'days'} left in its rhythm` : c.fill < 1 ? 'Waiting on proof' : 'Ready next open'}</small>
    </div>
  )
}

/* ── OUT-13, KNW-25: the weekly reckoning ── */
export function Reckoning() {
  useTrack(week, log, smallDecks)
  const r = reckoning()
  const days = allProofDays()
  const start = weekStart(log.today) - 7
  const [offer, setOffer] = useState<'open' | 'yes' | 'no'>('open')
  const [outside, setOutside] = useState('')
  const [saved, setSaved] = useState(false)
  return (
    <section className="r-week" aria-label="Last week" data-req="OUT-13 KNW-25 PLX-10">
      <ol className="r-days" aria-label={`${r.kept} of ${r.planned} proof-days kept`}>
        {Array.from({ length: 7 }, (_, i) => {
          const d = start + i
          const on = days.includes(d)
          return (
            <li key={d} data-on={on || undefined} style={{ '--i': i } as CSSProperties}>
              <span aria-hidden="true">{on ? <Icon name="check" size={16} /> : null}</span>
              <small>{dayLabel(d).split(' ')[0]}</small>
            </li>
          )
        })}
      </ol>
      <h2>
        {r.kept >= r.planned ? `${r.kept} of ${r.planned} days. Week kept.` : `${r.kept} of ${r.planned} days.`} {r.changed > 0 ? `${r.changed} plan ${r.changed === 1 ? 'change' : 'changes'}.` : 'No plan changes.'}
      </h2>
      <p className="r-week-sub">
        {r.from} to {r.to}
      </p>
      {r.pattern && (
        <div className="r-offer" data-req="KNW-25">
          {offer === 'open' ? (
            <>
              <p>{r.pattern.text}</p>
              <div className="r-chips">
                <button
                  className="pill small accent"
                  onClick={(e) => {
                    smallDecks.on.push(r.pattern!.dow)
                    setOffer('yes')
                    feel('replan', e.currentTarget)
                  }}
                >
                  Smaller on {DOW_PLURAL[r.pattern.dow]}
                </button>
                <button className="pill small" onClick={() => setOffer('no')}>
                  Keep it
                </button>
              </div>
            </>
          ) : (
            <p>{offer === 'yes' ? `Done. Three cards on ${DOW_PLURAL[r.pattern.dow]}.` : 'Kept as it is.'}</p>
          )}
        </div>
      )}
      <form
        className="r-outside"
        onSubmit={(e) => {
          e.preventDefault()
          log.memories.push({ id: `m-out-${log.memories.length}`, persona: journey.personaId, day: log.today, what: outside.trim(), detail: 'Told at the weekly reckoning' })
          setSaved(true)
        }}
      >
        <label htmlFor="r-out">Anything you did outside that I should know?</label>
        {saved ? (
          <p className="r-saved">
            <Icon name="check" size={16} /> Noted. It shows on You, under what I know.
          </p>
        ) : (
          <span>
            <input id="r-out" value={outside} onChange={(e) => setOutside(e.target.value)} placeholder="A hackathon, a club round, a project" />
            <button className="pill small accent" disabled={!outside.trim()}>
              Tell Plux
            </button>
          </span>
        )}
      </form>
    </section>
  )
}

/* ── OUT-12: campus weather ── */
export function Weather({ minutes, setMinutes }: { minutes: number; setMinutes: (m: number) => void }) {
  useTrack(weather)
  if (!weather.on)
    return (
      <button
        className="mv-else-btn r-storm-btn"
        data-req="OUT-12"
        onClick={(e) => {
          weather.before = minutes
          slammed()
          setMinutes(DOSE)
          feel('replan', e.currentTarget)
        }}
      >
        <Icon name="storm" size={16} /> Slammed this week
      </button>
    )
  const s = slips()
  return (
    <p className="r-storm" role="status" data-req="OUT-12">
      <Icon name="storm" size={16} />
      <span>
        {DOSE} minutes a day till Sunday{s.length ? `. ${s.join(' and ')} wait${s.length === 1 ? 's' : ''} till next week.` : '.'}
      </span>
      <button
        className="b-quiet r-undo"
        onClick={() => {
          calmAgain()
          if (weather.before !== null) setMinutes(weather.before)
        }}
      >
        Undo
      </button>
    </p>
  )
}

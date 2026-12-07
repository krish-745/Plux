/**
 * Semester: Sem 5 as one time object. A ruler of weeks across the top (August to December, with the plan's own changes
 * marked on it), then each course as one bar across the weeks, split into its topics where the class takes them. Each
 * topic is filled as far as it's proven (proven solid, in progress half, not started empty, shaky with an amber edge),
 * its proof said in words inside. A course's exam stands as a flag over its bar. One amber line is today, through every
 * row. What has no date yet waits past the term's end.
 */
import type { CSSProperties, ReactNode } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { COURSE_TINT, COURSES, ELECTIVES, EXAMS, liveSem, PROOF_WORD, REGISTRATION, SEM, type ProofState } from './data'
import { act, plan, versions, sampleOnly, SAMPLE_WHY } from './state'
import { Head } from './parts'
import { Creature } from './Week'
import { kindArt } from '@/base/cards/TaskCard'
import { courseFamily, familyArt } from '@/base/cards/family'
import { Tally } from './Today'
import './semester.css'

/** the weeks each topic is taught (fixture, from the course plans): [from, to) on Sem 5's weeks 1 to 19 */
const SPAN: Record<string, [number, number]> = {
  Hashing: [1, 5], Recursion: [5, 10], 'Search trees': [10, 15], Heaps: [15, 19],
  'Divide and conquer': [1, 8], Graphs: [8, 15], Greedy: [15, 19],
  'CPU scheduling': [2, 11], Deadlocks: [11, 15], Paging: [15, 19],
}
const EXAM_AT: Record<string, number> = { cs201q: 15.6, cs210m: 16.6 }
/** Sem 5's week 1 starts Mon 24 Aug */
const MONTHS: [string, number][] = [['Aug', 1], ['Sep', 2.2], ['Oct', 6.5], ['Nov', 10.9], ['Dec', 15.2]]
const VERSION_AT: Record<number, number> = { 2: 13.3, 3: 14.4, 4: 14.85 }
/** a week's place along the bars, as a fraction */
const at = (w: number, weeks = SEM.weeks) => (w - 1) / weeks
const pos = (w: number) => `${at(w) * 100}%`
const INK: Record<string, string> = { 'CS 201': 'var(--c-pis-ink)', 'CS 210': 'var(--c-lav-ink)', 'CS 205': 'var(--c-blue-ink)' }

type Row = { key: string; code: string; t: string; sub?: ReactNode; tint: string; open: () => void; bar: ReactNode; after?: ReactNode; added?: boolean; fan?: string[] }

function Topic({ t, state, card, code }: { t: string; state: ProofState; card?: string; code: string }) {
  const [a, b] = SPAN[t] ?? [1, 2]
  return (
    <button type="button" className="ps-seg" data-p={state}
      style={{ left: pos(a), width: `calc(${(at(b) - at(a)) * 100}% - 4px)`, '--pl-ink': INK[code], '--ps-a': at(a) } as CSSProperties}
      onClick={(e) => { e.stopPropagation(); card ? act.open({ k: 'card', id: card }) : act.open({ k: 'course', code }) }}
      aria-label={`${t}: ${PROOF_WORD[state]}`}>
      <Creature id={card} s={40} /><span className="ps-seg-t"><b>{t}</b><span>{PROOF_WORD[state]}</span></span>
    </button>
  )
}

const dayOf = (iso: string) => new Date(`${iso}T12:00:00`)
const fmtDate = (iso: string) => dayOf(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })

/**
 * The live term, in the sample's shape. /plan/semester sends the term's timeline (start, weeks, today's week, the exam spans)
 * and each course with the topics it feeds, in syllabus order. The ruler, the today line and the exam flags are the term's
 * own; each course's topics split its bar in syllabus order across the teaching weeks (the route has no week per topic),
 * each filled by its proof state from /model and wearing its skill card's creature where it feeds one.
 */
/** a topic's short name for a chip: no brackets, nothing after a colon or the first comma */
export const shortTopic = (n: string) => n.replace(/\s*\([^)]*\)/g, '').split(/[:;]|,\s/)[0]!.trim() || n
/** how many topic chips a course row shows; the rest go under "+N more" */
const CHIPS = 3
/** the "+N more" chip's width, as a share of a topic chip's */
const MORE_W = 0.5
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
function LiveSemester() {
  const lv = plan.live!
  const sems = lv.semester.semesters ?? []
  const cur = sems.find((x) => x.current) ?? sems.find((x) => x.semester === lv.degree.current_semester) ?? sems[0]
  const minorOptions = lv.semester.minor_options?.minors.filter((option) => !option.excluded) ?? []
  const eligibleCount = minorOptions.filter((option) => option.eligible).length
  const exams = lv.exams.list
  const today = lv.exams.today ?? lv.days.today ?? null
  const all = cur?.courses ?? []
  /* a course whose syllabus isn't in the graph yet has no topics to place: it waits under the others as one short line */
  const rows = all.filter((c) => (c.feeds ?? []).length)
  const bare = all.filter((c) => !(c.feeds ?? []).length)
  const next = exams.map((e) => e.exam_date).filter((d) => !today || d >= today).sort()[0]
  const tl = lv.semester.timeline
  const weeks = tl?.weeks ?? SEM.weeks
  const wAt = (w: number) => Math.max(0, Math.min(1, (w - 1) / weeks))
  const wPos = (w: number) => `${wAt(w) * 100}%`
  const t0 = 1
  /* months on the ruler: the first of each month inside the term, placed by its week */
  const start = tl?.term_start ? dayOf(tl.term_start) : null
  const months: [string, number][] = []
  if (start) for (let k = 0; k < 6; k++) {
    const m = new Date(start.getFullYear(), start.getMonth() + k, k === 0 ? start.getDate() : 1, 12)
    const w = 1 + (m.getTime() - start.getTime()) / (7 * 86400000)
    if (w <= weeks && !(months.length && w - months[months.length - 1]![1] < 2)) months.push([MON[m.getMonth()]!, w])
    else if (w <= weeks && months.length === 1 && k === 1) months[0] = [MON[m.getMonth()]!, w]
  }
  const flags = (tl?.spans ?? []).filter((x) => /exam/.test(x.kind) && !/makeup/.test(x.kind))
  const byName = new Map(((lv.model.topics ?? []) as { topic: string; name?: string; state: ProofState; card?: string | null }[]).map((t) => [(t.name ?? t.topic).toLowerCase(), t]))
  const week = tl?.week_now && tl.weeks ? <>Week {tl.week_now} of {tl.weeks}. </> : null
  const left = flags.filter((f) => !tl?.week_now || f.end_week >= tl.week_now)
  return (
    <>
      <Head title={`Sem ${cur?.semester ?? ''}, the stretch you’re in`} sub={<>{week}{exams.length ? <>{exams.length === 1 ? 'One exam' : `${exams.length} exams`} with a date{next ? `, the next on ${fmtDate(next)}` : ''}.</> : left.length ? <>{left.map((f) => `${f.label} from ${fmtDate(f.start)}`).join('; ')}.</> : <>No exam dates yet.</>}</>}>
        <button type="button" className="pill small" onClick={() => act.open({ k: 'terms' })}>Every semester</button>
      </Head>
      {minorOptions.length > 0 && (
        <details className="ps-minor-options">
          <summary>Minor options · {eligibleCount} of {minorOptions.length} meet the application criteria</summary>
          <p className="pl-note">Admission and course registration are separate steps.</p>
          <ul>
            {minorOptions.map((option) => (
              <li key={option.minor}>{option.title} · {option.eligible ? 'Meets application criteria' : `Requires CGPA ${option.minimum}`}</li>
            ))}
          </ul>
        </details>
      )}
      <div className="ps-time" style={{ '--ps-today': wAt((tl?.week_now ?? 1) + 0.5) } as CSSProperties}>
        {start && (
          <div className="ps-grid ps-ruler">
            <span />
            <div className="ps-lane">{months.map(([m, w]) => <span key={m} className="ps-month" style={{ left: wPos(w) }}>{m}</span>)}</div>
            <span />
          </div>
        )}
        {all.length === 0 && <p className="pl-note">Your courses for this term aren’t loaded yet.</p>}
        {rows.map((c, ci) => {
          const ex = exams.filter((e) => e.course_id === c.code).sort((a, b) => a.exam_date.localeCompare(b.exam_date))
          const feeds = (c.feeds ?? []).map((n) => ({ n, t: byName.get(n.toLowerCase()) }))
          const proven = feeds.filter((f) => f.t?.state === 'proven').length
          const fan = [...new Set(feeds.map((f) => f.t?.card).filter((x): x is string => !!x))]
          /* a few chips that read whole: the ones with a card or a claim first, then syllabus order, shown in syllabus order */
          const pick = new Set(feeds.map((f, k) => ({ k, w: (f.t?.card ? 2 : 0) + (f.t && f.t.state !== 'not_started' ? 1 : 0) }))
            .sort((a, b) => b.w - a.w || a.k - b.k).slice(0, CHIPS).map((x) => x.k))
          const shown = feeds.filter((_, k) => pick.has(k))
          /* a card-less topic's chip sits on its course's subject field (base/cards/family.ts) */
          const fam = courseFamily(c)
          const field: CSSProperties | undefined = fam ? { background: `url(${familyArt(fam)}) center / cover`, borderRadius: 8 } : undefined
          const more = feeds.length - shown.length
          /* chips share the whole term lane (the bar runs past the teaching weeks), so three of them read about 22 characters a line */
          const span = weeks / Math.max(1, shown.length + (more ? MORE_W : 0))
          const tint = ['var(--c-pis)', 'var(--c-lav)', 'var(--c-blue)', 'var(--brand-amber)'][ci % 4]
          return (
            <div key={c.code} className="ps-grid ps-row" style={{ '--pl-tint': tint } as CSSProperties} onClick={() => act.open({ k: 'course', code: c.code })}>
              <button type="button" className="ps-label" onClick={(e) => { e.stopPropagation(); act.open({ k: 'course', code: c.code }) }}>
                <span className="ps-name"><i aria-hidden="true" /><b>{c.name}</b><span className="ps-code">{c.code}</span></span>
                {fan.length > 0 && <span className="ps-fan" aria-hidden="true">{fan.slice(0, 3).map((id) => <Creature key={id} skill={id} s={34} />)}{fan.length > 3 && <em>+{fan.length - 3}</em>}</span>}
                <span className="ps-sub">{feeds.length ? <Tally n={proven} of={Math.min(feeds.length, 8)}>{proven} of {feeds.length} proven</Tally> : 'No syllabus yet'}</span>
              </button>
              <div className="ps-lane"><div className="ps-bar live">
                {feeds.length ? <>{shown.map((f, k) => {
                  const a = t0 + k * span
                  const state: ProofState = f.t?.state ?? 'not_started'
                  return (
                    <span key={f.n} className="ps-seg" data-p={state} title={f.n}
                      style={{ left: wPos(a), width: `calc(${(wAt(a + span) - wAt(a)) * 100}% - 4px)`, '--pl-ink': 'var(--c-pis-ink)', '--ps-a': wAt(a) } as CSSProperties}>
                      {f.t?.card ? <Creature skill={f.t.card} s={36} /> : <img className="ps-kind" src={kindArt('recap')} alt="" style={field} />}
                      <span className="ps-seg-t"><b>{shortTopic(f.n)}</b><span>{state === 'you_said_so' ? 'You said so' : PROOF_WORD[state]}</span></span>
                    </span>
                  )
                })}
                {more > 0 && (() => {
                  const a = t0 + shown.length * span
                  const w = span * MORE_W
                  return (
                    <button type="button" className="ps-seg ps-more" data-p="not_started" onClick={(e) => { e.stopPropagation(); act.open({ k: 'course', code: c.code }) }}
                      style={{ left: wPos(a), width: `calc(${(wAt(a + w) - wAt(a)) * 100}% - 4px)`, '--ps-a': wAt(a) } as CSSProperties}>
                      <span className="ps-seg-t"><b>+{more}</b><span>more</span></span>
                    </button>
                  )
                })()}</> : <span className="ps-none">Its topics can’t be placed until the syllabus is loaded.</span>}
                {ci === 0 && flags.map((f) => (
                  <span key={f.kind} className="ps-flag" style={{ left: wPos(f.start_week) }}><span><Icon name="flag" size={12} />{f.label.replace('-semester', '-sem')} · {fmtDate(f.start)}</span></span>
                ))}
              </div></div>
              <div className="ps-after">
                {ex.map((e) => <span key={e.id} className="ps-chip exam"><Icon name="flag" size={12} />Exam · {fmtDate(e.exam_date)}</span>)}
              </div>
            </div>
          )
        })}
        {start && (
          <div className="ps-grid ps-over" aria-hidden="true">
            <span />
            <div className="ps-lane"><span className="ps-past" /><span className="ps-today"><b>Today</b></span></div>
            <span />
          </div>
        )}
      </div>
      {bare.length > 0 && (
        <div className="ps-bare" aria-label="Courses whose syllabus isn't in yet">
          {bare.map((c) => (
            <button key={c.code} type="button" className="ps-bare-row" onClick={() => act.open({ k: 'course', code: c.code })}>
              <i aria-hidden="true" /><b>{c.name}</b><span className="ps-code">{c.code}</span><span className="ps-bare-note">Syllabus not in yet</span>
            </button>
          ))}
        </div>
      )}
    </>
  )
}

export default function SemesterDist() {
  useTrack(plan)
  if (plan.live?.semester.semesters?.length) return <LiveSemester />
  return <SampleSemester />
}

function SampleSemester() {
  const sem = liveSem(plan.live?.semester.timeline)
  const rows: Row[] = [
    ...COURSES.map((c): Row => {
      const proven = c.topics.filter((x) => x.state === 'proven').length
      return {
        key: c.code, code: c.code, t: c.t, fan: c.topics.flatMap((x) => (x.card ? [x.card] : [])), tint: COURSE_TINT[c.code]!, open: () => act.open({ k: 'course', code: c.code }),
        sub: c.syllabus ? <Tally n={proven} of={c.topics.length}>{proven} of {c.topics.length} proven</Tally> : 'No syllabus yet',
        bar: c.syllabus ? <>
          {c.topics.map((x) => <Topic key={x.t} t={x.t} state={x.state} card={x.card} code={c.code} />)}
          {EXAMS.filter((e) => e.course === c.code && e.when).map((e) => (
            <button key={e.id} type="button" className="ps-flag" style={{ left: pos(EXAM_AT[e.id]!) }} aria-label={`${e.course} ${e.what}, ${e.when}`} onClick={(ev) => { ev.stopPropagation(); act.open({ k: 'exams', paper: e.paper }) }}>
              <span><Icon name="flag" size={12} />{e.what.split(':')[0]} · {e.when!.split(' ').slice(0, 2).join(' ')}</span>
            </button>
          ))}
        </> : <span className="ps-none">Its topics can’t be placed until the syllabus is written.</span>,
        after: c.code === 'CS 205' ? <Undated /> : undefined,
      }
    }),
    ...(plan.scenario === 'course' ? [{
      key: 'CS 216', code: 'CS 216', t: 'Database lab', sub: <span className="ps-new">Added today</span>, tint: 'var(--brand-amber)', added: true, open: () => act.open({ k: 'added' }),
      bar: <span className="ps-none">Not mapped to cards yet. Nothing on your plan moved.</span>,
    }] : []),
    {
      key: 'DE 1', code: 'DE 1', t: 'Department elective', tint: 'var(--soft)', open: () => act.open({ k: 'electives' }),
      sub: plan.electivePick ? ELECTIVES.find((e) => e.code === plan.electivePick)!.t : `Pick by ${REGISTRATION.opens}`,
      bar: <Electives />,
    },
  ]

  return (
    <>
      <Head title="Sem 5, the stretch you’re in" sub={<>Week {sem.weekNow} of {sem.weeks}. Two exams left with a date, one without.</>}>
        <button type="button" className="pill small ghosted" onClick={() => act.open({ k: 'registration' })}>Sem 6 registration · {REGISTRATION.opens}</button>
        <button type="button" className="pill small" onClick={() => act.open({ k: 'terms' })}>Every semester</button>
      </Head>
      <PreviewNote />
      <div className="ps-time" style={{ '--ps-today': at(sem.weekNow + 0.6, sem.weeks) } as CSSProperties}>
        <div className="ps-grid ps-ruler">
          <span />
          <div className="ps-lane">
            {MONTHS.map(([m, w]) => <span key={m} className="ps-month" style={{ left: pos(w) }}>{m}</span>)}
            <Changes />
          </div>
          <span className="ps-after-h">No date yet</span>
        </div>
        {rows.map((r) => (
          <div key={r.key} className={cx('ps-grid ps-row', r.added && 'added')} style={{ '--pl-tint': r.tint } as CSSProperties} onClick={r.open}>
            <button type="button" className="ps-label" onClick={(e) => { e.stopPropagation(); r.open() }}>
              <span className="ps-name"><i aria-hidden="true" /><b>{r.t}</b><span className="ps-code">{r.code}</span></span>
              {r.fan && r.fan.length > 0 && <span className="ps-fan" aria-hidden="true">{r.fan.slice(0, 3).map((id) => <Creature key={id} id={id} s={34} />)}{r.fan.length > 3 && <em>+{r.fan.length - 3}</em>}</span>}
              {r.sub && <span className="ps-sub">{r.sub}</span>}
            </button>
            <div className="ps-lane"><div className="ps-bar">{r.bar}</div></div>
            <div className="ps-after">{r.after}</div>
          </div>
        ))}
        <div className="ps-grid ps-over" aria-hidden="true">
          <span />
          <div className="ps-lane"><span className="ps-past" /><span className="ps-today"><b>Today</b></span></div>
          <span />
        </div>
      </div>
    </>
  )
}

/** The week-by-week bars are a designed sample: the server has no topic-by-week schedule or exam dates per course yet.
    Say so, and show what IS the student's own: this term's real courses from /plan/semester. */
function PreviewNote() {
  useTrack(plan)
  const live = plan.live?.semester.semesters?.find((x) => x.current)
  return (
    <p className="pl-faint ps-preview" role="note">
      <b>Preview.</b> The course bars, weeks and exams below are a sample layout, not your timetable.
      {live?.courses?.length ? <> Your courses this term: {live.courses.map((c) => `${c.code} ${c.name}`).join(', ')}.</> : plan.live?.semester.semesters ? ' The server lists no courses for this term yet.' : null}
    </p>
  )
}

function Undated() {
  useTrack(plan)
  const e = EXAMS.find((x) => !x.when)!
  return (
    <div className="ps-undated" onClick={(ev) => ev.stopPropagation()}>
      <span><Icon name="flag" size={12} />{e.what}</span>
      <button type="button" className="pl-link" onClick={() => act.open({ k: 'exams', paper: e.paper })}>{plan.examDate ? `Set for ${plan.examDate}` : 'Set a date'}</button>
    </div>
  )
}

/** the elective slot, picked right on its own row */
function Electives() {
  useTrack(plan)
  const choose = (code: string) => {
    const was = plan.electivePick
    if (was === code) return
    plan.electivePick = code
    const e = ELECTIVES.find((x) => x.code === code)!
    toast(`${e.t} is your DE 1 pick`, { description: 'Sem 6 registration uses it', action: { label: 'Undo', onAction: () => (plan.electivePick = was) } })
  }
  return (
    <div className="ps-picks" role="radiogroup" aria-label="Your department elective" onClick={(e) => e.stopPropagation()}>
      {ELECTIVES.map((e) => (
        <button key={e.code} type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} role="radio" aria-checked={plan.electivePick === e.code} className={cx('pill small', plan.electivePick === e.code ? 'picked' : 'ghosted')} onClick={() => choose(e.code)}>
          {plan.electivePick === e.code && <Icon name="check" size={13} />}{e.t}{e.fits && <span className="ps-fits">Fits your goal</span>}
        </button>
      ))}
    </div>
  )
}

/** the plan's changes: a mark on the ruler on the day each landed; its popover says what, and opens the full change */
function Changes() {
  const vs = versions({ ...plan, live: null }).filter((v) => VERSION_AT[v.v] != null)
  return (
    <>
      {vs.map((v) => (
        <Popover key={v.v}>
          <PopoverTrigger className="ps-change" style={{ left: pos(VERSION_AT[v.v]!) }} aria-label={`The plan changed, ${v.when}: ${v.why}`}>
            <i data-by={v.by} aria-hidden="true" />
          </PopoverTrigger>
          <PopoverContent className="ui-pop pl-pop" side="bottom" sideOffset={8}>
            <span className="ps-pop-when">{v.when} · {v.by}</span>
            <p>{v.why}</p>
            <button type="button" className="pl-link" onClick={() => act.open({ k: 'history', v: v.v })}>See what moved</button>
          </PopoverContent>
        </Popover>
      ))}
    </>
  )
}

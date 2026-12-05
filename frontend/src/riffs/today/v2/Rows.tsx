/**
 * Waiting on you and This week: two of the three columns under the hero (the lead's sketch). A row says its one fact
 * in one line, with one quick action at most; pressing it opens the side sheet (the wires' Plan sheet: right, 480 px,
 * on a scrim, Escape or Close to leave), built on ui-sdk's Drawer. The sheet holds the evidence and every action, so
 * the column never reflows. Plux's question is its own small card, because it's a decision, not a to-do.
 */
import { useState, type CSSProperties, type ReactNode } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { Drawer, DrawerBackdrop, DrawerClose, DrawerContent, DrawerTitle } from '@ui-sdk/react/drawer'
import { CHANGES, DAYS, DAY, DAY_LABEL, EXAMS, NO_DATE, RECKON, SKIP_WHY, TODOS, TYPE_WORD, WEATHER, WEEK, type Todo } from './data'
import { act, proofs, today, waitingCount, weekProof } from './state'
import { DECLINE_REASONS, approveProposal, declineProposal, loadToday, markNudge, proposalText, type DeclineReason, type Nudge, type Proposal } from './api'

interface RowProps {
  id: string
  icon: string
  tint?: string
  title: ReactNode
  meta: ReactNode
  /** A short state on the right: On plan, Skipped, Proven. */
  status?: ReactNode
  /** The one quick action, beside the row (never inside its button). */
  quick?: ReactNode
  dim?: boolean
  /** The sheet: a kicker over its title, its body, and its actions at the foot. */
  kicker: string
  heading: string
  children: ReactNode
  foot?: ReactNode
}

function Row({ id, icon, tint, title, meta, status, quick, dim, kicker, heading, children, foot }: RowProps) {
  useTrack(today)
  const open = today.row === id
  return (
    <li className={cx('td-t', open && 'on', dim && 'dim', !!quick && 'has-quick')} style={{ '--tint': tint ?? 'var(--soft)' } as CSSProperties}>
      <button className="td-t-main" aria-haspopup="dialog" aria-expanded={open} onClick={() => (today.row = id)}>
        <span className="td-t-ic"><Icon name={icon} size={18} /></span>
        <span className="td-t-text"><span className="td-t-title">{title}</span><span className="td-t-meta">{status && <span className="td-t-status">{status}</span>}{meta}</span></span>
        <Icon name="chev" size={16} className="td-t-chev" />
      </button>
      {quick && <span className="td-t-quick">{quick}</span>}
      <Drawer side="end" open={open} onOpenChange={(o) => { if (!o && today.row === id) today.row = null }}>
        <DrawerBackdrop className="td-scrim" />
        <DrawerContent className="td-sheet">
          <header className="td-sheet-head">
            <span className="td-sheet-kick" style={{ color: tint }}><Icon name={icon} size={16} />{kicker}</span>
            <DrawerTitle className="td-sheet-title">{heading}</DrawerTitle>
            <DrawerClose className="td-sheet-x" aria-label="Close"><Icon name="close" size={18} /></DrawerClose>
          </header>
          <div className="td-sheet-body">{children}</div>
          {foot && <footer className="td-sheet-foot">{foot}</footer>}
        </DrawerContent>
      </Drawer>
    </li>
  )
}

/** A fact in the sheet: a quiet label over its value. */
const Fact = ({ k, children }: { k: string; children: ReactNode }) => <div className="td-fact"><dt>{k}</dt><dd>{children}</dd></div>

/* ── waiting on you ── */
function TodoRow({ t }: { t: Todo }) {
  useTrack(today)
  const st = today.todos[t.id]
  const [skipping, setSkipping] = useState(false)
  const [ans, setAns] = useState<string | null>(null)
  const add = () => { act.todo(t.id, 'added'); toast('On your plan', { description: t.when, action: { label: 'Undo', onAction: () => act.todo(t.id, 'open') } }) }
  const status = st === 'added' ? <span className="td-dot amber">On plan</span> : st === 'skipped' ? 'Skipped' : st === 'proven' ? <span className="td-dot green">Proven</span> : null
  const minutes = t.where.split(', ')[1]
  const foot = st === 'open' ? (
    skipping ? <>
      <span className="td-note">Why skip it?</span>
      <div className="td-opts start">{SKIP_WHY.map((w) => <button key={w} className="pill small ghosted" onClick={() => { act.todo(t.id, 'skipped', w); setSkipping(false) }}>{w}</button>)}</div>
    </> : <>
      <button className="pill accent" onClick={add}>Add to plan</button>
      <button className="pill ghosted" onClick={() => setSkipping(true)}>Skip</button>
    </>
  ) : st === 'skipped' ? <><span className="td-note">Skipped: {today.skipWhy[t.id]}.</span><button className="td-link" onClick={() => act.todo(t.id, 'open')}>Undo</button></>
    : st === 'added' ? <><span className="td-note">On your plan for {t.when.toLowerCase()}.</span><button className="td-link" onClick={() => act.todo(t.id, 'open')}>Take it off</button></>
    : <span className="td-note">Proven. It counts toward this week.</span>
  return (
    <Row id={t.id} icon={t.type === 'campus' ? 'megaphone' : t.kind === 'Read' ? 'book' : 'code'} tint={t.type === 'campus' ? 'var(--c-pis)' : 'var(--c-lav)'}
      title={t.t} meta={<>{t.kind} · {t.when}{minutes ? ` · ${minutes}` : ''}</>} status={status} dim={st === 'skipped'}
      quick={st === 'open' && <button className="td-t-add" aria-label={`Add ${t.t} to your plan`} onClick={add}><Icon name="plus" size={16} /></button>}
      kicker={TYPE_WORD[t.type]} heading={`${t.kind}: ${t.t}`} foot={foot}>
      <ol className="td-crumbs" aria-label="Where it sits in your goal">{t.path.map((p) => <li key={p}>{p}</li>)}</ol>
      <dl className="td-facts">
        <Fact k="When">{t.when}</Fact>
        <Fact k="Where">{t.where}</Fact>
        <Fact k="Source">{t.source}</Fact>
        <Fact k="How it comes back">{t.check}.</Fact>
      </dl>
      {st === 'added' && t.q && (
        <div className="td-check">
          <p className="td-sheet-label">Did it? One question makes it count.</p>
          <p className="td-q small">{t.q.ask}</p>
          <div className="td-opts start">{t.q.options.map((o) => <button key={o} disabled={!!ans} className={cx('pill small ghosted', ans === o && 'picked', ans && o === t.q!.right && 'is-right')} onClick={() => { setAns(o); if (o === t.q!.right) setTimeout(() => act.todo(t.id, 'proven'), 900) }}>{o}</button>)}</div>
          {ans && <p className="td-note">{ans === t.q.right ? 'Right. That one counts.' : `It’s ${t.q.right}. ${t.q.says}`}</p>}
        </div>
      )}
    </Row>
  )
}

/** Plux's question: a decision, so it's its own small card with both answers on it.
 *  A LIVE proposal (GET proposals) shows its own words; Yes and No are posted, awaited, and the card changes only on
 *  the route's own yes (C24, C25). With the route down, the sample change is shown and the answer stays local, so a
 *  student never approves a change they didn't see, and nothing is posted about a sample. */
function Ask({ live }: { live?: Proposal }) {
  useTrack(today)
  const c = CHANGES.find((x) => x.tier === 'proposed')!
  const key = live ? `live-${live.id}` : c.id
  const st = today.changes[key] ?? 'proposed'
  const text = live ? proposalText(live, today.live?.goals) : null
  const what = text?.what ?? c.what
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [why, setWhy] = useState(false)
  const yes = async () => {
    if (!live) return act.change(key, 'approved')
    setBusy(true); setErr(null)
    const r = await approveProposal(live.id)
    setBusy(false)
    if (r.ok) { act.change(key, 'approved'); toast(`${what}: added`); void refresh(); return }
    setErr(r.error)
    if (r.fresh) void refresh()
  }
  const no = async (reason: DeclineReason) => {
    if (!live) { setWhy(false); return act.change(key, 'declined') }
    setBusy(true); setErr(null)
    const r = await declineProposal(live.id, reason)
    setBusy(false)
    if (r.ok) { setWhy(false); act.change(key, 'declined'); toast(`${what}: not added`) } else setErr(r.error)
  }
  return (
    <div className={cx('td-ask', st !== 'proposed' && 'done')}>
      <p className="td-ask-q"><span className="td-ask-k">Plux asks</span>{st === 'approved' ? `${what}: added.` : st === 'declined' ? `${what}: not added.` : `${what}?`}</p>
      {st === 'proposed' ? <>
        <p className="td-faint">{text ? (text.why || 'Plux suggests this change.') : `${c.why} From ${c.source.toLowerCase()}.`}</p>
        {why ? <>
          <p className="td-note">Why not?</p>
          <div className="td-opts start">{DECLINE_REASONS.map((r) => <button key={r.id} disabled={busy} className="pill small ghosted" onClick={() => void no(r.id)}>{r.word}</button>)}</div>
          <button className="td-link" disabled={busy} onClick={() => setWhy(false)}>Back</button>
        </> : (
          <div className="td-ask-acts">
            <button className="pill small accent" disabled={busy} onClick={() => void yes()}>Yes, add it</button>
            <button className="pill small ghosted" disabled={busy} onClick={() => setWhy(true)}>No</button>
          </div>
        )}
        {err && <p className="td-note" role="alert">{err}</p>}
      </> : live ? null : <button className="td-link" onClick={() => act.change(key, 'proposed')}>Undo</button>}
    </div>
  )
}

/** Every waiting ask: each live proposal, or the sample one when the proposals route didn't answer. */
function Asks() {
  useTrack(today)
  const live = today.live
  if (!live?.proposalsLive) return <Ask />
  return <>{live.proposals.map((p) => <Ask key={p.id} live={p} />)}</>
}

/** A nudge from GET /nudges (C20), opened or dismissed through the route (C23); it leaves only on a 2xx. */
function NudgeCard({ n }: { n: Nudge }) {
  const [gone, setGone] = useState(false)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  if (gone) return null
  const mark = async (status: 'opened' | 'dismissed') => {
    setBusy(true); setErr(null)
    const r = await markNudge(n.id, status)
    setBusy(false)
    if (r.ok) setGone(true); else setErr(r.error)
  }
  return (
    <div className="td-ask">
      <p className="td-ask-q"><span className="td-ask-k">Plux says</span>{n.text}</p>
      <div className="td-ask-acts">
        <button className="pill small accent" disabled={busy} onClick={() => void mark('opened')}>Got it</button>
        <button className="pill small ghosted" disabled={busy} onClick={() => void mark('dismissed')}>Dismiss</button>
      </div>
      {err && <p className="td-note" role="alert">{err}</p>}
    </div>
  )
}

/** Reads Today again after a write, so the step and the asks show what the server now holds. */
async function refresh() {
  const next = await loadToday(undefined, today.min)
  today.live = next
}

function AddOwn() {
  const [t, setT] = useState('')
  return (
    <li className="td-t td-own">
      <form className="td-t-main" onSubmit={(e) => { e.preventDefault(); if (t.trim()) act.addOwn(t.trim()); setT('') }}>
        <span className="td-t-ic"><Icon name="plus" size={18} /></span>
        <input value={t} onChange={(e) => setT(e.target.value)} placeholder="Add your own" aria-label="Add your own to-do" />
        {t.trim() && <button className="pill small accent" type="submit">Add</button>}
      </form>
    </li>
  )
}

export function Waiting() {
  useTrack(today)
  const s = today
  const applied = CHANGES.filter((c) => c.tier === 'applied')
  const live = applied.filter((c) => s.changes[c.id] === 'applied')
  const waiting = waitingCount(s)
  return (
    <section className="td-colm" aria-labelledby="td-wait">
      <header className="td-sec"><h2 id="td-wait">Waiting on you</h2><span>{waiting || 'Nothing'}</span></header>
      {today.live?.nudges.map((n) => <NudgeCard key={n.id} n={n} />)}
      <Asks />
      <ul className="td-list">
        {TODOS.map((t) => <TodoRow key={t.id} t={t} />)}
        {s.own.map((o, i) => (
          <Row key={o + i} id={`own-${i}`} icon="pen" title={o} meta="Yours · no date yet" kicker="Yours" heading={o}
            foot={<button className="td-link" onClick={() => { s.own.splice(i, 1); today.row = null }}>Remove</button>}>
            <p className="td-note">Plux finds it a slot when you give it a date.</p>
          </Row>
        ))}
        <AddOwn />
      </ul>
      <ul className="td-list td-list-quiet">
        <Row id="changes" icon="cycle" tint="var(--brand-amber)" title={live.length ? `Plux changed ${live.length} ${live.length === 1 ? 'thing' : 'things'}` : 'Changes undone'}
          meta={live.length ? live.map((c) => c.what).join(' · ') : 'Your plan is as you left it'} kicker="Plux’s changes" heading="What Plux changed">
          {applied.map((c) => (
            <div key={c.id} className={cx('td-change', s.changes[c.id] === 'undone' && 'dim')}>
              <div><p>{c.what}</p><p className="td-faint">{c.why} From {c.source.toLowerCase()}.</p></div>
              <button className="td-link" onClick={() => act.change(c.id, s.changes[c.id] === 'undone' ? 'applied' : 'undone')}>{s.changes[c.id] === 'undone' ? 'Redo' : 'Undo'}</button>
            </div>
          ))}
        </Row>
      </ul>
    </section>
  )
}

/* ── this week ── */
export function Week() {
  useTrack(today)
  const s = today
  const next = EXAMS[0]!
  const wp = weekProof(s)
  return (
    <section className="td-colm" aria-labelledby="td-week">
      <header className="td-sec"><h2 id="td-week">This week</h2><span>{proofs(s)} proofs</span></header>
      {/* the proof object (the sketch's boxed PROOF): this week's days, the ones proven filled, today ringed */}
      {/* live count and target from GET /rewards. GAP: which days were proven isn't in any route, so live draws no filled
          day; the "proofs" count, the day labels and the stop line stay sample (no route). */}
      <div className="td-proof" role="img" aria-label={`${wp.n} of ${wp.target} proof-days this week`}>
        <p className="td-proof-n"><b>{wp.n}</b><span>of {wp.target} proof-days</span></p>
        <div className="td-week">
          {DAYS.map((d, i) => {
            const on = wp.days ? wp.days.includes(i) || (i === DAY.idx && s.stepDone) : false
            const lab = DAY_LABEL[i]
            return <div key={d} className={cx('td-day', on && 'on', i === DAY.idx && 'now', i > DAY.idx && 'later')}><span>{d}</span><i />{lab && <em className={lab.kind}>{lab.word}</em>}</div>
          })}
        </div>
        <p className="td-faint">Today’s line: {WEEK.stopMin} min, then Plux stops asking.</p>
      </div>
      <ul className="td-list">
        <Row id="week" icon="sunrise" tint="var(--brand-amber)" title="Last week" meta={`${RECKON.planned} planned · ${RECKON.proven} proven · 1 changed`}
          status={s.habit === null ? <span className="td-dot amber">1 question</span> : null} kicker="Your week" heading="Last week"
          foot={s.habit === null ? <>
            <span className="td-note">Plan around it?</span>
            <button className="pill small ghosted" onClick={() => (s.habit = true)}>Yes</button>
            <button className="pill small ghosted" onClick={() => (s.habit = false)}>No</button>
          </> : <><span className="td-note">{s.habit ? 'Steps land after dinner on those days.' : 'Not used.'}</span><button className="td-link" onClick={() => (s.habit = null)}>Undo</button></>}>
          <dl className="td-facts">
            <Fact k="Planned">{RECKON.planned}</Fact>
            <Fact k="Proven">{RECKON.proven}</Fact>
            <Fact k="Changed">{RECKON.changed}</Fact>
          </dl>
          <p className="td-note">{RECKON.pattern}</p>
        </Row>
        {/*
          // GAP: the exams and the missing date are sample (CS 205 is not the student's course), so nothing is posted about them.
          // A route now exists (GET /api/calendar/student/{sid} `exams`, POST .../exams {course_id, exam_date}, DELETE .../exams/{id});
          // wiring it needs a product call on which real course Today asks about, and it belongs with the Plan lane's calendar.
        */}
        <Row id="exams" icon="flag" tint="var(--c-lav)" title={`${next.course} ${next.what.split(':')[0]!.toLowerCase()} in ${next.inDays} days`} meta={`${next.what.split(': ')[1] ?? ''} · ${next.when}`}
          status={!s.examDate ? <span className="td-dot amber">1 date missing</span> : null} kicker="Exams" heading="Coming exams"
          foot={!s.examDate ? <><span className="td-note">{NO_DATE.course} mid-sem: when is it?</span><div className="td-opts start">{NO_DATE.options.map((o) => <button key={o} className="pill small ghosted" onClick={() => (s.examDate = o)}>{o}</button>)}</div></> : undefined}>
          {EXAMS.map((e) => <div key={e.id} className="td-exam"><span>{e.course} · {e.what}</span><span className="td-faint">{e.when} · {e.inDays} days</span></div>)}
          <div className="td-exam">
            <span>{NO_DATE.course} · Mid-sem</span>
            {s.examDate ? <span className="td-faint">{s.examDate} <button className="td-link" onClick={() => (s.examDate = null)}>Change</button></span> : <span className="td-faint">No date yet</span>}
          </div>
        </Row>
        {s.scenario !== 'exam' && (
          <Row id="weather" icon="storm" tint="var(--c-pis)" title={WEATHER.title} meta={s.smallWeekend ? 'Small days on Saturday and Sunday' : WEATHER.line} kicker="The week ahead" heading={WEATHER.title}
            foot={s.smallWeekend ? <button className="td-link" onClick={() => (s.smallWeekend = false)}>Undo</button> : <button className="pill accent" onClick={() => (s.smallWeekend = true)}>Use small days</button>}>
            <p className="td-sheet-label">What slips</p>
            <ul className="td-ul">{WEATHER.slips.map((x) => <li key={x}>{x}</li>)}</ul>
          </Row>
        )}
      </ul>
    </section>
  )
}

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
import { CHANGES, DAYS, DAY, DAY_LABEL, EXAMS, NO_DATE, RECKON, SKIP_WHY, TYPE_WORD, WEATHER, WEEK, type Todo } from './data'
import { act, liveOn, proofDays, proofs, todosOf, today, waitingCount } from './state'
import { hideUnbuilt } from '@/base/demoFlags'
import { approveProposal, declineProposal, proposalText, putBackVersion, reloadToday, whyFailed } from './api'
import { proofWeek } from './live'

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

/** The plan's recent changes as the server tells them (today's change cards), each with whether it can be put back. */
function liveChanges() {
  const log = new Map((today.live?.log ?? []).map((e) => [e.version, e]))
  return ((today.live?.today.changes ?? []) as { version: number; text?: string; why?: string; initial?: boolean }[])
    .filter((c) => !c.initial)
    .map((c) => ({ id: `v${c.version}`, version: c.version, what: c.text ?? c.why ?? `Version ${c.version}`, why: '', source: '', canUndo: log.get(c.version)?.can_put_back === true }))
}
/** Undo is a put-back of that version on the server; the plan then reloads. Redo has no inverse there, so a live change only undoes once. */
function undo(c: { id: string; version: number }) {
  if (!c.version) return act.change(c.id, today.changes[c.id] === 'undone' ? 'applied' : 'undone')
  if (today.changes[c.id] === 'undone') return
  /* a put-back is a proposal: it applies at once only when nothing surprising moves. Otherwise it waits for a Yes in
     the "Plux asks" card above, and nothing is marked undone until then. */
  putBackVersion(c.version).then(async (r) => {
    const waits = (r as { status?: string } | undefined)?.status === 'proposed'
    if (!waits) act.change(c.id, 'undone')
    await reloadToday(today.min)
    if (waits) toast('Waiting for your OK', { description: 'Answer the question at the top of Waiting on you.' })
  }).catch(() => toast('That change can’t be put back.'))
}

/* ── waiting on you ── */
function TodoRow({ t }: { t: Todo }) {
  useTrack(today)
  const st = today.todos[t.id] ?? 'open'
  const [skipping, setSkipping] = useState(false)
  const [ans, setAns] = useState<string | null>(null)
  const add = () => { act.todo(t.id, 'added'); toast('On your plan', { description: t.when, ...(t.liveId ? {} : { action: { label: 'Undo', onAction: () => act.todo(t.id, 'open') } }) }) }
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
  ) : st === 'skipped' ? <><span className="td-note">Skipped{today.skipWhy[t.id] ? `: ${today.skipWhy[t.id]}` : ''}.</span>{!t.liveId && <button className="td-link" onClick={() => act.todo(t.id, 'open')}>Undo</button>}</>
    : st === 'added' ? <><span className="td-note">On your plan for {t.when.toLowerCase()}.</span>{t.liveId ? <button className="pill small accent" onClick={() => act.todo(t.id, 'proven')}>Mark done</button> : <button className="td-link" onClick={() => act.todo(t.id, 'open')}>Take it off</button>}</>
    : <span className="td-note">Proven. It counts toward this week.</span>
  return (
    <Row id={t.id} icon={t.type === 'campus' ? 'megaphone' : t.kind === 'Read' || t.kind === 'Learn' ? 'book' : 'code'} tint={t.type === 'campus' ? 'var(--c-pis)' : 'var(--c-lav)'}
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
 *  A LIVE proposal (GET proposals) shows its own words and its answer is posted; with none, the sample change is
 *  shown and the answer stays local, so a student never approves a change they didn't see. */
function Ask() {
  useTrack(today)
  const [busy, setBusy] = useState(false)
  const c = CHANGES.find((x) => x.tier === 'proposed')!
  const live = today.live?.proposals?.[0]
  /* the planner answered and has no question open: no question is shown, never the sample's */
  if (liveOn(today) && !live) return null
  const key = live ? `live-${live.id}` : c.id
  const st = today.changes[key] ?? 'proposed'
  const text = live ? proposalText(live) : null
  const what = text?.what ?? c.what
  /* A live answer is posted and awaited: the card changes only from the server's reply (a reload of Today); a refusal
     leaves it open and says why. The sample's answer stays local (nothing to save). */
  const decide = async (next: 'approved' | 'declined') => {
    if (!live) return act.change(key, next)
    if (busy) return
    setBusy(true)
    try {
      await (next === 'approved' ? approveProposal(live.id) : declineProposal(live.id))
      await reloadToday(today.min)
      act.change(key, next)
      toast(next === 'approved' ? 'Added to your plan' : 'Not added')
    } catch (e) {
      toast('Couldn’t save that', { description: whyFailed(e) })
    } finally { setBusy(false) }
  }
  return (
    <div className={cx('td-ask', st !== 'proposed' && 'done')}>
      <p className="td-ask-q"><span className="td-ask-k">Plux asks</span>{st === 'approved' ? `${what}: added.` : st === 'declined' ? `${what}: not added.` : `${what}?`}</p>
      {st === 'proposed' ? <>
        <p className="td-faint">{text ? (text.why || 'Plux suggests this change.') : `${c.why} From ${c.source.toLowerCase()}.`}</p>
        <div className="td-ask-acts">
          <button className="pill small accent" disabled={busy} onClick={() => void decide('approved')}>Yes, add it</button>
          <button className="pill small ghosted" disabled={busy} onClick={() => void decide('declined')}>No</button>
        </div>
      </> : live ? null : <button className="td-link" onClick={() => act.change(key, 'proposed')}>Undo</button>}
    </div>
  )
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
  const on = liveOn(s)
  const applied = on ? liveChanges() : CHANGES.filter((c) => c.tier === 'applied').map((c) => ({ ...c, version: 0, canUndo: true }))
  const live = applied.filter((c) => (s.changes[c.id] ?? 'applied') === 'applied')
  const waiting = waitingCount(s)
  return (
    <section className="td-colm" aria-labelledby="td-wait">
      <header className="td-sec"><h2 id="td-wait">Waiting on you</h2><span>{waiting || 'Nothing'}</span></header>
      <Ask />
      <ul className="td-list">
        {todosOf(s).map((t) => <TodoRow key={t.id} t={t} />)}
        {s.own.map((o, i) => (
          <Row key={o + i} id={`own-${i}`} icon="pen" title={o} meta="Yours · no date yet" kicker="Yours" heading={o}
            foot={<button className="td-link" onClick={() => { s.own.splice(i, 1); today.row = null }}>Remove</button>}>
            <p className="td-note">Only on this page for now: it isn’t saved to your plan and goes when you leave.</p>
          </Row>
        ))}
        {!hideUnbuilt && <AddOwn />}
      </ul>
      <ul className="td-list td-list-quiet">
        <Row id="changes" icon="cycle" tint="var(--brand-amber)" title={live.length ? `Plux changed ${live.length} ${live.length === 1 ? 'thing' : 'things'}` : applied.length ? 'Changes undone' : 'No changes from Plux yet'}
          meta={live.length ? live.map((c) => c.what).join(' · ') : applied.length ? 'Your plan is as you left it' : 'When Plux moves something in your plan, it shows here with an undo'} kicker="Plux’s changes" heading="What Plux changed">
          {applied.map((c) => (
            <div key={c.id} className={cx('td-change', s.changes[c.id] === 'undone' && 'dim')}>
              <div><p>{c.what}</p><p className="td-faint">{c.why}{c.source ? ` From ${c.source.toLowerCase()}.` : ''}</p></div>
              {c.canUndo && <button className="td-link" onClick={() => undo(c)}>{s.changes[c.id] === 'undone' ? 'Redo' : 'Undo'}</button>}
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
  const on = liveOn(s)
  const lv = on ? s.live : null
  const idx = lv?.week.on ? lv.week.todayIdx : DAY.idx
  const target = lv ? (lv.rewards?.target ?? WEEK.target) : WEEK.target
  const stopMin = lv ? (lv.rewards?.stopMin ?? WEEK.stopMin) : WEEK.stopMin
  const proven = lv ? proofWeek(lv.today.progress, lv.today.day, idx) : WEEK.proofDays
  const labels = lv ? lv.week.labels : DAY_LABEL
  const exams = lv ? lv.calendar.exams : EXAMS
  const next = exams[0]
  const nextWords = next ? { title: `${next.course} ${next.what.split(':')[0]!.toLowerCase()} in ${next.inDays} days`, meta: `${next.what.split(': ')[1] ?? ''} · ${next.when}` } : { title: 'No exam dates yet', meta: 'Your courses’ dates show here once they are set' }
  const fest = lv?.calendar.reminders.find((r) => r.kind === 'fest')
  return (
    <section className="td-colm" aria-labelledby="td-week">
      <header className="td-sec"><h2 id="td-week">This week</h2><span>{proofs(s)} proofs</span></header>
      {/* the proof object (the sketch's boxed PROOF): this week's days, the ones proven filled, today ringed */}
      <div className="td-proof" role="img" aria-label={`${proofDays(s)} of ${target} proof-days this week`}>
        <p className="td-proof-n"><b>{proofDays(s)}</b><span>of {target} proof-days</span></p>
        <div className="td-week">
          {DAYS.map((d, i) => {
            const day = proven.includes(i) || (!lv && i === DAY.idx && s.stepDone)
            const lab = labels[i]
            return <div key={d} className={cx('td-day', day && 'on', i === idx && 'now', i > idx && 'later')}><span>{d}</span><i />{lab && <em className={lab.kind}>{lab.word}</em>}</div>
          })}
        </div>
        <p className="td-faint">Today’s line: {stopMin} min, then Plux stops asking.</p>
      </div>
      <ul className="td-list">
        {/* live: the planner's own week, in numbers: what it placed, against the hours set, and what didn't fit and why */}
        {lv && lv.week.on && (() => {
          const p = lv.week.plan
          const changed = liveChanges().length
          return (
            <Row id="week" icon="sunrise" tint="var(--brand-amber)" title="This week’s plan" meta={`${p.sessions} sessions · ${p.minutes} of ${p.budget} min placed${changed ? ` · ${changed} changed` : ''}`}
              status={p.unfit.length ? <span className="td-dot amber">{p.unfit.length} didn’t fit</span> : null} kicker="Your week" heading="This week’s plan">
              <dl className="td-facts">
                <Fact k="Sessions">{p.sessions}</Fact>
                <Fact k="Placed">{p.minutes} of {p.budget} min</Fact>
                <Fact k="Proven so far">{proofs(s)}</Fact>
                {p.tonight && <Fact k="Tonight">{p.tonight.n} from {p.tonight.at}</Fact>}
              </dl>
              {p.unfit.length > 0 && <>
                <p className="td-sheet-label">Didn’t fit this week</p>
                <ul className="td-ul">{p.unfit.slice(0, 6).map((u) => <li key={u.topic}>{u.name}</li>)}</ul>
                {p.unfit[0]?.reason && <p className="td-note">{p.unfit[0].reason[0]!.toUpperCase() + p.unfit[0].reason.slice(1)}.</p>}
              </>}
            </Row>
          )
        })()}
        {!on && (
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
        )}
        <Row id="exams" icon="flag" tint="var(--c-lav)" title={nextWords.title} meta={nextWords.meta}
          status={!on && !s.examDate ? <span className="td-dot amber">1 date missing</span> : null} kicker="Exams" heading="Coming exams"
          foot={!on && !s.examDate ? <><span className="td-note">{NO_DATE.course} mid-sem: when is it?</span><div className="td-opts start">{NO_DATE.options.map((o) => <button key={o} className="pill small ghosted" onClick={() => (s.examDate = o)}>{o}</button>)}</div></> : undefined}>
          {exams.map((e) => <div key={e.id} className="td-exam"><span>{e.course} · {e.what}</span><span className="td-faint">{e.when} · {e.inDays} days</span></div>)}
          {on ? !exams.length && <p className="td-note">No exam has a date yet.</p> : (
          <div className="td-exam">
            <span>{NO_DATE.course} · Mid-sem</span>
            {s.examDate ? <span className="td-faint">{s.examDate} <button className="td-link" onClick={() => (s.examDate = null)}>Change</button></span> : <span className="td-faint">No date yet</span>}
          </div>
          )}
        </Row>
        {/* live, no fest: the days the calendar labels (a holiday, an event) that the planner left empty */}
        {lv && !fest && lv.week.plan.off.length > 0 && (() => {
          const off = lv.week.plan.off
          const word = off[0]!.word
          const days = off.filter((d) => d.word === word).map((d) => d.day)
          const list = days.length > 1 ? `${days.slice(0, -1).join(', ')} and ${days.at(-1)}` : days[0]!
          return (
            <Row id="weather" icon="storm" tint="var(--c-pis)" title={`${word} on ${list}`} meta={`Nothing placed ${days.length > 1 ? 'those days' : 'that day'}. The week fits around ${days.length > 1 ? 'them' : 'it'}.`} kicker="The week" heading={`${word} on ${list}`}>
              <ul className="td-ul">{off.map((d) => <li key={`${d.day}-${d.word}`}>{d.day}: {d.word}</li>)}</ul>
              <p className="td-note">Plux plans nothing on a {word.toLowerCase()}. The sessions go to the other days of the week.</p>
            </Row>
          )
        })()}
        {s.scenario !== 'exam' && (!on || fest) && (
          <Row id="weather" icon="storm" tint="var(--c-pis)" title={on ? 'Fest this weekend' : WEATHER.title} meta={on ? fest!.message ?? '' : s.smallWeekend ? 'Small days on Saturday and Sunday' : WEATHER.line} kicker="The week ahead" heading={on ? 'Fest this weekend' : WEATHER.title}
            foot={on ? undefined : s.smallWeekend ? <button className="td-link" onClick={() => (s.smallWeekend = false)}>Undo</button> : <button className="pill accent" onClick={() => (s.smallWeekend = true)}>Use small days</button>}>
            {on ? <p className="td-note">{fest!.message}</p> : <>
              <p className="td-sheet-label">What slips</p>
              <ul className="td-ul">{WEATHER.slips.map((x) => <li key={x}>{x}</li>)}</ul>
            </>}
          </Row>
        )}
      </ul>
    </section>
  )
}

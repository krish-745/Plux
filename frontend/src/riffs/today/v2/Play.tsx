/**
 * The column under the wheel. One shell for every state, morphing in place: the heading re-forms, the line under it
 * becomes the verdict or the next step, the minutes fold away when a step starts, and one button carries the main
 * action from Start to I'm done to Next card. Think before reveal: a card's answer shows only after a pick.
 */
import { useEffect, useState, type ReactNode } from 'react'
import { agent, ask } from '@/agent/agent'
import SwapText from '@/base/SwapText'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import SaveToNotebook from '@/base/SaveToNotebook'
import { CONTINUITY, GOT_IN_WAY, KIND, NEXT_GAP, SLIPS, TIMES, WEEK, WHY_EFFECT, type Card } from './data'
import { act, altsOf, boardHref, dayDone, dealt, left, liveOn, proofDays, stepNone, stepOf, today } from './state'
import { isStored, isUnsent, notebook } from '@/mvp/notebook'
import { goPlace } from '@/base/placeNav'
import MathText from '@/base/MathText'
import { liveLine, noStepWords } from './live'
import { reloadStep } from './api'
import { AutoHeight, FoldX, MorphPill } from './Morph'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'


interface View {
  title: string
  /** What the line under the heading says, and a key that changes when it should re-form. */
  sub: ReactNode
  subKey: string
  /** Left of the main button, folding away sideways when it isn't needed. */
  lead?: { open: boolean; node: ReactNode }
  primary: { label: string; onClick?: () => void; quiet?: boolean; hidden?: boolean; disabled?: boolean }
  secondary?: ReactNode
  /** Under the actions: a vertical fold for the step's evidence, and a body for cards. */
  meta?: { open: boolean; node: ReactNode }
  body?: ReactNode
  after?: ReactNode
}

/** Said only once the notebook holds it (NB-04, NB-10). A reminder of an old mistake saves nothing. */
function savedWords(card: Card) {
  if (card.id.startsWith('rm-')) return ''
  const src = `item-${card.live?.questionId ?? card.id}`
  return isStored(src) ? ' Saved to your notebook.' : isUnsent(src) ? ' Not saved yet. Trying again.' : ''
}

const nextLabel = () => (dayDone(today) ? 'Finish' : 'Next')

/* ── the step ── */
function useStepView(why: boolean, setWhy: (b: boolean) => void, alts: boolean, setAlts: (b: boolean) => void): View {
  const s = today
  const st = stepOf(s)
  const idle = !s.started && !s.stepDone
  const lead = {
    open: idle,
    node: (
      <SegmentedControl className="ui-seg td-time" aria-label="Minutes you have" value={s.alt ? '' : String(s.min)} onValueChange={(v) => { if (!v) return; act.time(Number(v)); if (liveOn(s)) void reloadStep(Number(v)) }}>
        <SegmentedControlIndicator className="ui-seg-ind" />
        {TIMES.map((m) => {
          const capped = (s.scenario === 'slammed' || s.why === 'Too hard') && m > 5
          return <SegmentedControlItem key={m} value={String(m)} disabled={capped || !idle} className="ui-seg-item">{m} min</SegmentedControlItem>
        })}
      </SegmentedControl>
    ),
  }
  /* a slammed week: what slips sits in the meta row; the list and Undo open on press */
  const slips = (
    <Popover>
      <PopoverTrigger className="td-link">{SLIPS.length} things slip</PopoverTrigger>
      <PopoverContent className="ui-pop td-slippop" side="bottom" sideOffset={8}>
        <ul>{SLIPS.map((x) => <li key={x}>{x}</li>)}</ul>
        <button className="td-link" onClick={() => { act.scenario('normal'); toast('Back to a normal week') }}>Back to a normal week</button>
      </PopoverContent>
    </Popover>
  )
  const meta = {
    open: idle,
    node: (
      <>
        <p className="td-meta">
          <button className="td-link" aria-expanded={why} onClick={() => setWhy(!why)}>Why this</button>
          {s.scenario === 'slammed' && !liveOn(s) ? slips : liveOn(s) ? <span>{s.live.today.blocks_open ?? 0} open this week</span> : <span>Next gap: {NEXT_GAP.min} min at {NEXT_GAP.at}</span>}
          <button className="td-link" aria-expanded={alts} onClick={() => setAlts(!alts)}>Something else</button>
        </p>
        <div className={cx('td-fold', why && 'open')}><div><p className="td-note td-why"><b>{st.rule}.</b> {st.why}</p><div className="td-keep"><SaveToNotebook sample={!liveOn(s)} locked={s.started} item={{ source: `today-step-${st.id}`, skill: st.title, kind: 'text', author: 'verbatim', text: `${st.title}: ${st.why || st.rule}`, from: `Today · why ${st.title}` }} /></div></div></div>
        <div className={cx('td-fold', alts && 'open')}>
          <div className="td-alts">
            {altsOf(s).map((a) => (
              <button key={a.id} className={cx('td-alt', s.alt?.id === a.id && 'on')} onClick={() => { act.alt(s.alt?.id === a.id ? null : a); setAlts(false) }}>
                <span>{a.title}</span><span className="td-faint">{a.min} min · {a.rule}</span>
              </button>
            ))}
          </div>
        </div>
      </>
    ),
  }

  if (dayDone(s)) {
    const choc = dealt(s).find((c) => c.optional && !(c.id in s.deck))
    return { title: 'That’s today.', subKey: 'stop', sub: `${proofDays(s)} of ${WEEK.target} proof-days this week. Plux stops asking until tomorrow.`, lead, meta,
      primary: choc ? { label: 'One more, if you want', quiet: true, onClick: () => act.pick(choc.id) } : { label: 'Done', hidden: true } }
  }
  if (stepNone(s) && !dayDone(s)) {
    return { title: st.title, subKey: 'none', sub: noStepWords(liveOn(s) ? s.live.today : undefined), lead: undefined, primary: { label: 'Next card', onClick: () => act.next(), hidden: !dealt(s).length }, meta: undefined }
  }
  if (s.stepDone) {
    const n = left(s)
    return { title: st.title, subKey: 'done', sub: <><b>Done.</b> {n} {n === 1 ? 'card' : 'cards'} left in today’s deck.</>, lead, meta, primary: { label: 'Next card', onClick: () => act.next() } }
  }
  if (s.started) {
    return { title: st.title, subKey: 'run', sub: `On the Board, ${st.min} min. Come back when it’s done.`, lead, meta,
      primary: { label: 'I’m done', onClick: () => { act.finish(); if (!liveOn(s)) toast('+1 proof-day', { description: `${proofDays(today)} of ${WEEK.target} this week.` }) } },
      secondary: <button className="td-link" onClick={() => (today.started = false)}>Stop</button> }
  }
  return { title: st.title, subKey: `idle-${s.scenario}`, sub: liveOn(s) ? liveLine(s.live.today) : CONTINUITY[s.scenario], lead, meta, primary: { label: `Start · ${st.min} min`, onClick: () => { act.start(); if (liveOn(s) || st.topic) void goPlace(boardHref(st.topic)) } } }
}

/* ── a card ── */
function Options({ card }: { card: Card }) {
  const q = card.q!
  const a = today.deck[card.id]
  const picked = today.picked[card.id]
  const right = today.verdict[card.id]?.right || q.right
  return (
    <>
      <p className="td-q"><MathText text={q.ask} /></p>
      <div className="td-opts">
        {q.options.map((o) => (
          <button key={o} disabled={!!a || (!!card.live && !!picked)} className={cx('pill ghosted matte', picked === o && 'picked', a && o === right && 'is-right', picked === o && a === 'wrong' && 'is-wrong')} onClick={() => act.answer(card, o)}><MathText text={o} /></button>
        ))}
      </div>
    </>
  )
}

function Teach({ card }: { card: Card }) {
  const [t, setT] = useState('')
  const sent = !!today.deck[card.id]
  return (
    <div className={cx('td-teach', sent && 'sent')}>
      <textarea rows={2} value={t} readOnly={sent} placeholder="A hash table finds a key by…" onChange={(e) => setT(e.target.value)} aria-label={`Teach back ${card.title}`} />
      {!sent && <button className="pill accent small" disabled={!t.trim()} onClick={() => act.mark(card.id, 'done')}>Send</button>}
    </div>
  )
}

function Comeback() {
  if (today.why) {
    return <div className="td-slips"><p className="td-note">{WHY_EFFECT[today.why]}</p><button className="td-link" onClick={() => act.why(null)}>Undo</button></div>
  }
  return (
    <div className="td-slips">
      <p className="td-note">What got in the way? Your answer changes the next few days.</p>
      <div className="td-opts">{GOT_IN_WAY.map((w) => <button key={w} className="pill small ghosted" onClick={() => act.why(w)}>{w}</button>)}</div>
    </div>
  )
}

function cardView(card: Card, watched: boolean, setWatched: (b: boolean) => void): View {
  const a = today.deck[card.id]
  const k = KIND[card.kind]
  const intro = <><span className="td-kind" style={{ color: k.tint }}>{k.word}{card.optional ? ', optional' : ''}.</span> {card.line}</>
  const next = { label: nextLabel(), onClick: () => act.next() }
  const base = { title: card.title, subKey: `${card.id}-intro`, sub: intro as ReactNode }

  if (card.q && (card.kind !== 'checkin' || watched)) {
    const q = card.q
    const said = today.verdict[card.id]
    const right = said?.right || q.right
    const verdict = a && <><b>{a === 'right' ? 'Right.' : right ? (a === 'wrong' ? `Not quite. It’s ${right}.` : `It’s ${right}.`) : 'Not quite.'}</b> <MathText text={said?.says || q.says} />{a === 'wrong' ? savedWords(card) : ''}</>
    const after = a && card.kind === 'warm' ? <Comeback /> : null
    /* NB-01: the answered item, with their answer, the right one and the worked solution; sample cards never post */
    const keep = a && (!card.live || !!said) && (
      <div className="td-keep">
        <SaveToNotebook sample={!card.live} item={{ source: `item-${card.live?.questionId ?? card.id}`, skill: card.title, kind: 'question', author: 'verbatim', text: q.ask, from: `Today · a check on ${card.title}`, extra: { yours: today.picked[card.id] ?? '', right: right || '', ...(said?.says ? { solution: said.says } : {}), options: q.options.filter((o) => o !== 'Don’t know') } }} />
      </div>
    )
    const tail = after || keep ? <>{after}{keep}</> : null
    const sub = a ? verdict : card.kind === 'checkin' ? <>Ticked isn’t tested. One question makes it count.</> : intro
    return { ...base, subKey: a ? `${card.id}-v` : `${card.id}-${watched ? 'w' : 'i'}`, sub, body: <Options card={card} />, after: tail, primary: a ? askWhy(card, right) : { label: 'Next', hidden: true } }
  }
  if (card.kind === 'teach') {
    return { ...base, subKey: a ? `${card.id}-sent` : base.subKey, sub: a ? <>Filed. Plux reads it before your next {card.title} check.</> : intro, body: <Teach card={card} />, primary: a ? next : { label: 'Next', hidden: true } }
  }
  if (card.kind === 'insider') {
    return { ...base, body: <p className="td-faint">From {card.source}</p>, primary: a ? next : { label: 'Got it', onClick: () => act.mark(card.id, 'done') } }
  }
  if (card.kind === 'quest') {
    return { ...base, subKey: a ? `${card.id}-${a}` : base.subKey, sub: a ? (a === 'done' ? <>On your plan. {card.due}.</> : <>Left for later.</>) : intro, body: !a && <p className="td-faint">{card.due}</p>,
      primary: a ? next : { label: 'Add to plan', onClick: () => act.addToPlan(card) },
      secondary: !a && <button className="td-link" onClick={() => act.mark(card.id, 'later')}>Not now</button> }
  }
  /* the check-in, before the student says they watched it */
  return { ...base, subKey: a ? `${card.id}-later` : base.subKey, sub: a === 'later' ? <>Asked again on Sunday.</> : intro,
    primary: a ? next : { label: 'Yes, watched', onClick: () => setWatched(true) },
    secondary: !a && <button className="td-link" onClick={() => act.mark(card.id, 'later')}>Not yet</button> }
}

/* An answered check: the verdict stays, Plux explains on a tap (grounded, in the sidebar), and with no tap, key or
 * scroll for IDLE_MS the deck moves on by itself. No Next button (lead, 6 Dec). */
const IDLE_MS = 4500
const askWhy = (card: Card, right: string) => ({
  label: 'Ask Plux why',
  onClick: () => void ask(`Why is the answer ${right || 'what it is'}? The question: ${card.q!.ask} I picked ${today.picked[card.id] ?? 'nothing'}.`)
})
function useIdleNext(answered: boolean, id: string | undefined) {
  useEffect(() => {
    if (!answered) return
    let t = 0
    const arm = () => {
      window.clearTimeout(t)
      t = window.setTimeout(() => {
        if (!agent.open) act.next()
      }, IDLE_MS)
    }
    const evs = ['pointerdown', 'keydown', 'wheel'] as const
    arm()
    evs.forEach((e) => window.addEventListener(e, arm, { passive: true }))
    return () => {
      window.clearTimeout(t)
      evs.forEach((e) => window.removeEventListener(e, arm))
    }
  }, [answered, id])
}

export default function Play() {
  useTrack(today, notebook)
  const [why, setWhy] = useState(false)
  const [alts, setAlts] = useState(false)
  const [watchedId, setWatchedId] = useState<string | null>(null)
  const card = dealt(today).find((c) => c.id === today.sel)
  useIdleNext(!!card?.q && !!today.deck[card.id], card?.id)
  const step = useStepView(why, setWhy, alts, setAlts)
  const cv = card ? cardView(card, watchedId === card.id, (b) => setWatchedId(b ? card.id : null)) : null
  const v = cv ?? step
  return (
    <AutoHeight className="td-playbox">
      <div className="td-play">
        <h1 className="td-h1"><SwapText text={v.title} /></h1>
        <p className="td-sub"><span key={v.subKey} className="td-subtxt">{v.sub}</span></p>
        <div key={card?.id ?? 'step'} className="td-body">{v.body}</div>
        <div className="td-acts td-main">
          <FoldX open={!card && !!v.lead?.open}>{v.lead?.node}</FoldX>
          {v.primary.hidden ? null : <MorphPill {...v.primary} />}
          {v.secondary}
        </div>
        {!card && v.meta && <div className={cx('td-fold', v.meta.open && 'open')}><div>{v.meta.node}</div></div>}
        {v.after && <div className="td-after">{v.after}</div>}
      </div>
    </AutoHeight>
  )
}
